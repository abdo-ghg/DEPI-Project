"""FastAPI route modules organized by business domain."""

from src.api.routes.analytics import router as analytics_router
from src.api.routes.chat import router as chat_router
from src.api.routes.documents import router as documents_router
from src.api.routes.installments import router as installments_router
from src.api.routes.system import router as system_router
from src.api.routes.tickets import router as tickets_router
from src.api.routes.transactions import router as transactions_router

ALL_ROUTERS = (
    system_router,
    documents_router,
    transactions_router,
    tickets_router,
    chat_router,
    installments_router,
    analytics_router,
)
