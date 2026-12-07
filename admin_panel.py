from discord.ext import commands
class AdminPanel(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.hybrid_command(name="hi",description="ObungBotの応答確認")
    async def hi(self,ctx): await ctx.send("こんにちは！ObungBotは稼働中です。")
async def setup(bot): await bot.add_cog(AdminPanel(bot))
