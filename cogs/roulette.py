
import logging
import random

from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

import config
import database


# =====================================
# Roulette Settings
# =====================================

ROULETTE_COST = 500

PRIZES = [
    ("レジェンドキーバンドル", 1.0),
    ("ウルトラキーバンドル", 5.0),
    ("バンドル類どれか1つ", 10.0),
    ("スキンケース3つ", 20.5),
    ("スキンケース1つ", 62.5),
    ("はずれ", 1.0),
]


def draw_prize():
    names = [item[0] for item in PRIZES]
    weights = [item[1] for item in PRIZES]

    return random.choices(
        names,
        weights=weights,
        k=1
    )[0]


def utc_now():
    return datetime.now(timezone.utc)


def format_date(value):
    return value.strftime("%Y/%m/%d %H:%M UTC")


# =====================================
# Roblox ID Claim Modal
# =====================================

class RobloxClaimModal(discord.ui.Modal):

    def __init__(self, history_id, prize, expires_at):
        super().__init__(title="当選景品の申請")

        self.history_id = history_id
        self.prize = prize
        self.expires_at = expires_at

        self.roblox_id = discord.ui.TextInput(
            label="Roblox User ID",
            placeholder="RobloxのユーザーIDを入力",
            min_length=1,
            max_length=20,
            required=True
        )

        self.add_item(self.roblox_id)

    async def on_submit(self, interaction: discord.Interaction):

        roblox_id = self.roblox_id.value.strip()

        if not roblox_id.isdigit():
            await interaction.response.send_message(
                "Roblox User IDは数字のみで入力してください。",
                ephemeral=True
            )
            return

        now = utc_now()

        if now > self.expires_at:
            await interaction.response.send_message(
                "申請期限が過ぎています。",
                ephemeral=True
            )
            return

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で申請してください。",
                ephemeral=True
            )
            return

        success = database.submit_roulette_claim(
            history_id=self.history_id,
            guild_id=interaction.guild.id,
            user_id=interaction.user.id,
            roblox_user_id=roblox_id,
            now=now.isoformat()
        )

        if not success:
            await interaction.response.send_message(
                "この景品は申請済み、または期限切れです。",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "🎉 景品の申請が完了しました！\n"
            f"景品：**{self.prize}**\n"
            "管理者が確認します。",
            ephemeral=True
        )

        # 管理者ログ
        log_channel_id = getattr(
            config,
            "ROULETTE_LOG_CHANNEL_ID",
            None
        )

        if log_channel_id:

            channel = interaction.client.get_channel(
                log_channel_id
            )

            if channel is None:
                try:
                    channel = await interaction.client.fetch_channel(
                        log_channel_id
                    )
                except discord.HTTPException:
                    channel = None

            if channel:

                embed = discord.Embed(
                    title="🎰 ルーレット当選申請",
                    color=discord.Color.gold()
                )

                embed.add_field(
                    name="Discordユーザー",
                    value=interaction.user.mention,
                    inline=False
                )

                embed.add_field(
                    name="景品",
                    value=self.prize,
                    inline=True
                )

                embed.add_field(
                    name="Roblox User ID",
                    value=roblox_id,
                    inline=True
                )

                embed.add_field(
                    name="申請日時",
                    value=format_date(now),
                    inline=False
                )

                await channel.send(embed=embed)

        logging.info(
            "Roulette claim submitted: user=%s prize=%s",
            interaction.user.id,
            self.prize
        )


# =====================================
# Claim Button
# =====================================

class RouletteClaimView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="当選景品を申請する",
        emoji="🎁",
        style=discord.ButtonStyle.success,
        custom_id="obungbot:roulette_claim"
    )
    async def claim_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )
            return

        pending = database.get_pending_roulette(
            interaction.guild.id,
            interaction.user.id
        )

        if not pending:
            await interaction.response.send_message(
                "申請可能な当選景品がありません。",
                ephemeral=True
            )
            return

        # 最新の未申請当選を取得
        history = pending[0]

        expires_at = datetime.fromisoformat(
            history["expires_at"]
        )

        if expires_at <= utc_now():
            await interaction.response.send_message(
                "この当選景品は申請期限切れです。",
                ephemeral=True
            )
            return

        await interaction.response.send_modal(
            RobloxClaimModal(
                history_id=history["id"],
                prize=history["prize"],
                expires_at=expires_at
            )
        )


# =====================================
# Roulette Cog
# =====================================

class Roulette(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):

        # 再起動後も申請ボタンを有効化
        self.bot.add_view(RouletteClaimView())

        logging.info("Roulette system loaded.")

    # =================================
    # Admin Log
    # =================================

    async def send_win_log(
        self,
        guild,
        member,
        prize,
        expires_at
    ):

        log_channel_id = getattr(
            config,
            "ROULETTE_LOG_CHANNEL_ID",
            None
        )

        if not log_channel_id:
            return

        channel = guild.get_channel(log_channel_id)

        if channel is None:
            try:
                channel = await self.bot.fetch_channel(
                    log_channel_id
                )
            except discord.HTTPException:
                return

        embed = discord.Embed(
            title="🎰 ルーレット当選！",
            description=(
                f"{member.mention} さんが当選しました！"
            ),
            color=discord.Color.gold()
        )

        embed.add_field(
            name="景品",
            value=prize,
            inline=False
        )

        embed.add_field(
            name="申請期限",
            value=format_date(expires_at),
            inline=False
        )

        await channel.send(embed=embed)

    # =================================
    # /roulette
    # =================================

    @app_commands.command(
        name="roulette",
        description="500ポイントを使ってルーレットを回します"
    )
    async def roulette(
        self,
        interaction: discord.Interaction
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )
            return

        await interaction.response.defer(
            ephemeral=True
        )

        guild_id = interaction.guild.id
        user_id = interaction.user.id

        # 抽選
        prize = draw_prize()

        now = utc_now()
        expires_at = now + timedelta(days=3)

        # ポイント消費と履歴登録
        result = database.execute_roulette(
            guild_id=guild_id,
            user_id=user_id,
            cost=ROULETTE_COST,
            prize=prize,
            created_at=now.isoformat(),
            expires_at=expires_at.isoformat()
        )

        if not result["success"]:

            await interaction.followup.send(
                "❌ ポイントが不足しています。\n"
                f"必要ポイント：**{ROULETTE_COST} pt**\n"
                f"現在のポイント：**{result['balance']} pt**",
                ephemeral=True
            )
            return

        balance = result["balance"]

        # はずれ
        if prize == "はずれ":

            embed = discord.Embed(
                title="🎰 ルーレット結果",
                description=(
                    "残念！今回ははずれです。\n\n"
                    "**また挑戦してください！**"
                ),
                color=discord.Color.dark_grey()
            )

            embed.add_field(
                name="消費ポイント",
                value=f"{ROULETTE_COST} pt",
                inline=True
            )

            embed.add_field(
                name="残りポイント",
                value=f"{balance} pt",
                inline=True
            )

            await interaction.followup.send(
                embed=embed,
                ephemeral=True
            )

            return

        # 当選
        embed = discord.Embed(
            title="🎉 ルーレット当選！",
            description=(
                f"おめでとうございます！\n\n"
                f"# 🎁 {prize}"
            ),
            color=discord.Color.gold()
        )

        embed.add_field(
            name="消費ポイント",
            value=f"{ROULETTE_COST} pt",
            inline=True
        )

        embed.add_field(
            name="残りポイント",
            value=f"{balance} pt",
            inline=True
        )

        embed.add_field(
            name="申請期限",
            value=format_date(expires_at),
            inline=False
        )

        embed.add_field(
            name="申請方法",
            value=(
                "下のボタンを押してRoblox User IDを入力してください。\n"
                "当選から3日間のみ申請できます。"
            ),
            inline=False
        )

        await interaction.followup.send(
            embed=embed,
            view=RouletteClaimView(),
            ephemeral=True
        )

        # 管理者通知
        try:
            await self.send_win_log(
                interaction.guild,
                interaction.user,
                prize,
                expires_at
            )
        except discord.HTTPException:
            logging.exception(
                "Failed to send roulette win log."
            )


# =====================================
# Extension Setup
# =====================================

async def setup(bot):

    await bot.add_cog(Roulette(bot))

    logging.info("Roulette extension loaded.")
