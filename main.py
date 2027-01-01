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

EXTENSIONS = [
    "cogs.admin_panel",
    "cogs.control_panel",
    "cogs.moderation",
    "cogs.verification",
    "cogs.automod",
    "cogs.logging_system",
    "cogs.welcome",
    "cogs.reaction_roles",
    "cogs.autorole",
    "cogs.member_logs",
    "cogs.log_channels",
]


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

    async def setup_hook(self):
        await database.init_db()

        for ext in EXTENSIONS:
            try:
                await self.load_extension(ext)
                logging.info("Loaded extension: %s", ext)
            except Exception:
                logging.exception("Failed to load extension: %s", ext)

        # Register application commands globally with Discord.
        try:
            command_names = [command.name for command in self.tree.get_commands()]
            logging.info("Local slash commands before sync: %s", command_names)

            synced = await self.tree.sync()
            synced_names = [command.name for command in synced]
            logging.info(
                "Global slash commands synced (%s): %s",
                len(synced),
                synced_names
            )

            if "log" not in synced_names:
                logging.error(
                    "/log was not included in the synced command list. "
                    "Check whether cogs.log_channels loaded successfully."
                )
        except Exception:
            logging.exception("Failed to sync slash commands.")

    async def on_ready(self):
        logging.info(
            "Logged in as %s (%s)",
            self.user,
            self.user.id
        )
        await self.change_presence(
            activity=discord.Game(name="ObungBot Dashboard")
        )


async def run():
    if not config.DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is missing. "
            "Set it in FadeHost environment variables."
        )

    bot = ObungBot()
    await bot.start(config.DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(run())
