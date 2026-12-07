import discord
from discord.ext import commands
import database
class Logging(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_member_join(self,member):
        await database.log_event(member.guild.id,"JOIN",f"{member} joined ({member.id})")
    @commands.Cog.listener()
    async def on_member_remove(self,member):
        await database.log_event(member.guild.id,"LEAVE",f"{member} left ({member.id})")
    @commands.Cog.listener()
    async def on_message_delete(self,message):
        if message.guild and not message.author.bot:
            await database.log_event(message.guild.id,"MESSAGE_DELETE",f"{message.author}: {message.content[:500]}")
async def setup(bot): await bot.add_cog(Logging(bot))
