import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db
from .middleware import TimingMiddleware
from .routers import geocoding, routing, saved_routes

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RouteWise API",
    version="0.1.0",
    description="Map-based navigation and route intelligence. "
                "Sprint 1: Get directions / Save route / View route timing.",
    lifespan=lifespan,
)

app.add_middleware(TimingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routing.router)
app.include_router(geocoding.router)
app.include_router(saved_routes.router)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}
