import discord
from discord.ext import commands
import config

class VerifyView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="認証する",style=discord.ButtonStyle.success,custom_id="obungbot:verify")
    async def verify(self,interaction:discord.Interaction,button:discord.ui.Button):
        role=interaction.guild.get_role(config.VERIFIED_ROLE_ID) if config.VERIFIED_ROLE_ID else None
        if role is None:
            return await interaction.response.send_message("認証ロールIDが未設定です。管理者に連絡してください。",ephemeral=True)
        if role in interaction.user.roles:
            return await interaction.response.send_message("すでに認証済みです。",ephemeral=True)
        await interaction.user.add_roles(role,reason="ObungBot button verification")
        await interaction.response.send_message("認証が完了しました！",ephemeral=True)

class Verification(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_ready(self): self.bot.add_view(VerifyView())
    @commands.hybrid_command(name="verify_panel",description="認証パネルを設置します")
    @commands.has_permissions(administrator=True)
    async def verify_panel(self,ctx):
        await ctx.send("サーバーに参加したら下のボタンで認証してください。",view=VerifyView())
async def setup(bot): await bot.add_cog(Verification(bot))
