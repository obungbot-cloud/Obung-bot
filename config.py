
import os
import discord

# =====================================
# Discord Bot Token
# =====================================

# FadeHost Environment Variablesから取得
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
    os.getenv("APPLICATION_ID", "1576587426967847033")
)

# テストサーバーID（任意）
GUILD_ID = int(
    os.getenv("GUILD_ID", "0")
) or None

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
VERIFIED_ROLE_ID = 1575143337185513475

# =====================================
# Verification Custom Emoji
# =====================================

# ObungBot専用Verify絵文字
VERIFY_EMOJI = discord.PartialEmoji(
    name="Verify",
    id=1577327321604694046
)

# 認証ボタン設定
VERIFICATION_BUTTON_LABEL = "認証する"
VERIFICATION_BUTTON_EMOJI = VERIFY_EMOJI

# =====================================
# Verification Panel
# =====================================

VERIFICATION_PANEL_TITLE = "🔐 サーバー認証"
VERIFICATION_PANEL_COLOR = 0x2ECC71

# =====================================
# Startup Check
# =====================================

if not DISCORD_TOKEN:
    raise RuntimeError(
        "DISCORD_TOKEN is missing. "
        "Add it in FadeHost Environment Variables."
    )

if APPLICATION_ID <= 0:
    raise ValueError(
        "APPLICATION_ID is invalid."
    )

if VERIFIED_ROLE_ID <= 0:
    raise ValueError(
        "VERIFIED_ROLE_ID is invalid."
    )
