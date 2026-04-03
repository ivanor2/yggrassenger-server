from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from .database import init_db
from .routers import auth, messages, users
from .config import settings
from .yggdrasil_client import ygg_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Messenger Backend...")

    init_db()
    logger.info("Database initialized")

    if settings.YGGDRASIL_ENABLED:
        logger.info("Initializing Yggdrasil...")
        try:
            ygg_info = await ygg_manager.initialize()
            if ygg_info:
                logger.info(f"Yggdrasil IP: {ygg_info.get('ip', 'N/A')}")
        except Exception as e:
            logger.error(f"Yggdrasil initialization failed: {e}")
    else:
        logger.info("Yggdrasil disabled")

    logger.info("Server ready")
    yield

    logger.info("Shutting down...")
    if settings.YGGDRASIL_ENABLED:
        await ygg_manager.cleanup()


app = FastAPI(
    title="Messenger Backend",
    description="Backend для мессенджера с PostgreSQL и Yggdrasil (SQLModel)",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(messages.router)
app.include_router(users.router)


@app.get("/")
async def root():
    ygg_info = None
    if settings.YGGDRASIL_ENABLED:
        ygg_info = await ygg_manager.get_status()

    return {
        "message": "Messenger Backend API",
        "version": "1.0.0",
        "docs": "/docs",
        "yggdrasil": ygg_info
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/yggdrasil/status")
async def yggdrasil_status():
    if not settings.YGGDRASIL_ENABLED:
        return {"enabled": False}

    status = await ygg_manager.get_status()
    peers = await ygg_manager.get_peers()

    return {
        "enabled": True,
        "status": status,
        "peers_count": len(peers) if peers else 0
    }