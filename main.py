
import asyncio
import logging

import discord
from discord.ext import commands

import config
import database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

# =====================================
# ObungBot Extensions
# =====================================

EXTENSIONS = [
    "cogs.admin_panel",
    "cogs.control_panel",
    "cogs.moderation",
    "cogs.points",
    "cogs.missions",
    "cogs.roulette",
    "cogs.verification",
    "cogs.private_channels",
    "cogs.automod",
    "cogs.logging_system",
    "cogs.welcome",
    "cogs.reaction_roles",
    "cogs.autorole",
    "cogs.custom_commands",

    # Member Logs
    "cogs.member_logs",

    # Automatic Log Channels
    "cogs.log_channels",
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
            application_id=config.APPLICATION_ID or None
        )

    # =================================
    # Setup
    # =================================

    async def setup_hook(self):

        await database.init_db()

        for ext in EXTENSIONS:

            try:
                await self.load_extension(ext)

                logging.info(
                    "Loaded extension: %s",
                    ext
                )

            except Exception:

                logging.exception(
                    "Failed to load extension: %s",
                    ext
                )

        # Slash Command Sync
        try:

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

            else:

                await self.tree.sync()

            logging.info("Slash commands synced.")

        except Exception:

            logging.exception(
                "Failed to sync slash commands."
            )

    # =================================
    # Ready
    # =================================

    async def on_ready(self):

        logging.info(
            "Logged in as %s (%s)",
            self.user,
            self.user.id
        )

        await self.change_presence(
            activity=discord.Game(
                name="ObungBot Dashboard"
            )
        )


# =====================================
# Run
# =====================================

async def run():

    if not config.DISCORD_TOKEN:

        raise RuntimeError(
            "DISCORD_TOKEN is missing. "
            "Set it in FadeHost environment variables."
        )

    bot = ObungBot()

    await bot.start(
        config.DISCORD_TOKEN
    )


if __name__ == "__main__":

    asyncio.run(run())
