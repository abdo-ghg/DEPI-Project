"""FastAPI application factory mounting domain routers, auth, CORS, and startup lifespan."""

from fastapi import FastAPI

from src.api.auth import router as auth_router
from src.api.bootstrap import bootstrap_db, lifespan
from src.api.cors import install_cors
from src.api.routes import ALL_ROUTERS
from src.api.routes.analytics import (
    get_feedback_analytics,
    get_intelligence_analytics,
    get_market_data,
    submit_feedback,
)
from src.api.routes.chat import (
    get_chat_conversation,
    list_chat_conversations,
    post_chat_message,
)
from src.api.routes.documents import list_documents, upload_document
from src.api.routes.installments import get_installment_plans, simulate_installment_plan
from src.api.routes.system import get_provider_status, health
from src.api.routes.tickets import (
    get_dashboard_metrics,
    list_responses,
    review_response,
    submit_ticket,
)
from src.api.routes.transactions import get_transaction, list_transactions
from src.api.schemas import (
    ChatMessageRequest,
    FeedbackCreateRequest,
    InstallmentSimulateRequest,
    ReviewActionRequest,
    TicketCreateRequest,
)
from src.config import APP_TITLE, APP_VERSION
from src.services.documents import ingest_document_bytes


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=APP_TITLE,
        version=APP_VERSION,
        lifespan=lifespan,
    )
    install_cors(application)
    application.include_router(auth_router)
    for router in ALL_ROUTERS:
        application.include_router(router)
    return application


app = create_app()

__all__ = [
    "app",
    "create_app",
    "bootstrap_db",
    "ChatMessageRequest",
    "FeedbackCreateRequest",
    "InstallmentSimulateRequest",
    "ReviewActionRequest",
    "TicketCreateRequest",
    "ingest_document_bytes",
    "health",
    "get_provider_status",
    "upload_document",
    "list_documents",
    "get_transaction",
    "list_transactions",
    "get_market_data",
    "submit_ticket",
    "list_responses",
    "review_response",
    "get_dashboard_metrics",
    "get_intelligence_analytics",
    "post_chat_message",
    "list_chat_conversations",
    "get_chat_conversation",
    "submit_feedback",
    "get_feedback_analytics",
    "get_installment_plans",
    "simulate_installment_plan",
]
