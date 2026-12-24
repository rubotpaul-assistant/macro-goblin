"""The dashboard tool, its data and the page that draws it."""

import hashlib
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, tzinfo
from decimal import Decimal
from pathlib import Path
from typing import Self

import pytest
from httpx import ASGITransport, AsyncClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import McpError
from pydantic import AnyUrl

from macro_tracker import service as service_module
from macro_tracker.access import AccessDenied, Account, AuthorizedConnection, Scope
from macro_tracker.dashboard import (
    DESCRIPTION,
    LINK,
    PAGE_META,
    PAGE_TYPE,
    PAGE_URI,
    dashboard,
    page_html,
    summary,
)
from macro_tracker.db import Database
from macro_tracker.domain import MacroProfile, SourceType
from macro_tracker.mcp_server import create_mcp_app
from macro_tracker.service import MacroService

# The page is built in Geoffe-Ga/geoffe-gallinger (workshop-dashboard/). Copy a new
# build here and update this hash together; don't edit the copy.
PAGE_SHA256 = "21c792862c1956d6817de90eb5aa37eaed5d224cc04da2c47fde10a9b662f59c"
HOST = "https://macro.fixture.invalid"
ENDPOINT = f"{HOST}/mcp"
TOOL = "macro_show_dashboard"
EMPTY = {
    "version": 1,
    "goblin": "macro",
    "empty": True,
    "main": None,
    "line": "Nothing logged yet today",
    "bubbles": [],
    "action": {"label": "Log food", "say": "I'd like to log some food."},
    "link": LINK,
}
# 6 PM on August 16 in Los Angeles, and already 2 AM on August 17 in London.
INSTANT = datetime(2026, 8, 17, 1, tzinfo=UTC)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Database:
    class FixtureClock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> Self:
            return cls.fromtimestamp(INSTANT.timestamp(), tz)

    monkeypatch.setattr(service_module, "datetime", FixtureClock)
    database = Database(tmp_path / "macro.sqlite3")
    admin = MacroService(database)
    admin.add_user("west", "Fixture West")
    admin.add_user("east", "Fixture East")
    return database


@dataclass(frozen=True)
class FixtureAuthorizer:
    account: Account
    scopes: frozenset[str] = field(default=frozenset({Scope.READ}))
    issuer: str = "https://accounts.fixture.invalid"
    audience: str = ENDPOINT

    def active_connection(self, bearer: str | None) -> AuthorizedConnection:
        if bearer != "fixture":
            raise AccessDenied("UNAUTHENTICATED", 401)
        return AuthorizedConnection(self.account, self.scopes)


WEST = Account("account-west", "west", "America/Los_Angeles")
EAST = Account("account-east", "east", "Europe/London")


@asynccontextmanager
async def connect(
    database: Database, authorizer: FixtureAuthorizer
) -> AsyncIterator[ClientSession]:
    app = create_mcp_app(database, authorizer)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app),
            base_url=HOST,
            headers={"Authorization": "Bearer fixture"},
        ) as client,
        streamable_http_client(ENDPOINT, http_client=client) as (incoming, outgoing, _),
        ClientSession(incoming, outgoing) as session,
    ):
        initialized = await session.initialize()
        assert initialized.capabilities.tools is not None
        assert initialized.capabilities.resources is not None
        yield session


def day(count: int, calories: str, protein: str, carbs: str, fat: str) -> dict:
    totals = {"calories": calories, "protein_g": protein, "carbs_g": carbs, "fat_g": fat}
    return {"item_count": count, "totals": totals}


def dump(database: Database) -> list[str]:
    with database.connect(read_only=True) as connection:
        return list(connection.iterdump())


def test_the_page_is_an_unedited_copy() -> None:
    assert hashlib.sha256(page_html().encode()).hexdigest() == PAGE_SHA256


def test_a_day_with_food() -> None:
    data = dashboard(day(4, "1419.500", "85.500", "150.499", "52.000"))
    assert data == {
        "version": 1,
        "goblin": "macro",
        "empty": False,
        "main": {"value": "1,420", "label": "calories"},
        "line": "4 things logged today",
        "bubbles": [
            {"glyph": "egg", "value": "86 g", "label": "protein"},
            {"glyph": "bread", "value": "150 g", "label": "carbs"},
            {"glyph": "avocado", "value": "52 g", "label": "fat"},
        ],
        "action": {"label": "Log food", "say": "I'd like to log some food."},
        "link": LINK,
    }
    assert summary(data) == (
        f"1,420 calories today: 86 g protein, 150 g carbs, 52 g fat. Dashboard: {LINK}"
    )


def test_an_empty_day_shows_no_numbers() -> None:
    data = dashboard(day(0, "0.000", "0.000", "0.000", "0.000"))
    assert data == EMPTY
    assert summary(data) == f"Nothing logged yet today. Dashboard: {LINK}"


@pytest.mark.parametrize(
    ("exact", "shown"),
    [
        ("0.000", "0"),
        ("0.499", "0"),
        ("0.500", "1"),
        ("2.500", "3"),
        ("999.500", "1,000"),
        ("10000.000", "10,000"),
    ],
)
def test_amounts_round_half_up(exact: str, shown: str) -> None:
    data = dashboard(day(2, exact, exact, exact, exact))
    assert data["main"]["value"] == shown
    assert [bubble["value"] for bubble in data["bubbles"]] == [f"{shown} g"] * 3


def test_one_of_something_is_singular() -> None:
    data = dashboard(day(1, "1.200", "0.000", "0.300", "0.000"))
    assert data["line"] == "1 thing logged today"
    assert data["main"] == {"value": "1", "label": "calorie"}


@pytest.mark.anyio
async def test_a_chat_can_show_the_card(database: Database) -> None:
    """Follow the tool to its page the way an MCP Apps host does."""
    food = MacroProfile(Decimal("130.4"), Decimal("4"), Decimal("12"), Decimal("2"))
    west = MacroService(database, "west", time_zone=WEST.time_zone)
    logged = west.log_new_food(
        "Fixture private crisp",
        "1 secret piece",
        food,
        SourceType.LABEL,
        Decimal("10"),
        client_key="today",
        source_notes="Fixture private source",
        notes="Fixture private note",
    )
    west.log_known_food(
        logged["food_id"],
        Decimal("1"),
        client_key="tomorrow",
        historical_date=date(2026, 8, 17),
    )
    before = dump(database)
    async with connect(database, FixtureAuthorizer(WEST)) as session:
        tool = {tool.name: tool for tool in (await session.list_tools()).tools}[TOOL]
        assert tool.title == "Show the dashboard"
        assert tool.description == DESCRIPTION
        assert tool.meta == {"ui": {"resourceUri": PAGE_URI}}
        assert tool.annotations is not None
        assert tool.annotations.readOnlyHint is True
        assert "required" not in tool.inputSchema

        resources = (await session.list_resources()).resources
        assert [(str(row.uri), row.mimeType) for row in resources] == [(PAGE_URI, PAGE_TYPE)]
        page = (await session.read_resource(resources[0].uri)).contents[0]
        assert (page.mimeType, page.meta, page.text) == (PAGE_TYPE, PAGE_META, page_html())

        result = await session.call_tool(TOOL)
        assert result.isError is False
        assert result.structuredContent == dashboard(
            day(1, "1304.000", "40.000", "120.000", "20.000")
        )
        assert [item.text for item in result.content] == [
            f"1,304 calories today: 40 g protein, 120 g carbs, 20 g fat. Dashboard: {LINK}"
        ]
        shown = json.dumps(result.model_dump(mode="json")).lower()
        assert not any(word in shown for word in ("fixture", "crisp", "secret", "private"))
    assert dump(database) == before


@pytest.mark.anyio
async def test_today_follows_the_account_and_stays_with_its_owner(database: Database) -> None:
    food = MacroProfile(Decimal("60"), Decimal("1"), Decimal("2"), Decimal("3"))
    for account, day_logged in ((WEST, date(2026, 8, 17)), (EAST, date(2026, 8, 17))):
        MacroService(database, account.macro_user_slug).log_new_food(
            "Fixture food",
            "1 piece",
            food,
            SourceType.MANUAL,
            Decimal("1"),
            client_key="fixture",
            historical_date=day_logged,
        )
    async with connect(database, FixtureAuthorizer(WEST)) as session:
        result = await session.call_tool(TOOL)
        assert result.structuredContent == EMPTY
    async with connect(database, FixtureAuthorizer(EAST)) as session:
        result = await session.call_tool(TOOL)
        assert result.structuredContent == dashboard(day(1, "60", "1", "2", "3"))


@pytest.mark.anyio
async def test_only_the_dashboard_page_can_be_read(database: Database) -> None:
    async with connect(database, FixtureAuthorizer(WEST)) as session:
        for other in ("ui://macro-goblin/other.html", "file:///data/macro.sqlite3"):
            with pytest.raises(McpError) as refused:
                await session.read_resource(AnyUrl(other))
            assert refused.value.error.code == -32002


@pytest.mark.anyio
async def test_the_card_and_its_page_need_the_read_scope(database: Database) -> None:
    writer = FixtureAuthorizer(WEST, frozenset({Scope.WRITE}))
    async with connect(database, writer) as session:
        result = await session.call_tool(TOOL)
        assert result.isError is True
        assert result.structuredContent == {"error": {"code": "INSUFFICIENT_SCOPE"}}
        with pytest.raises(McpError, match="INSUFFICIENT_SCOPE"):
            await session.list_resources()
        with pytest.raises(McpError, match="INSUFFICIENT_SCOPE"):
            await session.read_resource(AnyUrl(PAGE_URI))


@pytest.mark.anyio
async def test_the_page_needs_a_sign_in(database: Database) -> None:
    app = create_mcp_app(database, FixtureAuthorizer(WEST))
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "resources/read",
        "params": {"uri": PAGE_URI},
    }
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url=HOST) as client,
    ):
        assert (await client.post("/mcp", json=request)).status_code == 401


@pytest.mark.anyio
async def test_failures_use_the_usual_error(database: Database) -> None:
    missing = FixtureAuthorizer(Account("account-gone", "gone", WEST.time_zone))
    async with connect(database, missing) as session:
        result = await session.call_tool(TOOL)
        assert result.isError is True
        assert result.structuredContent == {"error": {"code": "UNAVAILABLE"}}
    async with connect(database, FixtureAuthorizer(WEST)) as session:
        result = await session.call_tool(TOOL, {"day": "2026-08-16"})
        assert result.isError is True
        assert result.structuredContent == {"error": {"code": "INVALID_INPUT"}}
