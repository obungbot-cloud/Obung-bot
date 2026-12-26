
import discord
from discord.ext import commands

import database


class Logging(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # ==============================
    # 入室ログ
    # ==============================

    @commands.Cog.listener()
    async def on_member_join(self, member):

        await database.log_event(
            member.guild.id,
            "JOIN",
            f"{member} joined ({member.id})"
        )

    # ==============================
    # 退出ログ
    # ==============================

    @commands.Cog.listener()
    async def on_member_remove(self, member):

        await database.log_event(
            member.guild.id,
            "LEAVE",
            f"{member} left ({member.id})"
        )


async def setup(bot):
    await bot.add_cog(Logging(bot))
