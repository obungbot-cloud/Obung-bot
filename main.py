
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

        # データベース初期化
        database.initialize_database()

        logging.info("Database initialized.")

        # Cog一覧
        extensions = [
            "cogs.control_panel",
            "cogs.moderation",
            "cogs.admin_panel",
            "cogs.verification",
        ]

        # Cog読み込み
        for extension in extensions:

            try:
                await self.load_extension(extension)

                logging.info(
                    "Loaded extension: %s",
                    extension
                )

            except Exception:
                logging.exception(
                    "Failed to load extension: %s",
                    extension
                )
                raise

        # スラッシュコマンド同期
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

                logging.info(
                    "Synced commands to guild %s",
                    config.GUILD_ID
                )

            else:

                await self.tree.sync()

                logging.info(
                    "Synced global commands."
                )

    # =================================
    # Ready
    # =================================

    async def on_ready(self):

        logging.info(
            "Logged in as %s (ID: %s)",
            self.user,
            self.user.id
        )

        logging.info("ObungBot is ready.")


# =====================================
# Main
# =====================================

def main():

    if not config.DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is missing."
        )

    bot = ObungBot()

    bot.run(config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()
