import discord
from discord.ext import commands
import config
class AutoRoles(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_member_join(self,member):
        # Optional: configure a dedicated join role ID in config before enabling.
        role_id=config.AUTOROLE_ID
        role=member.guild.get_role(role_id) if role_id else None
        if role:
            try: await member.add_roles(role,reason="ObungBot autorole")
            except discord.Forbidden: pass
async def setup(bot): await bot.add_cog(AutoRoles(bot))
