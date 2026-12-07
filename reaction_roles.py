import discord
from discord.ext import commands
class ReactionRoles(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.hybrid_command(name="role_button",description="ロール付与ボタンを作成します")
    @commands.has_permissions(administrator=True)
    async def role_button(self,ctx,role:discord.Role):
        view=discord.ui.View(timeout=None)
        button=discord.ui.Button(label=f"{role.name} を取得",style=discord.ButtonStyle.primary)
        async def callback(interaction):
            if role in interaction.user.roles:
                await interaction.response.send_message("すでにロールを持っています。",ephemeral=True)
            else:
                await interaction.user.add_roles(role,reason="Self-service role button")
                await interaction.response.send_message(f"{role.name} を付与しました。",ephemeral=True)
        button.callback=callback
        view.add_item(button)
        await ctx.send("ボタンを押してロールを取得できます。",view=view)
async def setup(bot): await bot.add_cog(ReactionRoles(bot))
