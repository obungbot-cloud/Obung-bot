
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

        self.loaded_extensions = []
        self.failed_extensions = []

    # =================================
    # 起動時の処理
    # =================================

    async def setup_hook(self):

        logger.info("================================")
        logger.info("ObungBot setup started.")
        logger.info("================================")

        # データベース初期化
        try:
            database.initialize_database()
            logger.info("Database initialized.")

        except Exception:
            logger.exception("Database initialization failed.")
            raise

        # Cog読み込み
        for extension in EXTENSIONS:

            try:
                await self.load_extension(extension)

                self.loaded_extensions.append(extension)

                logger.info(
                    "Loaded extension: %s",
                    extension
                )

            except Exception:
                self.failed_extensions.append(extension)

                logger.exception(
                    "Extension loading failed: %s",
                    extension
                )

        # 読み込み結果
        logger.info(
            "Loaded extensions: %s/%s",
            len(self.loaded_extensions),
            len(EXTENSIONS)
        )

        if self.failed_extensions:
            logger.error(
                "Failed extensions: %s",
                ", ".join(self.failed_extensions)
            )

        # スラッシュコマンド同期
        if config.SYNC_COMMANDS:

            try:

                if config.GUILD_ID:

                    guild = discord.Object(
                        id=config.GUILD_ID
                    )

                    self.tree.copy_global_to(
                        guild=guild
                    )

                    synced = await self.tree.sync(
                        guild=guild
                    )

                    logger.info(
                        "Guild slash commands synced: %s",
                        len(synced)
                    )

                else:

                    synced = await self.tree.sync()

                    logger.info(
                        "Global slash commands synced: %s",
                        len(synced)
                    )

                command_names = [
                    command.name
                    for command in self.tree.get_commands()
                ]

                logger.info(
                    "Registered slash commands: %s",
                    ", ".join(command_names)
                )

            except Exception:
                logger.exception(
                    "Slash command synchronization failed."
                )

        logger.info("ObungBot setup completed.")

    # =================================
    # 起動完了
    # =================================

    async def on_ready(self):

        logger.info("================================")
        logger.info("ObungBot is online!")
        logger.info("================================")

        logger.info(
            "Logged in as: %s",
            self.user
        )

        logger.info(
            "Bot ID: %s",
            self.user.id if self.user else "unknown"
        )

        logger.info(
            "Connected guilds: %s",
            len(self.guilds)
        )

        await self.change_presence(
            activity=discord.Game(
                name="ObungBot | サーバー管理"
            ),
            status=discord.Status.online
        )

    # =================================
    # メッセージコマンドのエラー
    # =================================

    async def on_command_error(
        self,
        ctx: commands.Context,
        error: commands.CommandError
    ):

        if isinstance(
            error,
            commands.CommandNotFound
        ):
            return

        logger.error(
            "Prefix command error:",
            exc_info=(
                type(error),
                error,
                error.__traceback__
            )
        )

        await ctx.send(
            "コマンドの実行中にエラーが発生しました。"
        )

    # =================================
    # スラッシュコマンドのエラー
    # =================================

    async def on_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError
    ):

        logger.error(
            "Application command error:",
            exc_info=(
                type(error),
                error,
                error.__traceback__
            )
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

    logger.info("Starting ObungBot...")

    bot.run(
        config.DISCORD_TOKEN
    )


if __name__ == "__main__":
    main()
