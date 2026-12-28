import os
from dotenv import load_dotenv

load_dotenv()

# Google Cloud Project Config
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
if not PROJECT_ID:
    try:
        import google.auth
        _, PROJECT_ID = google.auth.default()
    except:
        PROJECT_ID = "sinopac-quant-app"

FIRESTORE_DB = "(default)"

# Broker API Config
SHIOAJI_API_KEY = os.getenv("SHIOAJI_API_KEY")
SHIOAJI_SECRET_KEY = os.getenv("SHIOAJI_SECRET_KEY")
MAX_API_KEY = os.getenv("MAX_API_KEY")
MAX_API_SECRET = os.getenv("MAX_API_SECRET")

# App Config
CACHE_DIR = "/tmp/cache"
SYNC_DIR = "/tmp/sync"

# JWT Secret
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 # 1 day

# --- Security (fail closed) ---
# JWT_SECRET must come from the environment / Secret Manager. The old
# hardcoded fallback was publicly readable in this public repo, so any
# token signed with it must be considered forgeable: set a NEW secret.
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET env var is required (at least 32 chars). "
        "Generate one with: python3 -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )

# Comma-separated Google account emails allowed to log in / administer.
# Unset ALLOWED_EMAILS denies every login (see api/services/security.py).
ALLOWED_EMAILS = os.getenv("ALLOWED_EMAILS", "")
ADMIN_EMAILS = os.getenv("ADMIN_EMAILS", "")

# Shared secret for the scheduler wakeup endpoint. Unset = endpoint closed.
WAKEUP_TOKEN = os.getenv("WAKEUP_TOKEN", "")

# Read-only token for the owner's agent to fetch scan results / robot
# status (GET /api/diag/agent-report). Header only; unset = endpoint closed.
# This token cannot trade, change settings, or read credentials.
AGENT_READ_TOKEN = os.getenv("AGENT_READ_TOKEN", "")

# Fernet key for encrypting stored broker/MAX credentials at rest.
# Generate: python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Unset = legacy plaintext storage with a startup warning (see storage_service).
CREDENTIALS_ENCRYPTION_KEY = os.getenv("CREDENTIALS_ENCRYPTION_KEY", "")

# Browser origins allowed by CORS. The production frontend is served
# same-origin, so the default only covers local development.
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if o.strip()
]

# Single USD/TWD fallback when live FX fetch fails (was 31.0/32.5 in places).
USD_TWD_FALLBACK = float(os.getenv("USD_TWD_FALLBACK", "32.0"))
