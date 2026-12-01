
from __future__ import annotations

import logging
import discord
from discord import app_commands
from discord.ext import commands

import database

logger = logging.getLogger("ObungBot.Missions")

MESSAGE_TARGET = 10
VOICE_TARGET = 10

MESSAGE_REWARD = 5
VOICE_REWARD = 5
ADMIN_GAME_REWARD = 10


def progress_bar(current: int, target: int) -> str:
    current = min(current, target)
    filled = int((current / target) * 10)
    return "🟩" * filled + "⬜" * (10 - filled)


class Missions(commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # =====================================
    # ミッション画面作成
    # =====================================

    async def create_mission_embed(
        self,
        guild_id: int,
        user_id: int
    ) -> discord.Embed:

        points = database.get_points(guild_id, user_id)
        progress = database.get_mission_progress(
            guild_id,
            user_id
        )

        message_count = progress["message_count"]
        voice_count = progress["voice_count"]
        admin_game_done = progress["admin_game_done"]

        message_done = message_count >= MESSAGE_TARGET
        voice_done = voice_count >= VOICE_TARGET

        embed = discord.Embed(
            title="📋 ObungBot｜個人ミッション",
            description=(
                "ミッションを達成してポイントを獲得しよう！\n"
                "進捗状況は自動で更新されます。"
            ),
            color=0x3498DB
        )

        embed.add_field(
            name="💬 メッセージ送信",
            value=(
                f"{progress_bar(message_count, MESSAGE_TARGET)}\n"
                f"`{min(message_count, MESSAGE_TARGET)}/{MESSAGE_TARGET}` 回\n"
                f"報酬：**{MESSAGE_REWARD}pt** "
                f"{'✅ 達成' if message_done else '⏳ 挑戦中'}"
            ),
            inline=False
        )

        embed.add_field(
            name="🔊 VC参加",
            value=(
                f"{progress_bar(voice_count, VOICE_TARGET)}\n"
                f"`{min(voice_count, VOICE_TARGET)}/{VOICE_TARGET}` 回\n"
                f"報酬：**{VOICE_REWARD}pt** "
                f"{'✅ 達成' if voice_done else '⏳ 挑戦中'}"
            ),
            inline=False
        )

        embed.add_field(
            name="🎮 管理者とゲームをプレイ",
            value=(
                f"{'🟩 達成済み' if admin_game_done else '⬜ 未達成'}\n"
                f"報酬：**{ADMIN_GAME_REWARD}pt**"
            ),
            inline=False
        )

        embed.add_field(
            name="💰 現在のポイント",
            value=f"**{points:,} pt**",
            inline=False
        )

        embed.set_footer(
            text="ObungBot Personal Mission System"
        )

        return embed

    # =====================================
    # 個人チャンネル更新
    # =====================================

    async def update_private_channels(
        self,
        guild: discord.Guild,
        member: discord.Member
    ):

        private_cog = self.bot.get_cog("PrivateChannels")

        if private_cog is None:
            logger.warning("PrivateChannels cog is not loaded.")
            return

        try:
            await private_cog.update_member(member)

        except discord.HTTPException:
            logger.exception(
                "Private channel update failed: %s",
                member.id
            )

    # =====================================
    # /mission
    # =====================================

    @app_commands.command(
        name="mission",
        description="自分のミッション進捗を確認します"
    )
    async def mission(
        self,
        interaction: discord.Interaction
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )
            return

        embed = await self.create_mission_embed(
            interaction.guild.id,
            interaction.user.id
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

    # =====================================
    # /point
    # =====================================

    @app_commands.command(
        name="point",
        description="現在のポイントを確認します"
    )
    async def point(
        self,
        interaction: discord.Interaction
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )
            return

        points = database.get_points(
            interaction.guild.id,
            interaction.user.id
        )

        embed = discord.Embed(
            title="💰 ObungBot｜ポイント",
            description=(
                f"現在のポイント：**{points:,} pt**"
            ),
            color=0xF1C40F
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

    # =====================================
    # メッセージ進捗
    # =====================================

    @commands.Cog.listener()
    async def on_message(
        self,
        message: discord.Message
    ):

        if message.guild is None or message.author.bot:
            return

        database.increment_message_progress(
            message.guild.id,
            message.author.id
        )

        member = message.guild.get_member(
            message.author.id
        )

        if member:
            await self.update_private_channels(
                message.guild,
                member
            )

    # =====================================
    # VC参加進捗
    # =====================================

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState
    ):

        if member.bot:
            return

        if before.channel is None and after.channel is not None:

            database.increment_voice_progress(
                member.guild.id,
                member.id
            )

            await self.update_private_channels(
                member.guild,
                member
            )

    # =====================================
    # 管理者によるミッション達成
    # =====================================

    @app_commands.command(
        name="mission-admin-complete",
        description="ゲーム参加ミッションを達成済みにします"
    )
    @app_commands.describe(
        member="達成したメンバー"
    )
    @app_commands.checks.has_permissions(
        manage_guild=True
    )
    async def mission_admin_complete(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):

        database.complete_admin_game_mission(
            interaction.guild.id,
            member.id
        )

        await self.update_private_channels(
            interaction.guild,
            member
        )

        points = database.get_points(
            interaction.guild.id,
            member.id
        )

        embed = discord.Embed(
            title="🎮 ミッション達成！",
            description=(
                f"{member.mention} さんのミッションを"
                "達成済みにしました。\n\n"
                f"獲得ポイント：**{ADMIN_GAME_REWARD}pt**\n"
                f"現在のポイント：**{points:,}pt**"
            ),
            color=0x2ECC71
        )

        await interaction.response.send_message(
            embed=embed
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(Missions(bot))
