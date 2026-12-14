"""Core configuration for FinTech CX & Market Intelligence SaaS MVP."""

from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
KB_DIR = PROJECT_ROOT / "rag"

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
        "merchant_id": None,
    },
    "token-cust-001-ten-demo-01": {
        "user_id": "USR-CUS-001",
        "tenant_id": "TEN-DEMO-01",
        "role": "customer",
        "customer_id": "CUS-001",
        "merchant_id": None,
    },
    "token-cust-002-ten-demo-01": {
        "user_id": "USR-CUS-002",
        "tenant_id": "TEN-DEMO-01",
        "role": "customer",
        "customer_id": "CUS-002",
        "merchant_id": None,
    },
    "token-merchant-001-ten-demo-01": {
        "user_id": "USR-MER-001",
        "tenant_id": "TEN-DEMO-01",
        "role": "merchant",
        "customer_id": None,
        "merchant_id": "MER-TECH-01",
    },
    "token-merchant-002-ten-demo-01": {
        "user_id": "USR-MER-002",
        "tenant_id": "TEN-DEMO-01",
        "role": "merchant",
        "customer_id": None,
        "merchant_id": "MER-HOME-01",
    },
    "token-staff-ten-demo-02": {
        "user_id": "USR-STAFF-02",
        "tenant_id": "TEN-DEMO-02",
        "role": "staff",
        "customer_id": None,
        "merchant_id": None,
    },
    "token-cust-001-ten-demo-02": {
        "user_id": "USR-CUS-T2-001",
        "tenant_id": "TEN-DEMO-02",
        "role": "customer",
        "customer_id": "CUS-T2-001",
        "merchant_id": None,
    },
    "token-merchant-001-ten-demo-02": {
        "user_id": "USR-MER-T2-001",
        "tenant_id": "TEN-DEMO-02",
        "role": "merchant",
        "customer_id": None,
        "merchant_id": "MER-T2-01",
    },
}
