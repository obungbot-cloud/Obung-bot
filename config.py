
import os
from dotenv import load_dotenv

load_dotenv()

# =====================================
# ObungBot Settings
# =====================================

BOT_NAME = "ObungBot"
BOT_OWNER = "obungdao"
DEFAULT_PREFIX = "!"

# =====================================
# Discord Settings
# =====================================

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()

APPLICATION_ID = int(os.getenv("APPLICATION_ID", "0") or 0)
GUILD_ID = int(os.getenv("GUILD_ID", "0") or 0)

ADMIN_ROLE_ID = int(os.getenv("ADMIN_ROLE_ID", "0") or 0)
VERIFIED_ROLE_ID = int(os.getenv("VERIFIED_ROLE_ID", "0") or 0)
AUTOROLE_ID = int(os.getenv("AUTOROLE_ID", "0") or 0)

# =====================================
# Member / Moderation Logs
# =====================================

MEMBER_LOG_CHANNEL_ID = int(
    os.getenv("MEMBER_LOG_CHANNEL_ID", "0") or 0
)

# =====================================
# Database Settings
# =====================================

DATABASE_PATH = os.getenv(
    "DATABASE_PATH",
    "obungbot.db"
)

# =====================================
# Dashboard Settings
# =====================================

DASHBOARD_HOST = os.getenv(
    "DASHBOARD_HOST",
    "0.0.0.0"
)

DASHBOARD_PORT = int(
    os.getenv("DASHBOARD_PORT", "8080")
)

PUBLIC_BASE_URL = os.getenv(
    "PUBLIC_BASE_URL",
    ""
).rstrip("/")

DISCORD_CLIENT_ID = os.getenv(
    "DISCORD_CLIENT_ID",
    ""
)

DISCORD_CLIENT_SECRET = os.getenv(
    "DISCORD_CLIENT_SECRET",
    ""
)

DISCORD_REDIRECT_URI = os.getenv(
    "DISCORD_REDIRECT_URI",
    ""
)

SESSION_SECRET = os.getenv(
    "SESSION_SECRET",
    ""
)
