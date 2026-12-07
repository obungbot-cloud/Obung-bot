import discord
from datetime import timedelta
from discord import app_commands
from discord.ext import commands
from utils.permissions import is_admin
import database

class Moderation(commands.Cog):
    def __init__(self, bot): self.bot = bot

    async def admin_check(self, interaction: discord.Interaction):
        return isinstance(interaction.user, discord.Member) and is_admin(interaction.user)

    @app_commands.command(name="ban", description="メンバーをBANします")
    @app_commands.describe(member="対象メンバー", reason="理由")
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "理由なし"):
        if not await self.admin_check(interaction):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        await member.ban(reason=reason)
        await database.log_event(interaction.guild_id, "BAN", f"{member} / {reason}")
        await interaction.response.send_message(f"{member.mention} をBANしました。")

    @app_commands.command(name="kick", description="メンバーをKICKします")
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "理由なし"):
        if not await self.admin_check(interaction):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        await member.kick(reason=reason)
        await database.log_event(interaction.guild_id, "KICK", f"{member} / {reason}")
        await interaction.response.send_message(f"{member.mention} をKICKしました。")

    @app_commands.command(name="timeout", description="メンバーをタイムアウトします")
    async def timeout(self, interaction: discord.Interaction, member: discord.Member, minutes: app_commands.Range[int,1,40320], reason: str = "理由なし"):
        if not await self.admin_check(interaction):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        await member.timeout(discord.utils.utcnow() + timedelta(minutes=minutes), reason=reason)
        await database.log_event(interaction.guild_id, "TIMEOUT", f"{member} / {minutes}m / {reason}")
        await interaction.response.send_message(f"{member.mention} を{minutes}分タイムアウトしました。")

    @app_commands.command(name="untimeout", description="タイムアウトを解除します")
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member):
        if not await self.admin_check(interaction):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        await member.timeout(None)
        await interaction.response.send_message(f"{member.mention} のタイムアウトを解除しました。")

    @app_commands.command(name="clear", description="メッセージを削除します")
    async def clear(self, interaction: discord.Interaction, amount: app_commands.Range[int,1,100]):
        if not await self.admin_check(interaction):
            return await interaction.response.send_message("管理者のみ使用できます。", ephemeral=True)
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount)
        await interaction.followup.send(f"{len(deleted)}件削除しました。")

async def setup(bot): await bot.add_cog(Moderation(bot))
