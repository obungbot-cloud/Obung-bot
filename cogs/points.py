import discord
from discord import app_commands
from discord.ext import commands
import database
from utils.permissions import is_admin

class Points(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @app_commands.command(name="points", description="自分のポイントを確認します")
    async def points(self, interaction: discord.Interaction):
        value = await database.get_points(interaction.guild_id, interaction.user.id)
        await interaction.response.send_message(f"現在のポイント：**{value} pt**", ephemeral=True)

    @app_commands.command(name="points_add", description="管理者がポイントを付与・減算します")
    async def points_add(self, interaction: discord.Interaction, member: discord.Member, amount: app_commands.Range[int,-100000,100000]):
        if not is_admin(interaction.user):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        value = await database.add_points(interaction.guild_id, member.id, amount)
        await interaction.response.send_message(f"{member.mention}：{value} pt")
async def setup(bot): await bot.add_cog(Points(bot))
