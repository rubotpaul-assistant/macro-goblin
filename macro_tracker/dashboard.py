"""The Macro dashboard: one day's totals, drawn as a card in the chat.

goblin-dashboard.html is an exact copy of the page built in workshop-dashboard/
in Geoffe-Ga/geoffe-gallinger. Change it there, then copy it here.
"""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from importlib.resources import files
from typing import Any

from pydantic import BaseModel

PAGE_URI = "ui://macro-goblin/dashboard.html"
PAGE_TYPE = "text/html;profile=mcp-app"
PAGE_META = {"ui": {"prefersBorder": False}}
TOOL_META = {"ui": {"resourceUri": PAGE_URI}}
LINK = "https://geoffe-gallinger.com/workshop/macro-goblin/dashboard/"
DESCRIPTION = (
    "Show the Macro dashboard: today's calories, protein, carbs and fat. Call this when the "
    "person asks to see, open, check on or link it, or asks how today's food adds up. You may "
    "also offer it once in a conversation, in one short sentence, after food is logged. Wait for "
    "a yes, and drop it after a no. Don't comment on whether the numbers are high or low. If the "
    "chat can't draw the card, give the one-line summary and the link from the result. When the "
    "card shows, don't repeat it in words."
)
# The picture, the total and the word for each small bubble.
_NUTRIENTS = (
    ("egg", "protein_g", "protein"),
    ("bread", "carbs_g", "carbs"),
    ("avocado", "fat_g", "fat"),
)


class Figure(BaseModel):
    value: str
    label: str


class Bubble(Figure):
    glyph: str


class Action(BaseModel):
    label: str
    say: str


class Dashboard(BaseModel):
    version: int
    goblin: str
    empty: bool
    main: Figure | None
    line: str
    bubbles: list[Bubble]
    action: Action
    link: str


def page_html() -> str:
    """Read the bundled page."""
    return files("macro_tracker").joinpath("goblin-dashboard.html").read_text("utf-8")


def _whole(value: str) -> str:
    """Round a stored amount to a whole number for display."""
    return f"{Decimal(value).quantize(Decimal(1), rounding=ROUND_HALF_UP):,}"


def dashboard(day: Mapping[str, Any]) -> dict[str, Any]:
    """Return what the page draws for one daily summary."""
    count, totals = day["item_count"], day["totals"]
    shown: dict[str, Any] = {"main": None, "line": "Nothing logged yet today", "bubbles": []}
    if count:
        calories = _whole(totals["calories"])
        shown = {
            "main": {"value": calories, "label": "calorie" if calories == "1" else "calories"},
            "line": f"{count:,} {'thing' if count == 1 else 'things'} logged today",
            "bubbles": [
                {"glyph": glyph, "value": f"{_whole(totals[key])} g", "label": label}
                for glyph, key, label in _NUTRIENTS
            ],
        }
    return {
        "version": 1,
        "goblin": "macro",
        "empty": count == 0,
        **shown,
        "action": {"label": "Log food", "say": "I'd like to log some food."},
        "link": LINK,
    }


def summary(data: Mapping[str, Any]) -> str:
    """Say the same in one line, for a chat that can't draw the card."""
    sentence = data["line"]
    if data["main"] is not None:
        amounts = ", ".join(f"{bubble['value']} {bubble['label']}" for bubble in data["bubbles"])
        sentence = f"{data['main']['value']} {data['main']['label']} today: {amounts}"
    return f"{sentence}. Dashboard: {data['link']}"
