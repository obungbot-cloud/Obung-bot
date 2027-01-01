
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
    "cogs.verification",
    "cogs.automod",
    "cogs.logging_system",
    "cogs.welcome",
    "cogs.reaction_roles",
    "cogs.autorole",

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
            # まずグローバル登録を更新
            synced = await self.tree.sync()
            logging.info(
                "Global slash commands synced: %s commands",
                len(synced)
            )

            # 参加中サーバーにもギルドコマンドとして即時反映
            # グローバル反映待ちで /log が表示されない問題を防ぐ
            for guild in self.guilds:
                guild_object = discord.Object(id=guild.id)
                self.tree.copy_global_to(guild=guild_object)
                guild_synced = await self.tree.sync(guild=guild_object)
                logging.info(
                    "Guild slash commands synced: %s (%s), %s commands",
                    guild.name,
                    guild.id,
                    len(guild_synced)
                )

            # GUILD_ID が指定されていて、まだ参加 guild として列挙されない場合にも登録
            if config.GUILD_ID and all(
                guild.id != config.GUILD_ID for guild in self.guilds
            ):
                guild_object = discord.Object(id=config.GUILD_ID)
                self.tree.copy_global_to(guild=guild_object)
                guild_synced = await self.tree.sync(guild=guild_object)
                logging.info(
                    "Configured guild slash commands synced: %s commands",
                    len(guild_synced)
                )

        except Exception:
            logging.exception("Failed to sync slash commands.")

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
