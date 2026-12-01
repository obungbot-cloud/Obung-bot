
import discord
from discord import app_commands
from discord.ext import commands

import config


class VerificationView(discord.ui.View):

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label=config.VERIFICATION_BUTTON_LABEL,
        emoji=config.VERIFICATION_BUTTON_EMOJI,
        style=discord.ButtonStyle.success,
        custom_id="obungbot:verification"
    )
    async def verify_button(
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

        guild = interaction.guild
        member = interaction.user

        if not isinstance(member, discord.Member):
            await interaction.response.send_message(
                "メンバー情報を取得できませんでした。",
                ephemeral=True
            )
            return

        # 認証ロール取得
        role = guild.get_role(config.VERIFIED_ROLE_ID)

        if role is None:
            await interaction.response.send_message(
                "認証ロールが見つかりません。",
                ephemeral=True
            )
            return

        # Bot権限確認
        bot_member = guild.me

        if bot_member is None:
            await interaction.response.send_message(
                "Bot情報を取得できませんでした。",
                ephemeral=True
            )
            return

        if not bot_member.guild_permissions.manage_roles:
            await interaction.response.send_message(
                "Botにロール管理権限がありません。",
                ephemeral=True
            )
            return

        if role >= bot_member.top_role:
            await interaction.response.send_message(
                "Botのロールを認証済みロールより上にしてください。",
                ephemeral=True
            )
            return

        # 二重認証防止
        if role in member.roles:
            await interaction.response.send_message(
                "✅ あなたは既に認証済みです！",
                ephemeral=True
            )
            return

        # 認証ロール付与
        try:
            await member.add_roles(
                role,
                reason="ObungBot Verification"
            )

            await interaction.response.send_message(
                "🎉 認証に成功しました！\n"
                "サーバーをお楽しみください！",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "ロールを付与できませんでした。Botの権限を確認してください。",
                ephemeral=True
            )

        except discord.HTTPException:
            await interaction.response.send_message(
                "認証中にエラーが発生しました。",
                ephemeral=True
            )


class Verification(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        # 再起動後もボタンを有効化
        self.bot.add_view(VerificationView())

    @app_commands.command(
        name="verify-panel",
        description="認証パネルを設置します"
    )
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.checks.has_permissions(manage_guild=True)
    async def verify_panel(
        self,
        interaction: discord.Interaction
    ):

        if interaction.guild is None:
            await interaction.response.send_message(
                "サーバー内で実行してください。",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title=config.VERIFICATION_PANEL_TITLE,
            description=(
                "ObungBotの認証システムへようこそ！\n\n"
                "サーバーを利用するには認証が必要です。\n\n"
                "下のボタンを押して認証してください。\n\n"
                "✅ 認証すると認証済みロールが付与されます。"
            ),
            color=config.VERIFICATION_PANEL_COLOR
        )

        embed.set_footer(
            text="ObungBot Verification System"
        )

        await interaction.response.send_message(
            "✅ 認証パネルを設置しました！",
            ephemeral=True
        )

        if interaction.channel is not None:
            await interaction.channel.send(
                embed=embed,
                view=VerificationView()
            )


async def setup(bot):
    await bot.add_cog(Verification(bot))
