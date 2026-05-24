import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
import structlog
from agentshield.config import settings
from agentshield.mcp.server import router as mcp_router

def configure_logging(log_level: str):
    """
    Configures standard library logging and structlog processors.
    """
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=numeric_level
    )

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer() if log_level.lower() == "info" else structlog.dev.ConsoleRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info(
        "AgentShield MCP Server Starting Up",
        host=settings.AGENTSHIELD_HOST,
        port=settings.AGENTSHIELD_PORT,
        log_level=settings.LOG_LEVEL,
        policy_dir=settings.AGENTSHIELD_POLICY_DIR
    )
    yield
    # Shutdown actions
    logger.info("AgentShield MCP Server Shutting Down")

configure_logging(settings.LOG_LEVEL)
logger = structlog.get_logger()

app = FastAPI(
    title="agentshield",
    description="The open-source guardian agent framework",
    version="0.1.0",
    lifespan=lifespan
)

# Register endpoints
app.include_router(mcp_router)

@app.get("/health")
async def health_check():
    """
    Basic health check endpoint.
    """
    return {
        "status": "healthy",
        "service": "agentshield",
        "version": "0.1.0"
    }
