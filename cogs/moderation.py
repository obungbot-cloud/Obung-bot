
import discord
from datetime import timedelta

from discord import app_commands
from discord.ext import commands

from utils.permissions import is_admin
import database
import config


class Moderation(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # =====================================
    # Admin Check
    # =====================================

    async def admin_check(self, interaction):
        return (
            isinstance(interaction.user, discord.Member)
            and is_admin(interaction.user)
        )

    # =====================================
    # Embed Settings
    # =====================================

    COLORS = {
        "success": discord.Color.green(),
        "danger": discord.Color.red(),
        "warning": discord.Color.orange(),
        "info": discord.Color.blue(),
    }

    async def send_log(self, guild, embed):
        channel_id = config.MEMBER_LOG_CHANNEL_ID

        if not channel_id:
            return

        channel = guild.get_channel(channel_id)

        if channel is None:
            try:
                channel = await guild.fetch_channel(channel_id)
            except (discord.NotFound, discord.Forbidden):
                return

        try:
            await channel.send(embed=embed)
        except discord.Forbidden:
            print("ObungBot: ログチャンネルへの送信権限がありません。")

    def create_embed(self, title, description, color):
        embed = discord.Embed(
            title=title,
            description=description,
            color=self.COLORS[color],
            timestamp=discord.utils.utcnow()
        )

        embed.set_footer(
            text="ObungBot ・ MODERATION LOG"
        )

        return embed

    def get_roles(self, member):
        roles = [
            role.name
            for role in reversed(member.roles)
            if role != member.guild.default_role
        ]

        if not roles:
            return "なし"

        result = "\n".join(f"・{name}" for name in roles)

        if len(result) > 1024:
            result = result[:1000] + "\n・その他..."

        return result

    # =====================================
    # Member Join
    # =====================================

    @commands.Cog.listener()
    async def on_member_join(self, member):

        embed = self.create_embed(
            "メンバー入室",
            "メンバーがサーバーに参加しました！",
            "success"
        )

        embed.add_field(
            name="ユーザー",
            value=member.mention,
            inline=False
        )

        embed.add_field(
            name="ユーザーID",
            value=f"`{member.id}`",
            inline=False
        )

        embed.add_field(
            name="アカウント作成日",
            value=discord.utils.format_dt(
                member.created_at, style="F"
            ),
            inline=False
        )

        await self.send_log(member.guild, embed)

    # =====================================
    # Member Leave
    # =====================================

    async def is_moderation_removal(self, member):
        """キック・BANによる退出なら通常の退室ログを出さない"""

        try:
            async for entry in member.guild.audit_logs(
                limit=10,
                action=discord.AuditLogAction.kick
            ):
                if (
                    entry.target
                    and entry.target.id == member.id
                    and (discord.utils.utcnow() - entry.created_at).total_seconds() < 15
                ):
                    return True

            async for entry in member.guild.audit_logs(
                limit=10,
                action=discord.AuditLogAction.ban
            ):
                if (
                    entry.target
                    and entry.target.id == member.id
                    and (discord.utils.utcnow() - entry.created_at).total_seconds() < 15
                ):
                    return True

        except (discord.Forbidden, discord.HTTPException):
            pass

        return False

    @commands.Cog.listener()
    async def on_member_remove(self, member):

        if await self.is_moderation_removal(member):
            return

        embed = self.create_embed(
            "メンバー退室",
            "メンバーがサーバーから退出しました。",
            "danger"
        )

        embed.add_field(
            name="ユーザー",
            value=f"{member.name}",
            inline=False
        )

        embed.add_field(
            name="ユーザーID",
            value=f"`{member.id}`",
            inline=False
        )

        embed.add_field(
            name="退出前の所持ロール",
            value=self.get_roles(member),
            inline=False
        )

        await self.send_log(member.guild, embed)

    # =====================================
    # BAN
    # =====================================

    @app_commands.command(
        name="ban",
        description="メンバーをBANします"
    )
    @app_commands.describe(
        member="対象メンバー",
        reason="BAN理由"
    )
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "理由なし"
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        roles = self.get_roles(member)

        await member.ban(reason=reason)

        embed = self.create_embed(
            "メンバーBAN",
            "メンバーがBANされました。",
            "danger"
        )

        embed.add_field(name="対象者", value=f"{member}", inline=False)
        embed.add_field(name="ユーザーID", value=f"`{member.id}`", inline=False)
        embed.add_field(name="実行者", value=interaction.user.mention, inline=False)
        embed.add_field(name="理由", value=reason, inline=False)
        embed.add_field(name="BAN前の所持ロール", value=roles, inline=False)

        await self.send_log(interaction.guild, embed)

        await database.log_event(
            interaction.guild_id,
            "BAN",
            f"{member} / {reason}"
        )

        await interaction.response.send_message(
            f"{member} をBANしました。"
        )

    # =====================================
    # UNBAN
    # =====================================

    @app_commands.command(
        name="unban",
        description="BANを解除します"
    )
    @app_commands.describe(
        user_id="対象ユーザーのDiscord ID",
        reason="解除理由"
    )
    async def unban(
        self,
        interaction: discord.Interaction,
        user_id: str,
        reason: str = "理由なし"
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        try:
            user = discord.Object(id=int(user_id))
            await interaction.guild.unban(user, reason=reason)

        except ValueError:
            return await interaction.response.send_message(
                "正しいユーザーIDを入力してください。",
                ephemeral=True
            )

        except discord.NotFound:
            return await interaction.response.send_message(
                "そのユーザーはBANされていません。",
                ephemeral=True
            )

        embed = self.create_embed(
            "BAN解除",
            "ユーザーのBANが解除されました。",
            "success"
        )

        embed.add_field(name="ユーザーID", value=f"`{user_id}`", inline=False)
        embed.add_field(name="実行者", value=interaction.user.mention, inline=False)
        embed.add_field(name="理由", value=reason, inline=False)

        await self.send_log(interaction.guild, embed)

        await interaction.response.send_message(
            f"ユーザーID `{user_id}` のBANを解除しました。"
        )

    # =====================================
    # KICK
    # =====================================

    @app_commands.command(
        name="kick",
        description="メンバーをKICKします"
    )
    @app_commands.describe(
        member="対象メンバー",
        reason="理由"
    )
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str = "理由なし"
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        await member.kick(reason=reason)

        embed = self.create_embed(
            "メンバーキック",
            "メンバーがサーバーからキックされました。",
            "danger"
        )

        embed.add_field(name="対象者", value=str(member), inline=False)
        embed.add_field(name="ユーザーID", value=f"`{member.id}`", inline=False)
        embed.add_field(name="実行者", value=interaction.user.mention, inline=False)
        embed.add_field(name="理由", value=reason, inline=False)

        await self.send_log(interaction.guild, embed)

        await database.log_event(
            interaction.guild_id,
            "KICK",
            f"{member} / {reason}"
        )

        await interaction.response.send_message(
            f"{member.mention} をKICKしました。"
        )

    # =====================================
    # TIMEOUT
    # =====================================

    @app_commands.command(
        name="timeout",
        description="メンバーをタイムアウトします"
    )
    @app_commands.describe(
        member="対象メンバー",
        minutes="時間（分）",
        reason="理由"
    )
    async def timeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: app_commands.Range[int, 1, 40320],
        reason: str = "理由なし"
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        await member.timeout(
            discord.utils.utcnow() + timedelta(minutes=minutes),
            reason=reason
        )

        embed = self.create_embed(
            "タイムアウト",
            "メンバーがタイムアウトされました。",
            "warning"
        )

        embed.add_field(name="対象者", value=member.mention, inline=False)
        embed.add_field(name="実行者", value=interaction.user.mention, inline=False)
        embed.add_field(name="理由", value=reason, inline=False)
        embed.add_field(name="期間", value=f"{minutes}分", inline=False)

        await self.send_log(interaction.guild, embed)

        await database.log_event(
            interaction.guild_id,
            "TIMEOUT",
            f"{member} / {minutes}m / {reason}"
        )

        await interaction.response.send_message(
            f"{member.mention} を{minutes}分タイムアウトしました。"
        )

    # =====================================
    # UNTIMEOUT
    # =====================================

    @app_commands.command(
        name="untimeout",
        description="タイムアウトを解除します"
    )
    async def untimeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        await member.timeout(None)

        embed = self.create_embed(
            "タイムアウト解除",
            "タイムアウトが解除されました。",
            "success"
        )

        embed.add_field(name="対象者", value=member.mention, inline=False)
        embed.add_field(name="実行者", value=interaction.user.mention, inline=False)

        await self.send_log(interaction.guild, embed)

        await interaction.response.send_message(
            f"{member.mention} のタイムアウトを解除しました。"
        )

    # =====================================
    # CLEAR
    # =====================================

    @app_commands.command(
        name="clear",
        description="メッセージを削除します"
    )
    async def clear(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100]
    ):

        if not await self.admin_check(interaction):
            return await interaction.response.send_message(
                "管理者のみ使用できます。",
                ephemeral=True
            )

        await interaction.response.defer(ephemeral=True)

        deleted = await interaction.channel.purge(limit=amount)

        await interaction.followup.send(
            f"{len(deleted)}件削除しました。"
        )


async def setup(bot):
    await bot.add_cog(Moderation(bot))
