import discord
from discord.ext import commands
import database
BLOCKED_WORDS=[]  # Add server-approved terms here; empty by default.

class AutoMod(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_message(self,message):
        if not message.guild or message.author.bot: return
        if any(word.casefold() in message.content.casefold() for word in BLOCKED_WORDS):
            try:
                await message.delete()
                await database.log_event(message.guild.id,"AUTOMOD",f"Blocked message by {message.author}")
            except discord.Forbidden: pass
async def setup(bot): await bot.add_cog(AutoMod(bot))
