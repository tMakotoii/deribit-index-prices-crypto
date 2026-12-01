import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from decimal import Decimal
from time import monotonic
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings
from app.domain import Ticker
from app.models import Price
from app.repository import PriceRepository
from app.service import MissingPrice, PriceService


class PriceResponse(BaseModel):
    """Public representation with a decimal string and epoch seconds."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    ticker: Ticker
    price: Decimal
    timestamp: int


async def session_dependency(request: Request) -> AsyncIterator[AsyncSession]:
    """Scope a pooled database session to one HTTP request."""
    async with request.app.state.sessions() as session:
        yield session


def service_dependency(session: Annotated[AsyncSession, Depends(session_dependency)]) -> PriceService:
    """Compose a request-scoped repository and service."""
    return PriceService(PriceRepository(session))


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct an independent ASGI application with lifespan-owned resources."""
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(api: FastAPI) -> AsyncIterator[None]:
        engine = create_async_engine(config.database_url, pool_pre_ping=True)
        api.state.sessions = async_sessionmaker(engine)
        try:
            yield
        finally:
            await engine.dispose()

    api = FastAPI(title="Deribit index prices", lifespan=lifespan)
    base = "/api/v1/prices"
    service_arg = Annotated[PriceService, Depends(service_dependency)]

    @api.middleware("http")
    async def log_request(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        started = monotonic()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            logging.getLogger("uvicorn.error").info("%s %s %d %.1fms", request.method,
                request.url.path, status, (monotonic() - started) * 1000)

    @api.get("/health", include_in_schema=False)
    async def health(session: Annotated[AsyncSession, Depends(session_dependency)]) -> dict[str, str]:
        """Check connectivity and existence of the migrated table."""
        await session.execute(text("SELECT id FROM prices LIMIT 0"))
        return {"status": "ok"}

    @api.get(base, response_model=list[PriceResponse])
    async def history(ticker: Ticker, service: service_arg) -> Sequence[Price]:
        """Read the complete history of one ticker."""
        return await service.history(ticker)

    @api.get(base + "/latest", response_model=PriceResponse)
    async def latest(ticker: Ticker, service: service_arg) -> Price:
        """Read the most recent observation."""
        try:
            return await service.latest(ticker)
        except MissingPrice as exc:
            raise HTTPException(404, "No observations for this ticker") from exc

    @api.get(base + "/filter", response_model=list[PriceResponse])
    async def filtered(ticker: Ticker, service: service_arg,
                       from_ts: int | None = Query(None, alias="from", ge=0, le=2**63-1),
                       to_ts: int | None = Query(None, alias="to", ge=0, le=2**63-1)) -> Sequence[Price]:
        """Filter history using optional inclusive UNIX timestamps in seconds."""
        if from_ts is not None and to_ts is not None and from_ts > to_ts:
            raise HTTPException(422, "from must be less than or equal to to")
        return await service.filtered(ticker, from_ts, to_ts)

    return api
