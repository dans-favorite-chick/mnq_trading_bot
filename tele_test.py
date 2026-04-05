import os
from pathlib import Path
import requests
from dotenv import load_dotenv

# 1. Load the keys from your .env
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID")

def send_telegraph(text):
    if not TOKEN:
        print("Missing TELEGRAM_TOKEN in .env")
        return
    if not CHAT_ID:
        print("Missing TELEGRAM_CHAT_ID or CHAT_ID in .env")
        return

    # This is the secret URL that talks to Telegram's servers
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "Markdown" # This makes it look sharp
    }

    print(f"Sending message to Chat ID: {CHAT_ID}...")
    try:
        session = requests.Session()
        session.trust_env = False
        response = session.post(url, data=payload, timeout=15)

        if response.status_code == 200:
            print("SUCCESS: The Telegraph has reached your phone!")
        else:
            print(f"FAILED: {response.text}")
            if "chat not found" in response.text.lower():
                print("Open Telegram, search for your bot, and press Start. Then try again.")
    except Exception as e:
        print(f"CONNECTION ERROR: {e}")

if __name__ == "__main__":
    send_telegraph("🚀 *Council Meeting Initialized!* \n\nYour Frisco Trading Bot is now connected to the Telegraph.")
