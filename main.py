# T-Rex Chrome Dino Game Bot
import keyboard
import pyautogui
import time
from trex_bot import TRExBot

# Only run if this is the main file
if __name__ == "__main__":
    # Create bot instance
    bot = TRExBot()

    # Open the Chrome dino game
    bot.open_game()

    # Wait for 's' key press to start
    # This gives time to switch to game window
    while not keyboard.is_pressed('s'):
        time.sleep(0.02)

    # Start the game with spacebar
    pyautogui.press('space')
    print("Bot started - Aiming for high score!")

    # Counter for game state checks
    frame_count = 0

    # Main game loop
    while True:
        try:
            # Capture current game screen
            img = bot.capture()

            # Detect obstacles on screen
            cactus, cactus_chain, low_bird, high_bird, very_high_bird, width = bot.detect(img)

            # Adjust speed based on game width
            bot.update_speed(width)

            # Make jump/duck decision based on obstacles
            bot.decide(cactus, cactus_chain, low_bird, high_bird, very_high_bird)

            # Increment frame counter
            frame_count += 1

            # Check for game over every 20 frames
            if frame_count % 20 == 0:
                if bot.is_game_over(img):
                    # Restart if game over detected
                    bot.restart_game()
                    frame_count = 0

            # Check for quit command
            if keyboard.is_pressed('q'):
                bot.release_keys()
                break

            # Small delay to prevent CPU overuse
            time.sleep(0.0005)

        # Handle Ctrl+C or other keyboard interrupts
        except KeyboardInterrupt:
            bot.release_keys()
            break

    # Bot stopped message
    print("Bot stopped")