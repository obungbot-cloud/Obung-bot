
import os
import discord


# =====================================
# 基本設定
# =====================================

BOT_NAME = "ObungBot"
BOT_OWNER = "obungdao"
BOT_VERSION = "0.1.0"

DEFAULT_PREFIX = "!"

APPLICATION_ID = int(
    os.getenv("APPLICATION_ID", "1576587426967847033")
)

GUILD_ID = int(
    os.getenv("GUILD_ID", "0")
) or None

SYNC_COMMANDS = True


# =====================================
# Discord Botトークン
# =====================================

DISCORD_TOKEN = (
    os.getenv("DISCORD_TOKEN")
    or os.getenv("DISCORD_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TOKEN")
)


# =====================================
# データベース
# =====================================

DATABASE_NAME = "obungbot.db"


# =====================================
# 管理者設定
# =====================================

ADMIN_ROLE_ID = int(
    os.getenv("1575143337210417277", "0")
) or None


# =====================================
# 認証設定
# =====================================

VERIFIED_ROLE_ID = int(
    os.getenv("VERIFIED_ROLE_ID", "1575143337185513475")
)

VERIFY_EMOJI_ID = int(
    os.getenv("VERIFY_EMOJI_ID", "1577327321604694046")
)

VERIFY_EMOJI_NAME = "Verify"

VERIFY_EMOJI = discord.PartialEmoji(
    name=VERIFY_EMOJI_NAME,
    id=VERIFY_EMOJI_ID
)

VERIFY_BUTTON_LABEL = "認証する"


# =====================================
# ポイント設定
# =====================================

MESSAGE_MISSION_TARGET = 10
MESSAGE_MISSION_REWARD = 5

VOICE_MISSION_TARGET = 10
VOICE_MISSION_REWARD = 5

ADMIN_GAME_MISSION_REWARD = 10


# =====================================
# ルーレット設定
# =====================================

ROULETTE_COST = 500

ROULETTE_CLAIM_DAYS = 3

ROULETTE_LOG_CHANNEL_ID = int(
    os.getenv("1577340826919641208", "0")
) or None


# =====================================
# 個人チャンネル設定
# =====================================

PRIVATE_CATEGORY_NAME = "個人ポイント"

PRIVATE_CHANNEL_SUFFIX = "private"

ADMIN_CHANNEL_SUFFIX = "admin"


# =====================================
# 起動ログ
# =====================================

print(f"{BOT_NAME} v{BOT_VERSION} config loaded.")
