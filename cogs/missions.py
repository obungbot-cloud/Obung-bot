
import logging

import discord
from discord import app_commands
from discord.ext import commands

import database


# =====================================
# Mission Settings
# =====================================

MESSAGE_TARGET = 10
VOICE_TARGET = 10

MESSAGE_REWARD = 5
VOICE_REWARD = 5
ADMIN_GAME_REWARD = 10


# =====================================
# Mission Cog
# =====================================

class Missions(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # =================================
    # Progress Bar
    # =================================

    @staticmethod
    def progress_bar(current, maximum=10):

        current = min(current, maximum)

        filled = int(current / maximum * 10)

        return (
            "🟩" * filled
            + "⬜" * (10 - filled)
        )

    # =================================
    # Mission Embed
    # =================================

    def create_mission_embed(self, guild_id, user_id):

        points = database.get_points(
            guild_id,
            user_id
        )

        progress = database.get_mission_progress(
            guild_id,
            user_id
        )

        embed = discord.Embed(
            title="📋 マイミッション",
            description="ObungBotのミッションに挑戦しよう！",
            color=discord.Color.green()
        )

        embed.add_field(
            name="💰 現在の所持ポイント",
            value=f"**{points:,} pt**",
            inline=False
        )

        # ① Message Mission
        message_count = progress["message_count"]

        embed.add_field(
            name="① メッセージ送信",
            value=(
                f"{message_count} / {MESSAGE_TARGET}回\n"
                f"{self.progress_bar(message_count)}\n"
                f"報酬：**+{MESSAGE_REWARD} pt**"
            ),
            inline=False
        )

        # ② Voice Mission
        voice_count = progress["voice_count"]

        embed.add_field(
            name="② VC参加",
            value=(
                f"{voice_count} / {VOICE_TARGET}回\n"
                f"{self.progress_bar(voice_count)}\n"
                f"報酬：**+{VOICE_REWARD} pt**"
            ),
            inline=False
        )

        # ③ Admin Game Mission
        admin_done = progress["admin_game_done"]

        embed.add_field(
            name="③ 管理者とゲーム",
            value=(
                f"{'✅ 達成済み' if admin_done else '未達成'}\n"
                f"報酬：**+{ADMIN_GAME_REWARD} pt**"
            ),
            inline=False
        )

        embed.set_footer(
            text="ObungBot | Mission System"
        )

        return embed

    # =================================
    # /mission
    # =================================

    @app_commands.command(
        name="mission",
        description="自分のミッションと進捗を確認します"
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

        embed = self.create_mission_embed(
            interaction.guild.id,
            interaction.user.id
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

    # =================================
    # /point
    # =================================

    @app_commands.command(
        name="point",
        description="現在の所持ポイントを確認します"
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
            title="💰 ポイント情報",
            description=(
                f"{interaction.user.mention} さんの所持ポイント\n\n"
                f"# {points:,} pt"
            ),
            color=discord.Color.gold()
        )

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

    # =================================
    # Message Mission Listener
    # =================================

    @commands.Cog.listener()
    async def on_message(self, message):

        if message.author.bot:
            return

        if message.guild is None:
            return

        result = database.increment_message_progress(
            message.guild.id,
            message.author.id
        )

        if result["reward"] > 0:

            logging.info(
                "Message mission completed: %s (+%s pt)",
                message.author,
                result["reward"]
            )

            try:
                await message.author.send(
                    f"🎉 メッセージミッション達成！\n"
                    f"**+{result['reward']} pt** 獲得しました！"
                )
            except discord.Forbidden:
                pass

        if result["cycle_completed"]:
            logging.info(
                "All missions completed: %s",
                message.author
            )

    # =================================
    # Voice Mission Listener
    # =================================

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member,
        before,
        after
    ):

        if member.bot:
            return

        if member.guild is None:
            return

        # 新しくVCに参加した場合だけカウント
        if before.channel is None and after.channel is not None:

            result = database.increment_voice_progress(
                member.guild.id,
                member.id
            )

            if result["reward"] > 0:

                logging.info(
                    "Voice mission completed: %s (+%s pt)",
                    member,
                    result["reward"]
                )

                try:
                    await member.send(
                        f"🎉 VC参加ミッション達成！\n"
                        f"**+{result['reward']} pt** 獲得しました！"
                    )
                except discord.Forbidden:
                    pass

    # =================================
    # Admin Game Mission
    # =================================

    @app_commands.command(
        name="mission-admin-complete",
        description="メンバーの管理者とゲームミッションを達成にします"
    )
    @app_commands.describe(
        member="ミッションを達成したメンバー"
    )
    @app_commands.checks.has_permissions(
        manage_guild=True
    )
    async def mission_admin_complete(
        self,
        interaction: discord.Interaction,
        member: discord.Member
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )
            return

        if member.bot:
            await interaction.response.send_message(
                "Botには使用できません。",
                ephemeral=True
            )
            return

        result = database.complete_admin_game_mission(
            interaction.guild.id,
            member.id
        )

        if result["reward"] == 0:

            await interaction.response.send_message(
                f"{member.mention} さんは既に達成済みです。",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            f"🎉 {member.mention} さんのミッションを達成にしました！\n"
            f"💰 **+{result['reward']} pt** 獲得！"
        )

        logging.info(
            "Admin game mission completed for %s",
            member
        )


# =====================================
# Extension Setup
# =====================================

async def setup(bot):

    await bot.add_cog(Missions(bot))

    logging.info(
        "Missions extension loaded."
    )
