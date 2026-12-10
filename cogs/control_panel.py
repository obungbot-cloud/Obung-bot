from discord.ext import commands
class ControlPanel(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.hybrid_command(name="help_panel",description="ObungBotの機能一覧")
    async def help_panel(self,ctx):
        await ctx.send("ObungBot機能：Moderation / Points / Missions / Roulette / Verification / Welcome / Logging / AutoMod / Roles")
async def setup(bot): await bot.add_cog(ControlPanel(bot))
