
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
# OpenAI Settings
# =====================================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6.2-sol").strip()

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
# Member Logs Settings
# =====================================

# 管理用・入退室詳細ログ
MEMBER_LOG_CHANNEL_ID = int(
    os.getenv("MEMBER_LOG_CHANNEL_ID", "0") or 0
)

# 公開用・入退室メッセージ
PUBLIC_MEMBER_LOG_CHANNEL_ID = int(
    os.getenv("PUBLIC_MEMBER_LOG_CHANNEL_ID", "0") or 0
)

# =====================================
# Separate Logs Settings
# =====================================

# ロールログ
ROLE_LOG_CHANNEL_ID = int(
    os.getenv("ROLE_LOG_CHANNEL_ID", "0") or 0
)

# コマンドログ
COMMAND_LOG_CHANNEL_ID = int(
    os.getenv("COMMAND_LOG_CHANNEL_ID", "0") or 0
)

# VCログ
VOICE_LOG_CHANNEL_ID = int(
    os.getenv("VOICE_LOG_CHANNEL_ID", "0") or 0
)

# BAN・BAN解除ログ
BAN_LOG_CHANNEL_ID = int(
    os.getenv("BAN_LOG_CHANNEL_ID", "0") or 0
)

# タイムアウト・解除ログ
TIMEOUT_LOG_CHANNEL_ID = int(
    os.getenv("TIMEOUT_LOG_CHANNEL_ID", "0") or 0
)

# キックログ
KICK_LOG_CHANNEL_ID = int(
    os.getenv("KICK_LOG_CHANNEL_ID", "0") or 0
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
