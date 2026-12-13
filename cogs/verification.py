
import logging

import discord
from discord.ext import commands

import config

logger = logging.getLogger(__name__)

# =====================================
# ObungBot Verification Settings
# =====================================

VERIFY_EMOJI_NAME = "Verify"
VERIFY_EMOJI_ID = 1577327321604694046

VERIFY_BUTTON_LABEL = "認証する"
VERIFY_CUSTOM_ID = "obungbot:verify"

VERIFIED_MESSAGE = "認証が完了しました！"
ALREADY_VERIFIED_MESSAGE = "認証済みです！"


def verify_emoji():
    return f"<:Verify:{VERIFY_EMOJI_ID}>"


# =====================================
# Verification View
# =====================================

class VerifyView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label=VERIFY_BUTTON_LABEL,
        style=discord.ButtonStyle.success,
        custom_id=VERIFY_CUSTOM_ID,
        emoji=discord.PartialEmoji(
            name=VERIFY_EMOJI_NAME,
            id=VERIFY_EMOJI_ID
        )
    )
    async def verify(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):

        await interaction.response.defer(ephemeral=True)

        if interaction.guild is None:
            return await interaction.followup.send(
                "サーバー内で使用してください。",
                ephemeral=True
            )

        if not isinstance(interaction.user, discord.Member):
            return await interaction.followup.send(
                "メンバー情報を取得できませんでした。",
                ephemeral=True
            )

        role_id = getattr(config, "VERIFIED_ROLE_ID", 0)

        if not role_id:
            return await interaction.followup.send(
                "認証ロールIDが設定されていません。",
                ephemeral=True
            )

        role = interaction.guild.get_role(int(role_id))

        if role is None:
            return await interaction.followup.send(
                "認証ロールが見つかりません。",
                ephemeral=True
            )

        member = interaction.user

        if role in member.roles:
            return await interaction.followup.send(
                f"{verify_emoji()} {ALREADY_VERIFIED_MESSAGE}",
                ephemeral=True
            )

        if role >= interaction.guild.me.top_role:
            return await interaction.followup.send(
                "Botのロールを認証ロールより上に移動してください。",
                ephemeral=True
            )

        try:
            await member.add_roles(
                role,
                reason="ObungBot Verification"
            )

            await interaction.followup.send(
                f"{verify_emoji()} {VERIFIED_MESSAGE}\n"
                "サーバーをお楽しみください。",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.followup.send(
                "Botにロールを付与する権限がありません。",
                ephemeral=True
            )

        except discord.HTTPException:
            logger.exception("Verification role assignment failed")

            await interaction.followup.send(
                "認証に失敗しました。時間をおいて再度お試しください。",
                ephemeral=True
            )


# =====================================
# Verification Cog
# =====================================

class Verification(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="verify_panel",
        description="サーバー認証パネルを設置します"
    )
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def verify_panel(self, ctx):

        embed = discord.Embed(
            title="🔐 サーバー認証",
            description=(
                "ObungBotの認証システムへようこそ！\n\n"
                "サーバーを利用するには認証が必要です。\n\n"
                "下の認証ボタンを押してください。\n\n"
                f"{verify_emoji()} 認証が完了すると認証済みロールが付与されます。"
            ),
            color=discord.Color.green()
        )

        embed.set_footer(
            text="ObungBot Verification System"
        )

        await ctx.send(
            embed=embed,
            view=VerifyView()
        )


# =====================================
# Setup
# =====================================

async def setup(bot):

    bot.add_view(VerifyView())

    await bot.add_cog(
        Verification(bot)
    )
