import pyautogui
import time
import numpy as np
from PIL import ImageGrab
import cv2
import webbrowser


class TRExBot:
    def __init__(self):
        pyautogui.FAILSAFE = True
        self.region = (0, 440, 500, 840)
        self.last_jump = 0
        self.holding_jump = False
        self.hold_until = 0
        self.last_duck = 0
        self.holding_duck = False
        self.last_obstacle_time = time.time()
        self.speed = 1.0
        self.debug = False
        self.night_mode = False
        self.night_mode_start = 0
        self.last_mode_check = time.time()
        self.score = 0
        self.last_score_check = time.time()
        self.obstacle_history = []
        self.pattern_detected = False
        self.chain_obstacle = False
        self.min_jump_cooldown = 0.1  # Minimum time between jumps
        self.min_duck_cooldown = 0.1  # Minimum time between ducks
        self.last_action = None  # Track last action type
        self.action_cooldown = 0  # Cooldown timer

    def open_game(self):
        webbrowser.open("https://elgoog.im/dinosaur-game/", new=2)
        time.sleep(3)
        print("Press S to start | Q to quit")

    def capture(self):
        return np.array(ImageGrab.grab(bbox=self.region))

    def process_image(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        if self.night_mode:
            _, binary = cv2.threshold(gray, 70, 255, cv2.THRESH_BINARY)
        else:
            _, binary = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)

        return binary

    def detect_night_mode(self, img):
        if time.time() - self.last_mode_check < 0.3:
            return

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        bg_sample = gray[10:50, w // 4:3 * w // 4]
        avg_brightness = np.mean(bg_sample)

        if avg_brightness < 40:
            if not self.night_mode:
                self.night_mode = True
                self.night_mode_start = time.time()
        elif avg_brightness > 80:
            self.night_mode = False

        if self.night_mode and time.time() - self.night_mode_start > 6:
            self.night_mode = False

    def fast_obstacle_check(self, img, x1, x2, y1, y2):
        if x2 <= x1 or y2 <= y1:
            return False

        roi = img[y1:y2, x1:x2]
        if roi.size == 0:
            return False

        if self.night_mode:
            return np.sum(roi > 0) > 10  # Increased threshold
        else:
            return np.sum(roi > 0) > 8  # Increased threshold

    def detect_all_obstacles(self, img):
        h, w = img.shape
        x_start = w // 2 + 20  # Start detection slightly further right
        detection_range = int(180 * self.speed)  # Reduced range for better timing

        obstacles = []

        zones = [
            (x_start, x_start + detection_range, h - 70, h - 25, 'cactus'),
            (x_start, x_start + detection_range, h - 130, h - 90, 'bird_low'),
            (x_start, x_start + detection_range, h - 180, h - 140, 'bird_high'),
            (x_start + detection_range, x_start + detection_range + 80, h - 70, h - 25, 'cactus_next'),
            (x_start + detection_range, x_start + detection_range + 80, h - 130, h - 90, 'bird_next'),
        ]

        for x1, x2, y1, y2, obs_type in zones:
            if x2 > w:
                x2 = w
            if y2 > h:
                y2 = h

            if self.fast_obstacle_check(img, x1, x2, y1, y2):
                obstacles.append(obs_type)

        return obstacles

    def update_score(self):
        current_time = time.time()
        if current_time - self.last_score_check > 0.1:
            self.score += int(10 * self.speed * 0.1)
            self.last_score_check = current_time

            if self.score % 1000 == 0:
                print(f"Score: {self.score}")

    def predict_obstacles(self, current_obstacles):
        self.obstacle_history.append((time.time(), current_obstacles))

        if len(self.obstacle_history) > 8:
            self.obstacle_history.pop(0)

        if len(self.obstacle_history) < 3:
            return False, False

        recent_times = [t for t, _ in self.obstacle_history[-3:]]
        time_diffs = [recent_times[i + 1] - recent_times[i] for i in range(len(recent_times) - 1)]

        chain = all(diff < 0.6 for diff in time_diffs)  # Increased threshold
        pattern = len(set([tuple(obs) for _, obs in self.obstacle_history[-3:]])) == 1

        return chain, pattern

    def detect(self, img):
        self.detect_night_mode(img)
        processed = self.process_image(img)

        obstacles = self.detect_all_obstacles(processed)
        self.chain_obstacle, self.pattern_detected = self.predict_obstacles(obstacles)

        h, w = processed.shape
        x1 = w // 2
        lookahead = int(180 * self.speed)  # Reduced lookahead
        x2 = min(w, x1 + lookahead)

        cactus = 'cactus' in obstacles
        cactus_chain = 'cactus_next' in obstacles or self.chain_obstacle
        low_bird = 'bird_low' in obstacles
        high_bird = 'bird_high' in obstacles
        very_high_bird = False

        # Check if we're currently performing an action
        current_time = time.time()
        if self.action_cooldown > 0:
            self.action_cooldown = max(0, self.action_cooldown - (current_time - self.last_action))

        self.update_score()

        if self.debug and obstacles:
            mode = "Night" if self.night_mode else "Day"
            print(f"{mode} | Speed: {self.speed:.1f} | Score: {self.score} | Obstacles: {obstacles}")

        return cactus, cactus_chain, low_bird, high_bird, very_high_bird, x2 - x1

    def smart_jump(self, long_jump=False):
        current_time = time.time()

        # Check cooldown
        if current_time - self.last_jump < self.min_jump_cooldown:
            return

        if self.action_cooldown > 0:
            return

        # Release duck if holding
        if self.holding_duck:
            pyautogui.keyUp('down')
            self.holding_duck = False
            time.sleep(0.01)

        # Perform jump
        pyautogui.press('space')  # Use press instead of keyDown/keyUp for reliability

        self.last_jump = current_time
        self.last_action = current_time
        self.action_cooldown = 0.05  # Short cooldown after action

        if self.debug:
            print(f"Jump at {current_time}, long: {long_jump}")

    def smart_duck(self):
        current_time = time.time()

        # Check cooldown
        if current_time - self.last_duck < self.min_duck_cooldown:
            return

        if self.action_cooldown > 0:
            return

        # Release jump if holding
        if self.holding_jump:
            pyautogui.keyUp('space')
            self.holding_jump = False
            time.sleep(0.01)

        # Perform duck
        pyautogui.keyDown('down')
        self.holding_duck = True
        self.last_duck = current_time
        self.last_action = current_time
        self.action_cooldown = 0.05  # Short cooldown after action

        # Calculate duck duration
        duck_time = 0.2 + 0.01 * self.speed  # Increased base duck time
        if self.pattern_detected:
            duck_time *= 1.1

        # Schedule duck release
        time.sleep(min(duck_time, 0.4))
        pyautogui.keyUp('down')
        self.holding_duck = False

        if self.debug:
            print(f"Duck at {current_time}, duration: {duck_time:.3f}")

    def release_keys(self):
        current_time = time.time()

        if self.holding_jump:
            pyautogui.keyUp('space')
            self.holding_jump = False

        if self.holding_duck:
            pyautogui.keyUp('down')
            self.holding_duck = False

    def decide(self, cactus, cactus_chain, low_bird, high_bird, very_high_bird):
        self.release_keys()

        # Check if we're in cooldown period
        current_time = time.time()
        if self.action_cooldown > 0:
            return

        # Prioritize obstacles
        if cactus:
            long_jump = cactus_chain or self.speed > 3.0  # Lowered speed threshold
            self.smart_jump(long_jump=long_jump)
            self.last_obstacle_time = current_time
            return

        if low_bird:
            self.smart_jump()
            self.last_obstacle_time = current_time
            return

        if high_bird:
            self.smart_duck()
            self.last_obstacle_time = current_time
            return

        # If no immediate obstacle, update action cooldown
        if self.last_action and current_time - self.last_action > 0.2:
            self.action_cooldown = 0

    def update_speed(self, obstacle_width):
        current_time = time.time()
        dt = current_time - self.last_obstacle_time

        if dt > 0.5:  # Only update speed if no recent obstacles
            base_speed = 1.0 + (current_time - self.last_obstacle_time) * 0.05
            if self.night_mode:
                base_speed *= 1.05  # Reduced night mode boost

            self.speed = min(5.0, base_speed)  # Reduced max speed

    def is_game_over(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Check larger area for game over
        check_height = 40
        check_width = 80

        y_start = h // 2 - check_height // 2
        y_end = h // 2 + check_height // 2
        x_start = w // 2 - check_width // 2
        x_end = w // 2 + check_width // 2

        if self.night_mode:
            _, binary = cv2.threshold(gray[y_start:y_end, x_start:x_end], 70, 255, cv2.THRESH_BINARY)
        else:
            _, binary = cv2.threshold(gray[y_start:y_end, x_start:x_end], 100, 255, cv2.THRESH_BINARY_INV)

        return np.sum(binary > 0) > 200  # Reduced threshold

    def restart_game(self):
        self.release_keys()

        print(f"Game Over! Final Score: {self.score}")
        time.sleep(0.5)
        pyautogui.press('space')

        # Reset state
        self.last_obstacle_time = time.time()
        self.night_mode = False
        self.score = 0
        self.obstacle_history = []
        self.chain_obstacle = False
        self.pattern_detected = False
        self.speed = 1.0
        self.last_action = None
        self.action_cooldown = 0
        time.sleep(1.0)  # Wait longer before starting