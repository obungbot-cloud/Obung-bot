
import logging

import discord
from discord.ext import commands

import config


# =====================================
# ログ設定
# =====================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)


# =====================================
# ObungBot 本体
# =====================================

class ObungBot(commands.Bot):

    def __init__(self):
        intents = discord.Intents.default()

        intents.members = True
        intents.message_content = True

        super().__init__(
            command_prefix=config.DEFAULT_PREFIX,
            intents=intents,
            application_id=config.APPLICATION_ID or None,
        )

    # =================================
    # 起動時の処理
    # =================================

    async def setup_hook(self):

        # 読み込むCog一覧
        extensions = [
            "cogs.control_panel",
            "cogs.moderation",
            "cogs.admin_panel",
            "cogs.verification",
        ]

        # Cogを読み込む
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
                    "Synced commands to test guild %s",
                    config.GUILD_ID
                )

            else:
                await self.tree.sync()

                logging.info(
                    "Synced global slash commands"
                )

    # =================================
    # Bot起動完了
    # =================================

    async def on_ready():

        logging.info(
            "Logged in as %s (ID: %s)",
            self.user,
            self.user.id
        )

        logging.info("ObungBot is ready.")


# =====================================
# 起動処理
# =====================================

def main():

    if not config.DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is missing. "
            "Add it in FadeHost Environment variables."
        )

    bot = ObungBot()

    bot.run(config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()
