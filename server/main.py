"""FastAPI application entry point."""

import hashlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

# Load .env from server/ directory (or project root as fallback)
_env_path = Path(__file__).resolve().parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    load_dotenv()  # fallback: try cwd
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from server.config import CATALOG_INDEX_PATH, POLICY_INDEX_PATH, DATA_DIR
from server.indexer.catalog_index import catalog_index as _catalog_idx
from server.indexer.policy_index import policy_index as _policy_idx
from server.llm.deepseek import set_kb_fingerprint
from server.auth import router as auth_router
from server.auth import AuthMiddleware
from server.api.parse import router as parse_router
from server.api.score import router as score_router
from server.api.deep_analysis import router as deep_router
from server.api.adjust import router as adjust_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load indexes on startup."""
    logger.info("Starting 职教产品选题论证大师 server...")

    # Build or load catalog index
    n_catalog = _catalog_idx.build(force=False)
    logger.info(f"Catalog index: {n_catalog} entries")

    # Build or load policy index
    n_policy = _policy_idx.build(force=False)
    logger.info(f"Policy index: {n_policy} chunks")

    # Compute knowledge-base fingerprint for LLM cache key
    _kb_hash = hashlib.sha256()
    for _path in (CATALOG_INDEX_PATH, POLICY_INDEX_PATH):
        if _path.exists():
            _kb_hash.update(_path.read_bytes())
    set_kb_fingerprint(_kb_hash.hexdigest())

    logger.info("Server ready ✓")
    yield
    logger.info("Server shutting down")


app = FastAPI(
    title="职教产品选题论证大师 API",
    description="教育科学出版社 · 选题可行性智能论证平台",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth_router)
app.include_router(parse_router)
app.include_router(score_router)
app.include_router(deep_router)
app.include_router(adjust_router)

# Auth middleware — protects all routes except whitelist
app.add_middleware(AuthMiddleware)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "catalog_entries": len(_catalog_idx.entries),
        "policy_chunks": len(_policy_idx.chunks),
    }


# Static files — serve frontend
app.mount("/", StaticFiles(directory=".", html=True), name="static")
