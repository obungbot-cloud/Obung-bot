
from __future__ import annotations

import logging
import discord

from discord import app_commands
from discord.ext import commands

import config
import database


# =====================================
# ログ設定
# =====================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("ObungBot")


# =====================================
# 読み込む機能一覧
# =====================================

EXTENSIONS = [
    "cogs.control_panel",
    "cogs.moderation",
    "cogs.admin_panel",
    "cogs.verification",
    "cogs.missions",
    "cogs.roulette",
    "cogs.private_channels",
]


# =====================================
# ObungBot本体
# =====================================

class ObungBot(commands.Bot):

    def __init__(self):

        intents = discord.Intents.default()

        intents.guilds = True
        intents.members = True
        intents.message_content = True
        intents.voice_states = True

        super().__init__(
            command_prefix=config.DEFAULT_PREFIX,
            intents=intents,
            application_id=config.APPLICATION_ID
        )

    # ---------------------------------
    # 起動時の処理
    # ---------------------------------

    async def setup_hook(self):

        logger.info("ObungBot setup started.")

        # データベース初期化
        database.initialize_database()

        # Cog読み込み
        for extension in EXTENSIONS:

            try:
                await self.load_extension(extension)
                logger.info("Loaded: %s", extension)

            except Exception:
                logger.exception(
                    "Extension loading failed: %s",
                    extension
                )

        # スラッシュコマンド同期
        if config.SYNC_COMMANDS:

            try:
                if config.GUILD_ID:

                    guild = discord.Object(
                        id=config.GUILD_ID
                    )

                    self.tree.copy_global_to(guild=guild)

                    synced = await self.tree.sync(
                        guild=guild
                    )

                    logger.info(
                        "Guild commands synced: %s",
                        len(synced)
                    )

                else:

                    synced = await self.tree.sync()

                    logger.info(
                        "Global commands synced: %s",
                        len(synced)
                    )

            except Exception:
                logger.exception(
                    "Slash command synchronization failed."
                )

        logger.info("ObungBot setup completed.")

    # ---------------------------------
    # 起動完了
    # ---------------------------------

    async def on_ready(self):

        logger.info(
            "Logged in as %s (%s)",
            self.user,
            self.user.id if self.user else "unknown"
        )

        logger.info(
            "Connected to %s guilds.",
            len(self.guilds)
        )

        await self.change_presence(
            activity=discord.Game(
                name="ObungBot | サーバー管理"
            ),
            status=discord.Status.online
        )

    # ---------------------------------
    # メッセージコマンドのエラー
    # ---------------------------------

    async def on_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError
    ):

        if isinstance(error, commands.CommandNotFound):
            return

        logger.error(
            "Prefix command error: %s",
            error,
            exc_info=error
        )

        await ctx.send(
            "コマンドの実行中にエラーが発生しました。"
        )

    # ---------------------------------
    # スラッシュコマンドのエラー
    # ---------------------------------

    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError
    ):

        logger.error(
            "Application command error: %s",
            error,
            exc_info=error
        )

        message = (
            "コマンドの実行中にエラーが発生しました。"
        )

        if isinstance(
            error,
            app_commands.MissingPermissions
        ):
            message = (
                "このコマンドを使用する権限がありません。"
            )

        elif isinstance(
            error,
            app_commands.CommandOnCooldown
        ):
            message = (
                "少し時間をおいてから再度実行してください。"
            )

        try:

            if interaction.response.is_done():

                await interaction.followup.send(
                    message,
                    ephemeral=True
                )

            else:

                await interaction.response.send_message(
                    message,
                    ephemeral=True
                )

        except discord.HTTPException:
            logger.exception(
                "Failed to send application command error."
            )


# =====================================
# Bot起動
# =====================================

bot = ObungBot()


def main():

    if not config.DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN が設定されていません。"
        )

    bot.run(config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()
