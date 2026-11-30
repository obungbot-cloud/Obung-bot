
import discord
from discord import app_commands
from discord.ext import commands


class AdminPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="基本設定",
        style=discord.ButtonStyle.primary,
        emoji="⚙️",
        custom_id="admin:settings"
    )
    async def settings_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "基本設定パネルは準備中です。",
            ephemeral=True
        )

    @discord.ui.button(
        label="管理機能",
        style=discord.ButtonStyle.danger,
        emoji="🛡️",
        custom_id="admin:moderation"
    )
    async def moderation_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "管理機能パネルは準備中です。",
            ephemeral=True
        )

    @discord.ui.button(
        label="メンバー管理",
        style=discord.ButtonStyle.secondary,
        emoji="👥",
        custom_id="admin:members"
    )
    async def members_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "メンバー管理パネルは準備中です。",
            ephemeral=True
        )


class AdminPanel(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(AdminPanelView())

    @app_commands.command(
        name="admin-panel",
        description="管理者専用パネルを投稿します"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_panel(self, interaction: discord.Interaction):
        if not interaction.channel:
            return await interaction.response.send_message(
                "チャンネルを確認できません。",
                ephemeral=True
            )

        embed = discord.Embed(
            title="ObungBot｜管理者コントロールパネル",
            description=(
                "下のボタンからサーバーの管理機能を選択してください。"
            ),
            color=discord.Color.blue()
        )

        await interaction.response.send_message(
            embed=embed,
            view=AdminPanelView()
        )


async def setup(bot):
    await bot.add_cog(AdminPanel(bot))
