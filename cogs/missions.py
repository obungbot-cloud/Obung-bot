
from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

import database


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

    async def create_mission_embed(
        self,
        guild_id: int,
        user_id: int
    ) -> discord.Embed:

        points = database.get_points(guild_id, user_id)
        progress = database.get_mission_progress(guild_id, user_id)

        message_count = progress["message_count"]
        voice_count = progress["voice_count"]
        admin_game_done = progress["admin_game_done"]

        message_done = message_count >= MESSAGE_TARGET
        voice_done = voice_count >= VOICE_TARGET

        embed = discord.Embed(
            title="📋 ObungBot｜ミッション",
            description=(
                "ミッションを達成してポイントを獲得しよう！\n"
                "すべて達成すると、次のミッションに更新されます。"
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
            name="🔊 ボイスチャンネル参加",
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

        embed.set_footer(text="ObungBot Mission System")

        return embed

    @app_commands.command(
        name="mission",
        description="自分のミッションと進行状況を確認します"
    )
    async def mission(self, interaction: discord.Interaction):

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

    @app_commands.command(
        name="point",
        description="自分の現在のポイントを確認します"
    )
    async def point(self, interaction: discord.Interaction):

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
                f"{interaction.user.mention} さんの現在のポイントは\n"
                f"**{points:,} pt** です！"
            ),
            color=0xF1C40F
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):

        if message.guild is None or message.author.bot:
            return

        database.increment_message_progress(
            message.guild.id,
            message.author.id
        )

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState
    ):

        if member.bot:
            return

        # VCに新しく参加したときだけカウント
        if before.channel is None and after.channel is not None:
            database.increment_voice_progress(
                member.guild.id,
                member.id
            )

    @app_commands.command(
        name="mission-admin-complete",
        description="管理者がゲーム参加ミッションを達成済みにします"
    )
    @app_commands.describe(
        member="ミッションを達成したメンバー"
    )
    @app_commands.checks.has_permissions(manage_guild=True)
    async def mission_admin_complete(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):

        database.complete_admin_game_mission(
            interaction.guild.id,
            member.id
        )

        points = database.get_points(
            interaction.guild.id,
            member.id
        )

        embed = discord.Embed(
            title="🎮 ミッション達成！",
            description=(
                f"{member.mention} さんの\n"
                "「管理者とゲームをプレイ」ミッションを"
                "達成済みにしました！\n\n"
                f"獲得ポイント：**{ADMIN_GAME_REWARD}pt**\n"
                f"現在のポイント：**{points:,}pt**"
            ),
            color=0x2ECC71
        )

        await interaction.response.send_message(embed=embed)

    @mission_admin_complete.error
    async def mission_admin_complete_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError
    ):

        if isinstance(
            error,
            app_commands.MissingPermissions
        ):
            message = "このコマンドはサーバー管理権限を持つ人だけが使えます。"
        else:
            message = "処理中にエラーが発生しました。"

        if interaction.response.is_done():
            await interaction.followup.send(
                message,
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                message,
                ephemeral=True
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(Missions(bot))
