
from __future__ import annotations

import logging
import re

import discord
from discord.ext import commands

import config

logger = logging.getLogger(__name__)

CATEGORY_NAME = "個人ポイント"
PRIVATE_TOPIC_PREFIX = "obungbot-private:"
ADMIN_TOPIC_PREFIX = "obungbot-admin:"


def make_channel_name(name: str, suffix: str, user_id: int) -> str:
    name = name.lower().strip()
    name = re.sub(r"\s+", "-", name)
    name = re.sub(r"[^a-z0-9\-ぁ-んァ-ヶ一-龠]", "", name)
    name = name[:70] or "member"
    return f"{name}-{suffix}-{str(user_id)[-4:]}"


class PrivateChannels(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.synced = False

    def get_admin_role(self, guild: discord.Guild):
        role_id = getattr(config, "ADMIN_ROLE_ID", None)

        if not role_id:
            return None

        return guild.get_role(int(role_id))

    async def get_category(
        self,
        guild: discord.Guild,
        admin_role: discord.Role
    ) -> discord.CategoryChannel:

        category = discord.utils.get(
            guild.categories,
            name=CATEGORY_NAME
        )

        bot_member = guild.me

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=False
            ),
            admin_role: discord.PermissionOverwrite(
                view_channel=True,
                read_message_history=True,
                send_messages=False
            ),
        }

        if bot_member:
            overwrites[bot_member] = discord.PermissionOverwrite(
                view_channel=True,
                read_message_history=True,
                send_messages=True,
                embed_links=True,
                manage_channels=True
            )

        if category is None:
            category = await guild.create_category(
                name=CATEGORY_NAME,
                overwrites=overwrites,
                reason="ObungBot 個人ポイントカテゴリ"
            )
        else:
            await category.edit(
                overwrites=overwrites,
                reason="ObungBot 個人ポイント権限設定"
            )

        return category

    def find_member_channel(
        self,
        category: discord.CategoryChannel,
        prefix: str,
        member_id: int
    ) -> discord.TextChannel | None:

        marker = f"{prefix}{member_id}:"

        for channel in category.text_channels:
            if channel.topic and channel.topic.startswith(marker):
                return channel

        return None

    async def create_or_get_channel(
        self,
        guild: discord.Guild,
        category: discord.CategoryChannel,
        member: discord.Member,
        admin_role: discord.Role,
        admin_only: bool
    ) -> discord.TextChannel:

        if admin_only:
            prefix = ADMIN_TOPIC_PREFIX
            suffix = "admin"
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(
                    view_channel=False
                ),
                admin_role: discord.PermissionOverwrite(
                    view_channel=True,
                    read_message_history=True,
                    send_messages=False
                ),
            }
        else:
            prefix = PRIVATE_TOPIC_PREFIX
            suffix = "private"
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(
                    view_channel=False
                ),
                admin_role: discord.PermissionOverwrite(
                    view_channel=True,
                    read_message_history=True,
                    send_messages=False
                ),
                member: discord.PermissionOverwrite(
                    view_channel=True,
                    read_message_history=True,
                    send_messages=False
                ),
            }

        existing = self.find_member_channel(
            category,
            prefix,
            member.id
        )

        if existing:
            return existing

        channel = await guild.create_text_channel(
            name=make_channel_name(
                member.display_name,
                suffix,
                member.id
            ),
            category=category,
            overwrites=overwrites,
            topic=f"{prefix}{member.id}:message:0",
            reason=f"ObungBot 個人チャンネル作成: {member}"
        )

        return channel

    async def update_channel_message(
        self,
        channel: discord.TextChannel,
        member: discord.Member,
        admin_only: bool
    ):

        missions_cog = self.bot.get_cog("Missions")

        if missions_cog is None:
            logger.warning("Missions cog is not loaded.")
            return

        embed = await missions_cog.create_mission_embed(
            member.guild.id,
            member.id
        )

        if admin_only:
            embed.title = "🔒 ObungBot｜管理者用 個人ポイント情報"
            embed.set_footer(text=f"対象メンバー: {member} ({member.id})")
            prefix = ADMIN_TOPIC_PREFIX
        else:
            embed.title = "📋 ObungBot｜個人ミッション・ポイント"
            embed.set_footer(text="ObungBot Personal Mission System")
            prefix = PRIVATE_TOPIC_PREFIX

        topic = channel.topic or ""
        message_id = 0

        marker = f"{prefix}{member.id}:message:"

        if topic.startswith(marker):
            try:
                message_id = int(topic[len(marker):])
            except ValueError:
                message_id = 0

        message = None

        if message_id:
            try:
                message = await channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden):
                message = None

        if message:
            await message.edit(embed=embed)
        else:
            message = await channel.send(embed=embed)
            await channel.edit(
                topic=f"{prefix}{member.id}:message:{message.id}"
            )

    async def setup_member(self, member: discord.Member):

        if member.bot:
            return

        guild = member.guild
        admin_role = self.get_admin_role(guild)

        if admin_role is None:
            logger.error(
                "ADMIN_ROLE_ID is missing or the role does not exist. "
                "Guild: %s",
                guild.id
            )
            return

        category = await self.get_category(guild, admin_role)

        private_channel = await self.create_or_get_channel(
            guild,
            category,
            member,
            admin_role,
            admin_only=False
        )

        admin_channel = await self.create_or_get_channel(
            guild,
            category,
            member,
            admin_role,
            admin_only=True
        )

        await self.update_channel_message(
            private_channel,
            member,
            admin_only=False
        )

        await self.update_channel_message(
            admin_channel,
            member,
            admin_only=True
        )

    async def update_member(self, member: discord.Member):

        if member.bot:
            return

        guild = member.guild
        admin_role = self.get_admin_role(guild)

        if admin_role is None:
            return

        category = discord.utils.get(
            guild.categories,
            name=CATEGORY_NAME
        )

        if category is None:
            return

        private_channel = self.find_member_channel(
            category,
            PRIVATE_TOPIC_PREFIX,
            member.id
        )

        admin_channel = self.find_member_channel(
            category,
            ADMIN_TOPIC_PREFIX,
            member.id
        )

        if private_channel:
            await self.update_channel_message(
                private_channel,
                member,
                admin_only=False
            )

        if admin_channel:
            await self.update_channel_message(
                admin_channel,
                member,
                admin_only=True
            )

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        try:
            await self.setup_member(member)
        except discord.Forbidden:
            logger.exception(
                "チャンネル作成権限がありません: %s",
                member.id
            )
        except discord.HTTPException:
            logger.exception(
                "チャンネル作成に失敗しました: %s",
                member.id
            )

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):

        category = discord.utils.get(
            member.guild.categories,
            name=CATEGORY_NAME
        )

        if category is None:
            return

        for prefix in (PRIVATE_TOPIC_PREFIX, ADMIN_TOPIC_PREFIX):
            channel = self.find_member_channel(
                category,
                prefix,
                member.id
            )

            if channel:
                try:
                    await channel.delete(
                        reason="メンバー退会による個人チャンネル削除"
                    )
                except discord.HTTPException:
                    logger.exception(
                        "チャンネル削除に失敗しました: %s",
                        channel.id
                    )

    @commands.Cog.listener()
    async def on_ready(self):

        if self.synced:
            return

        self.synced = True

        for guild in self.bot.guilds:
            for member in guild.members:
                try:
                    await self.setup_member(member)
                except discord.Forbidden:
                    logger.exception(
                        "初期チャンネル作成の権限がありません: %s",
                        member.id
                    )
                except discord.HTTPException:
                    logger.exception(
                        "初期チャンネル作成に失敗しました: %s",
                        member.id
                    )


async def setup(bot: commands.Bot):
    await bot.add_cog(PrivateChannels(bot))
