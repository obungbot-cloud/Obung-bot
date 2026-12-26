
import logging

import discord
from discord.ext import commands

import config
import database

logger = logging.getLogger(__name__)

LOG_CATEGORY_NAME = "ObungBot｜ログ"

# チャンネル名とデータベース保存用の識別名
LOG_CHANNELS = {
    "member": "入退室ログ",
    "role": "ロールログ",
    "command": "コマンドログ",
    "voice": "VCログ",
    "ban": "バンログ",
    "timeout": "タイムアウトログ",
    "kick": "キックログ",
}


class LogChannels(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self._ready_once = False

    # =====================================
    # Create Log Channels
    # =====================================

    async def create_log_channels(self, guild):

        admin_role_id = getattr(config, "ADMIN_ROLE_ID", 0)

        if not admin_role_id:
            logger.error(
                "%s: ADMIN_ROLE_ID が設定されていません。",
                guild.name
            )
            return

        admin_role = guild.get_role(int(admin_role_id))

        if admin_role is None:
            logger.error(
                "%s: 管理者ロールが見つかりません。",
                guild.name
            )
            return

        # =================================
        # Permission Settings
        # =================================

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=False
            ),

            admin_role: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                embed_links=True,
                attach_files=True
            ),
        }

        bot_member = guild.me

        if bot_member:
            overwrites[bot_member] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                manage_channels=True,
                embed_links=True,
                attach_files=True
            )

        try:

            # =================================
            # Find or Create Category
            # =================================

            category = discord.utils.get(
                guild.categories,
                name=LOG_CATEGORY_NAME
            )

            if category is None:

                category = await guild.create_category(
                    name=LOG_CATEGORY_NAME,
                    overwrites=overwrites,
                    reason="ObungBot ログカテゴリー自動作成"
                )

                logger.info(
                    "%s: ログカテゴリーを作成しました。",
                    guild.name
                )

            else:

                await category.edit(
                    overwrites=overwrites,
                    reason="ObungBot ログカテゴリー権限設定"
                )

            # =================================
            # Create or Find 7 Channels
            # =================================

            for log_type, channel_name in LOG_CHANNELS.items():

                channel = discord.utils.get(
                    category.text_channels,
                    name=channel_name
                )

                if channel is None:

                    channel = await guild.create_text_channel(
                        name=channel_name,
                        category=category,
                        reason="ObungBot ログチャンネル自動作成"
                    )

                    logger.info(
                        "%s: %s を作成しました。",
                        guild.name,
                        channel_name
                    )

                # チャンネルIDをサーバーごとに保存
                await database.set_log_channel(
                    guild.id,
                    log_type,
                    channel.id
                )

                logger.info(
                    "%s: %s のIDを保存しました。",
                    guild.name,
                    channel_name
                )

            logger.info(
                "%s: ログチャンネルの確認・登録が完了しました。",
                guild.name
            )

        except discord.Forbidden:
            logger.error(
                "%s: チャンネル作成・編集権限がありません。",
                guild.name
            )

        except discord.HTTPException:
            logger.exception(
                "%s: ログチャンネルの作成に失敗しました。",
                guild.name
            )

        except Exception:
            logger.exception(
                "%s: ログチャンネル処理中にエラーが発生しました。",
                guild.name
            )

    # =====================================
    # New Guild
    # =====================================

    @commands.Cog.listener()
    async def on_guild_join(self, guild):

        await self.create_log_channels(guild)

    # =====================================
    # Bot Ready
    # =====================================

    @commands.Cog.listener()
    async def on_ready(self):

        if self._ready_once:
            return

        self._ready_once = True

        for guild in self.bot.guilds:
            await self.create_log_channels(guild)


# =====================================
# Setup
# =====================================

async def setup(bot):

    await bot.add_cog(LogChannels(bot))

    logger.info("Log Channels system loaded.")
