import logging
import os
from pathlib import Path

import requests
import yfinance as yf
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from main import trading_brain

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
logging.getLogger("yfinance").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("peewee").setLevel(logging.WARNING)

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or os.getenv("CHAT_ID")
FINNHUB_KEY = os.getenv("FINNHUB_API_KEY")

POLL_SECONDS = 60
REQUEST_TIMEOUT = 15
TRUTH_ARCHIVE_URL = "https://ix.cnn.io/data/truth-social/truth_archive.json"

analyzer = SentimentIntensityAnalyzer()


def build_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    return session


def validate_config():
    missing = []
    if not TOKEN:
        missing.append("TELEGRAM_TOKEN")
    if not CHAT_ID:
        missing.append("TELEGRAM_CHAT_ID or CHAT_ID")
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


def get_trump_sentiment():
    try:
        response = build_session().get(TRUTH_ARCHIVE_URL, timeout=5)
        response.raise_for_status()
        data = response.json()
    except Exception as exc:
        return 0, [], f"Trump archive request failed: {exc}"

    recent_posts = data[:3] if isinstance(data, list) else []
    combined_text = " ".join(str(post.get("content", "")) for post in recent_posts).strip()
    if not combined_text:
        return 0, [], "Trump archive returned no recent posts."

    score = analyzer.polarity_scores(combined_text)["compound"]
    return score, ["Policy Update"], None


def get_market_news():
    if not FINNHUB_KEY:
        return 0, "No news available", "FINNHUB_API_KEY is missing."

    url = f"https://finnhub.io/api/v1/news?category=general&token={FINNHUB_KEY}"
    try:
        response = build_session().get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        items = response.json()
    except Exception as exc:
        return 0, "No news available", f"Finnhub request failed: {exc}"

    headlines = [item.get("headline", "") for item in items[:5] if item.get("headline")]
    if not headlines:
        return 0, "No news available", "Finnhub returned no headlines."

    combined_news = " ".join(headlines)
    score = analyzer.polarity_scores(combined_news)["compound"]
    return score, headlines[0], None


def get_market_context():
    data = yf.download("NQ=F", period="1d", interval="5m", progress=False, auto_adjust=False)
    if data.empty:
        return None
    return data.tail(3).to_string()


async def council_meeting(context: ContextTypes.DEFAULT_TYPE):
    market_raw = get_market_context()
    if not market_raw:
        print("Market data request returned no rows.")
        return

    trump_score, trump_keywords, truth_error = get_trump_sentiment()
    news_score, top_headline, news_error = get_market_news()

    context_parts = [
        f"Truth sentiment: {trump_score}",
        f"Truth keywords: {trump_keywords}",
        f"Top headline: {top_headline}",
        f"News sentiment: {news_score}",
    ]
    if truth_error:
        context_parts.append(f"Truth note: {truth_error}")
    if news_error:
        context_parts.append(f"News note: {news_error}")

    result = trading_brain.invoke(
        {
            "symbol": "MNQ",
            "market_context": market_raw,
            "news_context": ". ".join(context_parts),
            "log": [],
        }
    )

    if result["decision"] != "EXECUTE":
        print("Council decision: IDLE")
        return

    report = "COUNCIL ALERT\n" + "\n".join(result["log"])
    keyboard = [
        [
            InlineKeyboardButton("INITIATE", callback_data="buy"),
            InlineKeyboardButton("REJECT", callback_data="ignore"),
        ]
    ]
    await context.bot.send_message(
        chat_id=CHAT_ID,
        text=report,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def handle_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    del context
    query = update.callback_query
    await query.answer()
    result = "APPROVED" if query.data == "buy" else "REJECTED"
    await query.edit_message_text(text=f"Decision Logged: {result}.")


if __name__ == "__main__":
    validate_config()
    application = Application.builder().token(TOKEN).build()
    application.job_queue.run_repeating(council_meeting, interval=POLL_SECONDS, first=1)
    application.add_handler(CallbackQueryHandler(handle_response))
    print(f"The Council is watching every {POLL_SECONDS} seconds...")
    application.run_polling()
