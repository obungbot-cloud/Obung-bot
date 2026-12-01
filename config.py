
import os

# =====================================
# Discord Bot Token
# =====================================

# FadeHostの環境変数から取得
# トークンを直接コードに書かないこと
DISCORD_TOKEN = (
    os.getenv("DISCORD_TOKEN")
    or os.getenv("DISCORD_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TOKEN")
)

# =====================================
# Discord Application Settings
# =====================================

APPLICATION_ID = int(
    os.getenv("APPLICATION_ID", "1574423615556944003")
)

# テストサーバーID（任意）
GUILD_ID = int(os.getenv("GUILD_ID", "0")) or None

# =====================================
# Bot Basic Settings
# =====================================

BOT_NAME = "ObungBot"
BOT_OWNER = "obungdao"
BOT_VERSION = "0.1.0"

# =====================================
# Command Settings
# =====================================

DEFAULT_PREFIX = "!"
SYNC_COMMANDS = True

# =====================================
# Database Settings
# =====================================

DATABASE_NAME = "obungbot.db"

# =====================================
# Verification Settings
# =====================================

# 認証済みロールID
# 必ず自分のサーバーのロールIDに変更
VERIFIED_ROLE_ID = 1575143337185513475

# 認証ボタン
VERIFICATION_BUTTON_LABEL = "認証する"
VERIFICATION_BUTTON_EMOJI = "✅"

# 認証パネル
VERIFICATION_PANEL_TITLE = "🔐 サーバー認証"
VERIFICATION_PANEL_COLOR = 0x2ECC71

# =====================================
# Startup Check
# =====================================

if not DISCORD_TOKEN:
    raise ValueError(
        "DISCORD_TOKEN が設定されていません。"
        "FadeHostのEnvironment Variablesを確認してください。"
    )
