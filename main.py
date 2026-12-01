
import logging

import discord
from discord.ext import commands

import config
import database


# =====================================
# Logging
# =====================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

logger = logging.getLogger("ObungBot")


# =====================================
# Extensions
# =====================================

EXTENSIONS = [
    "cogs.control_panel",
    "cogs.moderation",
    "cogs.admin_panel",
    "cogs.verification",
    "cogs.missions",
    "cogs.roulette",
]


# =====================================
# ObungBot
# =====================================

class ObungBot(commands.Bot):

    def __init__(self):

        intents = discord.Intents.default()

        intents.members = True
        intents.message_content = True
        intents.voice_states = True

        super().__init__(
            command_prefix=config.DEFAULT_PREFIX,
            intents=intents,
            application_id=config.APPLICATION_ID or None,
        )

    # =================================
    # Startup
    # =================================

    async def setup_hook(self):

        # Database initialization
        database.initialize_database()

        logger.info("Database initialized.")

        # Load extensions
        for extension in EXTENSIONS:

            try:
                await self.load_extension(extension)

                logger.info(
                    "Loaded extension: %s",
                    extension
                )

            except Exception:

                logger.exception(
                    "Failed to load extension: %s",
                    extension
                )

                raise

        # Sync slash commands
        if config.SYNC_COMMANDS:

            if config.GUILD_ID:

                guild = discord.Object(
                    id=config.GUILD_ID
                )

                self.tree.copy_global_to(
                    guild=guild
                )

                await self.tree.sync(
                    guild=guild
                )

                logger.info(
                    "Synced commands to guild: %s",
                    config.GUILD_ID
                )

            else:

                await self.tree.sync()

                logger.info(
                    "Global slash commands synced."
                )

    # =================================
    # Ready
    # =================================

    async def on_ready(self):

        logger.info(
            "Logged in as %s (ID: %s)",
            self.user,
            self.user.id
        )

        logger.info("ObungBot is ready.")

    # =================================
    # Error Handling
    # =================================

    async def on_command_error(
        self,
        context,
        error
    ):

        logger.error(
            "Command error: %s",
            error,
            exc_info=error
        )

    async def on_app_command_error(
        self,
        interaction,
        error
    ):

        logger.error(
            "Application command error: %s",
            error,
            exc_info=error
        )

        if interaction.response.is_done():
            send = interaction.followup.send
        else:
            send = interaction.response.send_message

        if isinstance(
            error,
            app_commands.errors.MissingPermissions
        ):
            await send(
                "このコマンドを使用する権限がありません。",
                ephemeral=True
            )
            return

        try:
            await send(
                "コマンドの実行中にエラーが発生しました。",
                ephemeral=True
            )
        except discord.HTTPException:
            pass


# =====================================
# Main
# =====================================

def main():

    if not config.DISCORD_TOKEN:

        raise RuntimeError(
            "DISCORD_TOKEN is missing. "
            "Set it in FadeHost Environment Variables."
        )

    if not config.APPLICATION_ID:

        raise RuntimeError(
            "APPLICATION_ID is missing."
        )

    bot = ObungBot()

    try:
        bot.run(config.DISCORD_TOKEN)

    except KeyboardInterrupt:
        logger.info("Bot stopped.")

    except Exception:
        logger.exception("Bot crashed.")
        raise


if __name__ == "__main__":
    main()
