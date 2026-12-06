"""Core configuration for FinTech CX & Market Intelligence SaaS MVP."""

from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "04_TEST_DATA"
KB_DIR = PROJECT_ROOT / "03_KNOWLEDGE_BASE_AND_RAG"

DATABASE_URL = os.environ.get(
    "DATABASE_URL", f"sqlite:///{(PROJECT_ROOT / 'fintech_mvp.db').as_posix()}"
)
INTERNAL_SERVICE_TOKEN = os.environ.get(
    "INTERNAL_SERVICE_TOKEN", "dev-internal-service-token-change-in-prod"
)

# Trusted demo token registry (simulates verified JWT/session claims on server side).
# Never trust tenant_id or customer_id from unauthenticated request bodies or message text.
TRUSTED_TOKENS: dict[str, dict[str, str | None]] = {
    "token-staff-ten-demo-01": {
        "user_id": "USR-STAFF-01",
        "tenant_id": "TEN-DEMO-01",
        "role": "staff",
        "customer_id": None,
    },
    "token-cust-001-ten-demo-01": {
        "user_id": "USR-CUS-001",
        "tenant_id": "TEN-DEMO-01",
        "role": "customer",
        "customer_id": "CUS-001",
    },
    "token-staff-ten-demo-02": {
        "user_id": "USR-STAFF-02",
        "tenant_id": "TEN-DEMO-02",
        "role": "staff",
        "customer_id": None,
    },
}
