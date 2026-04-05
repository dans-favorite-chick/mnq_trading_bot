import operator
import os
import warnings
from pathlib import Path
from typing import Annotated, List, TypedDict

warnings.filterwarnings(
    "ignore",
    message="Core Pydantic V1 functionality isn't compatible with Python 3.14 or greater.",
)

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))


class TradingState(TypedDict):
    symbol: str
    market_context: str
    news_context: str
    tech_signal: str
    macro_signal: str
    risk_status: str
    decision: str
    log: Annotated[List[str], operator.add]


GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

llm = ChatGoogleGenerativeAI(model="gemini-flash-latest", temperature=0)


def require_google_api_key():
    if not GOOGLE_API_KEY:
        raise RuntimeError("Missing GOOGLE_API_KEY in .env")


def clean_signal(text: str, allowed: tuple[str, ...], fallback: str) -> str:
    normalized = (text or "").upper().replace("*", " ").strip()
    for signal in allowed:
        if signal in normalized:
            return signal
    return fallback


def tech_bot(state: TradingState):
    require_google_api_key()
    prompt = (
        "You are a technical signal filter for MNQ. "
        "Read the market context and respond with exactly one word: BULLISH or WAIT.\n\n"
        f"Market context:\n{state['market_context']}"
    )
    raw = llm.invoke(prompt).content.strip()
    signal = clean_signal(raw, ("BULLISH", "WAIT"), "WAIT")
    return {"tech_signal": signal, "log": [f"Tech: {signal}"]}


def macro_bot(state: TradingState):
    require_google_api_key()
    prompt = (
        "You are a macro risk filter for MNQ. "
        "Read the news context and respond with exactly one phrase: STABLE or SIT OUT.\n\n"
        f"News context:\n{state['news_context']}"
    )
    raw = llm.invoke(prompt).content.strip()
    signal = clean_signal(raw, ("STABLE", "SIT OUT"), "SIT OUT")
    return {"macro_signal": signal, "log": [f"Macro: {signal}"]}


def integration_captain(state: TradingState):
    if state["tech_signal"] == "BULLISH" and state["macro_signal"] == "STABLE":
        return {"decision": "EXECUTE", "log": ["Captain: ALL SYSTEMS GO."]}
    return {"decision": "IDLE", "log": ["Captain: STANDING DOWN."]}


builder = StateGraph(TradingState)
builder.add_node("tech", tech_bot)
builder.add_node("macro", macro_bot)
builder.add_node("captain", integration_captain)

builder.add_edge(START, "tech")
builder.add_edge(START, "macro")
builder.add_edge("tech", "captain")
builder.add_edge("macro", "captain")
builder.add_edge("captain", END)

trading_brain = builder.compile()
