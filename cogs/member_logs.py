
import asyncio
import logging
from datetime import datetime, timezone

import discord
from discord.ext import commands

import database

logger = logging.getLogger(__name__)

JOIN_COLOR = 0x35C98A
LEAVE_COLOR = 0xED5555


class MemberLogs(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # =====================================
    # Log Channel
    # =====================================

    async def get_log_channel(self, guild):

        channel_id = await database.get_log_channel(
            guild.id,
            "member"
        )

        if not channel_id:
            logger.warning(
                "%s: 入退室ログチャンネルが未登録です。",
                guild.name
            )
            return None

        channel = guild.get_channel(int(channel_id))

        if channel is None:
            try:
                channel = await guild.fetch_channel(int(channel_id))
            except (discord.NotFound, discord.Forbidden):
                logger.warning(
                    "%s: 入退室ログチャンネルを取得できません。",
                    guild.name
                )
                return None
            except discord.HTTPException:
                logger.exception(
                    "入退室ログチャンネルの取得に失敗しました。"
                )
                return None

        if not isinstance(channel, discord.TextChannel):
            return None

        return channel

    # =====================================
    # Account Created Date
    # =====================================

    def account_created(self, member):

        return discord.utils.format_dt(
            member.created_at,
            style="F"
        )

    # =====================================
    # Check Kick / BAN
    # =====================================

    async def is_kicked_or_banned(self, member):

        await asyncio.sleep(1)

        try:

            for action in (
                discord.AuditLogAction.kick,
                discord.AuditLogAction.ban
            ):

                async for entry in member.guild.audit_logs(
                    limit=10,
                    action=action
                ):

                    if (
                        entry.target
                        and entry.target.id == member.id
                        and (
                            discord.utils.utcnow()
                            - entry.created_at
                        ).total_seconds() < 15
                    ):
                        return True

        except discord.Forbidden:
            logger.warning(
                "%s: 監査ログの閲覧権限がありません。",
                member.guild.name
            )

        except discord.HTTPException:
            logger.exception(
                "監査ログの確認に失敗しました。"
            )

        return False

    # =====================================
    # Member Join
    # =====================================

    @commands.Cog.listener()
    async def on_member_join(self, member):

        channel = await self.get_log_channel(member.guild)

        if channel is None:
            return

        embed = discord.Embed(
            title="メンバー参加",
            color=JOIN_COLOR,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="ユーザー",
            value=member.mention,
            inline=False
        )

        embed.add_field(
            name="ID",
            value=f"`{member.id}`",
            inline=False
        )

        embed.add_field(
            name="アカウント作成日",
            value=self.account_created(member),
            inline=False
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

        embed.set_footer(
            text="ObungBot Member Logs"
        )

        try:
            await channel.send(embed=embed)

        except discord.Forbidden:
            logger.error(
                "入室ログの送信権限がありません。"
            )

        except discord.HTTPException:
            logger.exception(
                "入室ログの送信に失敗しました。"
            )

    # =====================================
    # Member Leave
    # =====================================

    @commands.Cog.listener()
    async def on_member_remove(self, member):

        # BAN・KICKは専用ログに任せる
        if await self.is_kicked_or_banned(member):
            return

        channel = await self.get_log_channel(member.guild)

        if channel is None:
            return

        embed = discord.Embed(
            title="メンバー退出",
            color=LEAVE_COLOR,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="ユーザー",
            value=discord.utils.escape_markdown(member.name),
            inline=False
        )

        embed.add_field(
            name="ID",
            value=f"`{member.id}`",
            inline=False
        )

        embed.add_field(
            name="アカウント作成日",
            value=self.account_created(member),
            inline=False
        )

        # 退出前の所持ロール
        roles = [
            role for role in member.roles
            if role != member.guild.default_role
        ]

        roles.reverse()

        if roles:

            role_text = "\n".join(
                f"・{discord.utils.escape_markdown(role.name)}"
                for role in roles
            )

            if len(role_text) > 1000:
                role_text = role_text[:990] + "\n..."

        else:
            role_text = "ロールなし"

        embed.add_field(
            name="退出前の所持ロール",
            value=role_text,
            inline=False
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

        embed.set_footer(
            text="ObungBot Member Logs"
        )

        try:
            await channel.send(embed=embed)

        except discord.Forbidden:
            logger.error(
                "退出ログの送信権限がありません。"
            )

        except discord.HTTPException:
            logger.exception(
                "退出ログの送信に失敗しました。"
            )


# =====================================
# Setup
# =====================================

async def setup(bot):

    await bot.add_cog(MemberLogs(bot))

    logger.info("Member Logs system loaded.")
