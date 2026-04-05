import os
from pathlib import Path
import requests
from dotenv import load_dotenv

# Load the keys from your .env file
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID")

def send_test():
    if not TOKEN:
        print("Missing TELEGRAM_TOKEN in .env")
        return
    if not CHAT_ID:
        print("Missing TELEGRAM_CHAT_ID or CHAT_ID in .env")
        return

    print(f"Attempting to ping Telegram with Token ending in ...{TOKEN[-5:]}")
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": "🚨 LOCAL TEST: The Council is active from VS Code! 🚨"
    }

    try:
        session = requests.Session()
        session.trust_env = False
        response = session.post(url, data=payload, timeout=15)
        result = response.json()
        if result.get("ok"):
            print("SUCCESS! Check your phone.")
        else:
            description = result.get("description", "Unknown Telegram error")
            print(f"FAILED: {description}")
            if "chat not found" in description.lower():
                print("Open Telegram, search for your bot, and press Start. Then try again.")
    except Exception as e:
        print(f"CONNECTION ERROR: {e}")

if __name__ == "__main__":
    send_test()
