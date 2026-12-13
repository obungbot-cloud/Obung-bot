
import logging
import discord
from discord.ext import commands
from datetime import datetime, timezone

import config

logger = logging.getLogger(__name__)

# =====================================
# ObungBot Member Logs
# =====================================

JOIN_COLOR = 0x35C98A
LEAVE_COLOR = 0xED5555

LOG_CHANNEL_ID = getattr(
    config,
    "MEMBER_LOG_CHANNEL_ID",
    0
)


class MemberLogs(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # =================================
    # Log Channel
    # =================================

    def get_log_channel(self, guild):

        channel_id = getattr(
            config,
            "MEMBER_LOG_CHANNEL_ID",
            0
        )

        if not channel_id:
            logger.error("MEMBER_LOG_CHANNEL_ID is not configured.")
            return None

        channel = guild.get_channel(int(channel_id))

        if channel is None:
            logger.error("Member log channel not found: %s", channel_id)
            return None

        return channel

    # =================================
    # Account Created Date
    # =================================

    def account_created(self, member):

        return discord.utils.format_dt(
            member.created_at,
            style="F"
        )

    # =================================
    # Event Date
    # =================================

    def event_date(self):

        return discord.utils.format_dt(
            datetime.now(timezone.utc),
            style="F"
        )

    # =================================
    # Member Join
    # =================================

    @commands.Cog.listener()
    async def on_member_join(self, member):

        channel = self.get_log_channel(member.guild)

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
            logger.error("Cannot send join log. Check channel permissions.")

        except discord.HTTPException:
            logger.exception("Failed to send member join log.")

    # =================================
    # Member Leave
    # =================================

    @commands.Cog.listener()
    async def on_member_remove(self, member):

        channel = self.get_log_channel(member.guild)

        if channel is None:
            return

        embed = discord.Embed(
            title="メンバー退出",
            color=LEAVE_COLOR,
            timestamp=datetime.now(timezone.utc)
        )

        embed.add_field(
            name="ユーザー",
            value=f"{discord.utils.escape_markdown(member.name)} "
                  f"({member.mention})",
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

        # 退出時点で取得できるロール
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
            name="所有ロール",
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
            logger.error("Cannot send leave log. Check channel permissions.")

        except discord.HTTPException:
            logger.exception("Failed to send member leave log.")


# =====================================
# Setup
# =====================================

async def setup(bot):

    await bot.add_cog(
        MemberLogs(bot)
    )

    logger.info("Member Logs system loaded.")
