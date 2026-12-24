"""Streamable HTTP MCP transport for authorized Macro operations."""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from json import dumps
from sqlite3 import Error as SQLiteError
from typing import Any, cast
from urllib.parse import urlsplit

from fastapi.security.utils import get_authorization_scheme_param
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.exceptions import McpError
from pydantic import AnyUrl, BaseModel, ConfigDict, Field
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import Receive, Send
from starlette.types import Scope as ASGIScope

from macro_tracker.access import (
    AccessDenied,
    AccessUnavailable,
    AuthorizedConnection,
    ConnectionAuthorizer,
)
from macro_tracker.access import Scope as NutritionScope
from macro_tracker.api import (
    ConsumptionDeletion,
    CorrectedConsumption,
    CorrectionInput,
    DailyTotals,
    DeletionInput,
    FoodSearch,
    History,
    KnownFoodInput,
    LocalDate,
    LoggedFood,
    NewFoodInput,
    account_service,
    apply_correction,
    apply_deletion,
    domain_error_status,
    record_known_food,
    record_new_food,
)
from macro_tracker.dashboard import (
    DESCRIPTION,
    PAGE_META,
    PAGE_TYPE,
    PAGE_URI,
    TOOL_META,
    Dashboard,
    dashboard,
    page_html,
    summary,
)
from macro_tracker.db import Database
from macro_tracker.history import (
    DAYS,
    HISTORY_DESCRIPTION,
    HISTORY_META,
    LINE,
    Lines,
    history,
)
from macro_tracker.identity import ICONS, INSTRUCTIONS, WEBSITE_URL
from macro_tracker.service import MacroError, MacroService


class SearchArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(default="", max_length=200)


class HistoryArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=20, ge=1, le=100, strict=True)
    start_date: LocalDate | None = None
    end_date: LocalDate | None = None


class TotalsArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: LocalDate | None = None


class DashboardArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class KnownFoodArguments(KnownFoodInput):
    food_id: int = Field(gt=0, le=2**63 - 1, strict=True)


class CorrectionArguments(CorrectionInput):
    entry_id: int = Field(gt=0, le=2**63 - 1, strict=True)


class DeletionArguments(DeletionInput):
    entry_id: int = Field(gt=0, le=2**63 - 1, strict=True)


@dataclass(frozen=True)
class Operation[InputT: BaseModel]:
    title: str
    description: str
    scope: NutritionScope
    input_model: type[InputT]
    output_model: type[BaseModel]
    execute: Callable[[MacroService, InputT], dict[str, Any]]
    destructive: bool = False
    meta: dict[str, Any] | None = None
    summarize: Callable[[dict[str, Any]], str] | None = None

    def describe(self, name: str) -> types.Tool:
        read_only = self.scope is NutritionScope.READ
        return types.Tool(
            name=name,
            title=self.title,
            description=self.description,
            inputSchema=self.input_model.model_json_schema(),
            outputSchema=self.output_model.model_json_schema(mode="serialization"),
            annotations=types.ToolAnnotations(
                readOnlyHint=read_only,
                destructiveHint=self.destructive,
                idempotentHint=True,
                openWorldHint=False,
            ),
            _meta=self.meta,
        )

    def call(
        self,
        database: Database,
        connection: AuthorizedConnection,
        arguments: dict[str, Any],
    ) -> dict[str, Any] | types.CallToolResult:
        account = connection.require(self.scope)
        values = self.input_model.model_validate(arguments)
        service = account_service(database, account)
        output = self.execute(service, values)
        body = self.output_model.model_validate(output).model_dump(mode="json")
        if self.summarize is None:
            return body
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=self.summarize(body))],
            structuredContent=body,
        )


OPERATIONS: dict[str, Operation[Any]] = {
    "macro_search_foods": Operation(
        "Search saved foods",
        "Find reusable foods and their current profile versions in the signed-in account.",
        NutritionScope.READ,
        SearchArguments,
        FoodSearch,
        lambda service, values: service.search_items(values.query, include_version=True),
    ),
    "macro_read_history": Operation(
        "Read the food log",
        "Read recent food logs or filter by an inclusive range of effective local dates.",
        NutritionScope.READ,
        HistoryArguments,
        History,
        lambda service, values: service.recent_history(
            values.limit,
            include_event_context=True,
            start_date=values.start_date,
            end_date=values.end_date,
        ),
    ),
    "macro_daily_totals": Operation(
        "See a day's totals",
        "Read nutrient totals for a local date. Omit the date for the account's today.",
        NutritionScope.READ,
        TotalsArguments,
        DailyTotals,
        lambda service, values: service.daily_summary(
            values.day.isoformat() if values.day is not None else None
        ),
    ),
    "macro_show_dashboard": Operation(
        "Show the dashboard",
        DESCRIPTION,
        NutritionScope.READ,
        DashboardArguments,
        Dashboard,
        lambda service, values: dashboard(service.daily_summary()),
        meta=TOOL_META,
        summarize=summary,
    ),
    "macro_show_history": Operation(
        "Show the history",
        HISTORY_DESCRIPTION,
        NutritionScope.READ,
        DashboardArguments,
        Lines,
        lambda service, values: history(service.recent_daily_totals(DAYS)),
        meta=HISTORY_META,
        summarize=lambda _: LINE,
    ),
    "macro_log_known_food": Operation(
        "Log a saved food",
        "Log servings of a known food by ID. Reuse the client key only when retrying this log.",
        NutritionScope.WRITE,
        KnownFoodArguments,
        LoggedFood,
        lambda service, values: record_known_food(service, values.food_id, values),
    ),
    "macro_log_new_food": Operation(
        "Save and log a new food",
        "Create a food from structured per-serving values and log the portion in one action. "
        "When the user asks to log and the label and quantity are clear, log directly with label "
        "provenance. Ask only for the missing or ambiguous detail when needed. "
        "Use estimate provenance for an assistant estimate the user asks to log. "
        "The assistant reads the image and sends structured values. "
        "Send the same client key and values to retry.",
        NutritionScope.WRITE,
        NewFoodInput,
        LoggedFood,
        record_new_food,
    ),
    "macro_correct_consumption": Operation(
        "Correct a log entry",
        "Correct the amount, local date, or notes for one current entry selected from history. "
        "Use its entry ID, confirm ambiguity with the user, and reuse the client key on retry. "
        "The result returns the replacement entry ID.",
        NutritionScope.WRITE,
        CorrectionArguments,
        CorrectedConsumption,
        lambda service, values: apply_correction(service, values.entry_id, values),
    ),
    "macro_delete_consumption": Operation(
        "Delete a log entry",
        "Delete one current entry from history and totals after the user explicitly confirms "
        "the selected entry ID. Reuse the same client key when retrying a confirmed deletion.",
        NutritionScope.WRITE,
        DeletionArguments,
        ConsumptionDeletion,
        lambda service, values: apply_deletion(service, values.entry_id, values),
        destructive=True,
    ),
}


def _tool_error(code: str) -> types.CallToolResult:
    body = {"error": {"code": code}}
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=dumps(body))],
        structuredContent=body,
        isError=True,
    )


# MCP's own code for a resource that does not exist. The SDK does not name it.
RESOURCE_NOT_FOUND = -32002


def _resource_error(code: int, message: str) -> McpError:
    return McpError(types.ErrorData(code=code, message=message))


@dataclass(frozen=True)
class _AuthorizedTransport:
    manager: StreamableHTTPSessionManager
    authorizer: ConnectionAuthorizer
    metadata_url: str

    async def __call__(self, scope: ASGIScope, receive: Receive, send: Send) -> None:
        request = Request(scope, receive=receive)
        scheme, bearer = get_authorization_scheme_param(request.headers.get("Authorization"))
        try:
            connection = await run_in_threadpool(
                self.authorizer.active_connection, bearer if scheme.lower() == "bearer" else None
            )
        except AccessDenied as error:
            headers = (
                {"WWW-Authenticate": f'Bearer resource_metadata="{self.metadata_url}"'}
                if error.status == 401
                else None
            )
            response = JSONResponse(
                {"error": {"code": error.code}}, status_code=error.status, headers=headers
            )
            await response(scope, receive, send)
            return
        except AccessUnavailable:
            response = JSONResponse({"error": {"code": "UNAVAILABLE"}}, status_code=503)
            await response(scope, receive, send)
            return
        request.state.macro_connection = connection
        await self.manager.handle_request(scope, receive, send)


def create_mcp_app(
    database: Database, authorizer: ConnectionAuthorizer, *, allowed_origins: tuple[str, ...] = ()
) -> Starlette:
    """Build the stateless transport at the configured Macro resource URL."""
    resource = urlsplit(authorizer.audience)
    if resource.scheme not in ("http", "https") or not resource.netloc:
        raise ValueError("Macro MCP audience must be an HTTP resource URL")
    endpoint = resource.path or "/"
    origin = f"{resource.scheme}://{resource.netloc}"
    metadata_path = f"/.well-known/oauth-protected-resource{endpoint.rstrip('/')}"
    server: Server[None, Request] = Server(
        "Macro Goblin", instructions=INSTRUCTIONS, website_url=WEBSITE_URL, icons=ICONS
    )

    async def list_tools() -> list[types.Tool]:
        return [operation.describe(name) for name, operation in OPERATIONS.items()]

    async def call_tool(
        name: str, arguments: dict[str, Any]
    ) -> dict[str, Any] | types.CallToolResult:
        operation = OPERATIONS.get(name)
        if operation is None:
            return _tool_error("UNKNOWN_TOOL")
        request = server.request_context.request
        if request is None:
            return _tool_error("UNAUTHENTICATED")
        connection = cast(AuthorizedConnection, request.state.macro_connection)
        try:
            return await run_in_threadpool(operation.call, database, connection, arguments)
        except AccessDenied as error:
            return _tool_error(error.code)
        except (AccessUnavailable, SQLiteError):
            return _tool_error("UNAVAILABLE")
        except MacroError as error:
            return _tool_error(domain_error_status(error)[1])
        except ValueError:
            return _tool_error("INVALID_INPUT")

    def require_read() -> None:
        """Hold the page to the same scope as the tool that shows it."""
        request = server.request_context.request
        if request is None:
            raise _resource_error(types.INVALID_REQUEST, "UNAUTHENTICATED")
        try:
            cast(AuthorizedConnection, request.state.macro_connection).require(NutritionScope.READ)
        except AccessDenied as error:
            raise _resource_error(types.INVALID_REQUEST, error.code) from error

    async def list_resources(_: types.ListResourcesRequest) -> types.ServerResult:
        require_read()
        page = types.Resource(
            uri=AnyUrl(PAGE_URI),
            name="macro-dashboard",
            title="Macro dashboard",
            description="Draws the card that macro_show_dashboard returns.",
            mimeType=PAGE_TYPE,
            _meta=PAGE_META,
        )
        return types.ServerResult(types.ListResourcesResult(resources=[page]))

    async def read_resource(request: types.ReadResourceRequest) -> types.ServerResult:
        require_read()
        if str(request.params.uri) != PAGE_URI:
            raise _resource_error(RESOURCE_NOT_FOUND, "Resource not found")
        page = types.TextResourceContents(
            uri=request.params.uri,
            mimeType=PAGE_TYPE,
            text=await run_in_threadpool(page_html),
            _meta=PAGE_META,
        )
        return types.ServerResult(types.ReadResourceResult(contents=[page]))

    server.list_tools()(list_tools)  # type: ignore[no-untyped-call]
    server.call_tool(validate_input=False)(call_tool)
    server.request_handlers[types.ListResourcesRequest] = list_resources
    server.request_handlers[types.ReadResourceRequest] = read_resource

    manager = StreamableHTTPSessionManager(
        app=server,
        stateless=True,
        json_response=True,
        security_settings=TransportSecuritySettings(
            allowed_hosts=[resource.netloc], allowed_origins=[origin, *allowed_origins]
        ),
        max_request_body_size=64 * 1024,
    )
    transport = _AuthorizedTransport(manager, authorizer, f"{origin}{metadata_path}")

    async def metadata(request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "resource": authorizer.audience,
                "authorization_servers": [authorizer.issuer],
                "scopes_supported": list(NutritionScope),
                "bearer_methods_supported": ["header"],
            }
        )

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        async with manager.run():
            yield

    return Starlette(
        lifespan=lifespan,
        routes=[
            Route(endpoint, transport, methods=["GET", "POST", "DELETE"]),
            Route(metadata_path, metadata),
        ],
    )
