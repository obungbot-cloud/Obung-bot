
from __future__ import annotations

import logging
import random
import re
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

import config
import database

logger = logging.getLogger("ObungBot.Roulette")

ROULETTE_COST = 500
CLAIM_DAYS = 3

PRIZES = [
    ("レジェンドキーバンドル", 1.0),
    ("ウルトラキーバンドル", 5.0),
    ("バンドル類どれか1つ", 10.0),
    ("スキンケース3つ", 20.5),
    ("スキンケース1つ", 62.5),
    ("はずれ", 1.0),
]


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result


def choose_prize() -> str:
    names = [item[0] for item in PRIZES]
    weights = [item[1] for item in PRIZES]

    return random.choices(
        names,
        weights=weights,
        k=1
    )[0]


def valid_roblox_id(value: str) -> bool:
    return bool(
        re.fullmatch(r"[0-9]{1,20}", value)
    )


async def send_admin_log(
    guild: discord.Guild,
    embed: discord.Embed
):
    channel_id = getattr(
        config,
        "ROULETTE_LOG_CHANNEL_ID",
        None
    )

    if not channel_id:
        logger.warning("ROULETTE_LOG_CHANNEL_ID is not set.")
        return

    channel = guild.get_channel(int(channel_id))

    if channel is None:
        try:
            channel = await guild.fetch_channel(int(channel_id))
        except discord.HTTPException:
            logger.exception("Roulette log channel not found.")
            return

    if isinstance(channel, discord.TextChannel):
        try:
            await channel.send(embed=embed)
        except discord.HTTPException:
            logger.exception("Failed to send roulette log.")


class RobloxClaimModal(discord.ui.Modal):

    def __init__(
        self,
        guild_id: int,
        user_id: int,
        history_id: int,
        prize: str
    ):
        super().__init__(
            title="Roblox User ID 申請"
        )

        self.guild_id = guild_id
        self.user_id = user_id
        self.history_id = history_id
        self.prize = prize

        self.roblox_id = discord.ui.TextInput(
            label="Roblox User ID",
            placeholder="数字のRoblox User IDを入力",
            min_length=1,
            max_length=20,
            required=True
        )

        self.add_item(self.roblox_id)

    async def on_submit(
        self,
        interaction: discord.Interaction
    ):

        value = str(self.roblox_id.value).strip()

        if not valid_roblox_id(value):
            await interaction.response.send_message(
                "Roblox User IDは1〜20桁の数字で入力してください。",
                ephemeral=True
            )
            return

        try:
            success = database.submit_roulette_claim(
                self.history_id,
                self.guild_id,
                self.user_id,
                value,
                now_utc().isoformat()
            )
        except Exception:
            logger.exception("Claim submission failed.")
            await interaction.response.send_message(
                "申請処理に失敗しました。管理者に連絡してください。",
                ephemeral=True
            )
            return

        if not success:
            await interaction.response.send_message(
                "申請できません。この当選は期限切れ、または申請済みです。",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "✅ Roblox User IDの申請が完了しました！",
            ephemeral=True
        )

        if interaction.guild:
            embed = discord.Embed(
                title="📨 ルーレット当選申請",
                color=0x3498DB,
                timestamp=now_utc()
            )

            embed.add_field(
                name="Discordユーザー",
                value=f"{interaction.user.mention}\n`{interaction.user.id}`",
                inline=False
            )

            embed.add_field(
                name="景品",
                value=self.prize,
                inline=True
            )

            embed.add_field(
                name="Roblox User ID",
                value=f"`{value}`",
                inline=True
            )

            await send_admin_log(
                interaction.guild,
                embed
            )


class RouletteClaimView(discord.ui.View):

    def __init__(self, history_id: int, prize: str):
        super().__init__(timeout=None)

        self.history_id = history_id
        self.prize = prize

    @discord.ui.button(
        label="Roblox IDを申請する",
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
                "申請できる当選がありません。",
                ephemeral=True
            )
            return

        history_id = pending["id"]
        prize = pending["prize"]

        expires_at = to_timestamp(
            pending["expires_at"]
        )

        if now_utc() > expires_at:
            await interaction.response.send_message(
                "申請期限が終了しています。",
                ephemeral=True
            )
            return

        await interaction.response.send_modal(
            RobloxClaimModal(
                interaction.guild.id,
                interaction.user.id,
                history_id,
                prize
            )
        )


class Roulette(commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="roulette",
        description="500ポイントでルーレットを回します"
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

        await interaction.response.defer(ephemeral=True)

        prize = choose_prize()

        created = now_utc()
        expires = created + timedelta(days=CLAIM_DAYS)

        try:
            result = database.execute_roulette(
                interaction.guild.id,
                interaction.user.id,
                ROULETTE_COST,
                prize,
                created.isoformat(),
                expires.isoformat()
            )
        except Exception:
            logger.exception("Roulette execution failed.")
            await interaction.followup.send(
                "ルーレット処理に失敗しました。ポイントは管理者に確認してください。",
                ephemeral=True
            )
            return

        # execute_roulette が False を返した場合はポイント不足
        if result is False:
            await interaction.followup.send(
                f"ポイントが不足しています！\n"
                f"必要：**{ROULETTE_COST}pt**",
                ephemeral=True
            )
            return

        if prize == "はずれ":
            embed = discord.Embed(
                title="🎰 ObungBot｜ルーレット",
                description=(
                    "残念！今回ははずれでした。\n\n"
                    f"消費ポイント：**{ROULETTE_COST}pt**"
                ),
                color=0x95A5A6
            )

            await interaction.followup.send(
                embed=embed,
                ephemeral=True
            )
            return

        history_id = (
            result.get("id")
            if isinstance(result, dict)
            else None
        )

        embed = discord.Embed(
            title="🎉 ルーレット当選！",
            description=(
                f"おめでとうございます！\n\n"
                f"景品：**{prize}**\n"
                f"消費ポイント：**{ROULETTE_COST}pt**\n\n"
                f"申請期限：**{CLAIM_DAYS}日以内**\n"
                "下のボタンからRoblox User IDを申請してください。"
            ),
            color=0xF1C40F
        )

        if history_id is None:
            pending = database.get_pending_roulette(
                interaction.guild.id,
                interaction.user.id
            )

            if pending:
                history_id = pending["id"]

        if history_id is None:
            await interaction.followup.send(
                "当選は記録されましたが、申請情報を取得できませんでした。管理者に連絡してください。",
                ephemeral=True
            )
            return

        await interaction.followup.send(
            embed=embed,
            view=RouletteClaimView(
                history_id,
                prize
            ),
            ephemeral=True
        )

        log_embed = discord.Embed(
            title="🎉 ルーレット当選",
            description=(
                f"{interaction.user.mention} さんが当選しました！"
            ),
            color=0xF1C40F,
            timestamp=created
        )

        log_embed.add_field(
            name="景品",
            value=prize,
            inline=True
        )

        log_embed.add_field(
            name="申請期限",
            value=discord.utils.format_dt(
                expires,
                style="F"
            ),
            inline=False
        )

        await send_admin_log(
            interaction.guild,
            log_embed
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(Roulette(bot))
