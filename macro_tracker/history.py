"""The Macro history: a year of daily totals, drawn as lines on the dashboard page."""

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel

DAYS = 365
# Only the page calls this tool, so chat apps keep it from the assistant.
HISTORY_META = {"ui": {"visibility": ["app"]}}
HISTORY_DESCRIPTION = (
    "Return the last 365 days of daily totals for calories, protein, carbs, fat and fiber. The "
    "dashboard page calls this when its history opens."
)
LINE = "History for the dashboard page."
# The line's ID, name, unit and picture, and the total it follows.
_SERIES = (
    ("calories", "Calories", "", "flame", "calories"),
    ("protein", "Protein", "g", "egg", "protein_g"),
    ("carbs", "Carbs", "g", "bread", "carbs_g"),
    ("fat", "Fat", "g", "avocado", "fat_g"),
    ("fiber", "Fiber", "g", "leaf", "fiber_g"),
)


class Series(BaseModel):
    id: str
    name: str
    unit: str
    glyph: str
    points: list[tuple[str, float]]


class Lines(BaseModel):
    version: int
    goblin: str
    kind: str
    series: list[Series]


def history(days: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Return what the page draws for some days' totals, oldest first.

    The totals go out as stored. The page rounds once, as the dashboard does.
    """
    return {
        "version": 1,
        "goblin": "macro",
        "kind": "lines",
        "series": [
            {
                "id": key,
                "name": name,
                "unit": unit,
                "glyph": glyph,
                "points": [(day["date"], float(day["totals"][field])) for day in days],
            }
            for key, name, unit, glyph, field in _SERIES
        ],
    }
