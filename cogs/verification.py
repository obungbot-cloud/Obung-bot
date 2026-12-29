
import re
import logging

import discord
from discord import app_commands
from discord.ext import commands


logger = logging.getLogger(__name__)

VERIFY_EMOJI = discord.PartialEmoji(
    name="Verify",
    id=1577327321604694046
)


# =====================================
# Verification Button
# =====================================

class VerifyButton(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r"obungbot:verify:(?P<role_id>[0-9]{15,20})"
):

    def __init__(self, role_id: int):
        self.role_id = role_id

        super().__init__(
            discord.ui.Button(
                label="認証する",
                style=discord.ButtonStyle.success,
                custom_id=f"obungbot:verify:{role_id}",
                emoji=VERIFY_EMOJI
            )
        )

    @classmethod
    async def from_custom_id(
        cls,
        interaction: discord.Interaction,
        item: discord.ui.Button,
        match: re.Match
    ):
        return cls(int(match["role_id"]))

    async def callback(
        self,
        interaction: discord.Interaction
    ):

        guild = interaction.guild

        if guild is None:
            return await interaction.response.send_message(
                "サーバー内で使用してください。",
                ephemeral=True
            )

        if not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message(
                "メンバー情報を取得できませんでした。",
                ephemeral=True
            )

        member = interaction.user

        role = guild.get_role(self.role_id)

        if role is None:
            return await interaction.response.send_message(
                "認証ロールが見つかりません。管理者に確認してください。",
                ephemeral=True
            )

        if role in member.roles:
            return await interaction.response.send_message(
                "既に認証されています！",
                ephemeral=True
            )

        bot_member = guild.me

        if bot_member is None:
            return await interaction.response.send_message(
                "Bot情報を取得できませんでした。",
                ephemeral=True
            )

        if not bot_member.guild_permissions.manage_roles:
            return await interaction.response.send_message(
                "Botにロール管理権限がありません。",
                ephemeral=True
            )

        if role >= bot_member.top_role:
            return await interaction.response.send_message(
                "認証ロールよりBotのロールを上に配置してください。",
                ephemeral=True
            )

        if role.is_default() or role.managed:
            return await interaction.response.send_message(
                "このロールは認証ロールに設定できません。",
                ephemeral=True
            )

        try:
            await member.add_roles(
                role,
                reason="ObungBot Verification"
            )

        except discord.Forbidden:
            return await interaction.response.send_message(
                "ロールを付与できませんでした。Botの権限とロール位置を確認してください。",
                ephemeral=True
            )

        except discord.HTTPException:
            return await interaction.response.send_message(
                "認証処理に失敗しました。もう一度お試しください。",
                ephemeral=True
            )

        await interaction.response.send_message(
            f"{VERIFY_EMOJI} 認証が完了しました！",
            ephemeral=True
        )

        logger.info(
            "Verification completed: %s (%s) / Guild: %s / Role: %s",
            member,
            member.id,
            guild.id,
            role.id
        )


# =====================================
# Verification Cog
# =====================================

class Verification(commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        self.bot.add_dynamic_items(VerifyButton)

    async def cog_unload(self):
        self.bot.remove_dynamic_items(VerifyButton)

    # =====================================
    # Verification Panel Command
    # =====================================

    @app_commands.command(
        name="verify_panel",
        description="認証パネルを設置します"
    )
    @app_commands.describe(
        role_id="認証時に付与するロール"
    )
    @app_commands.checks.has_permissions(
        administrator=True
    )
    async def verify_panel(
        self,
        interaction: discord.Interaction,
        role_id: discord.Role
    ):

        guild = interaction.guild

        if guild is None:
            return await interaction.response.send_message(
                "サーバー内で実行してください。",
                ephemeral=True
            )

        bot_member = guild.me

        if bot_member is None:
            return await interaction.response.send_message(
                "Bot情報を取得できませんでした。",
                ephemeral=True
            )

        if role_id.is_default() or role_id.managed:
            return await interaction.response.send_message(
                "このロールは認証ロールに設定できません。",
                ephemeral=True
            )

        if role_id >= bot_member.top_role:
            return await interaction.response.send_message(
                "認証ロールよりBotのロールを上に配置してください。",
                ephemeral=True
            )

        if not bot_member.guild_permissions.manage_roles:
            return await interaction.response.send_message(
                "Botにロール管理権限がありません。",
                ephemeral=True
            )

        channel = interaction.channel

        if channel is None or not hasattr(channel, "send"):
            return await interaction.response.send_message(
                "このチャンネルには設置できません。",
                ephemeral=True
            )

        permissions = channel.permissions_for(bot_member)

        if not permissions.send_messages:
            return await interaction.response.send_message(
                "このチャンネルでメッセージを送信できません。",
                ephemeral=True
            )

        if not permissions.embed_links:
            return await interaction.response.send_message(
                "BotにEmbed Links権限がありません。",
                ephemeral=True
            )

        embed = discord.Embed(
            title="お文具Bot｜メンバー認証",
            description=(
                "サーバーに参加していただきありがとうございます！\n\n"
                "下のボタンを押して認証を完了してください。\n\n"
                "認証が完了すると、サーバーのチャンネルを閲覧できるようになります。"
            ),
            color=0x35C98A
        )

        embed.set_footer(
            text="ObungBot Verification System"
        )

        view = discord.ui.View(timeout=None)

        view.add_item(
            VerifyButton(role_id.id)
        )

        try:
            await channel.send(
                embed=embed,
                view=view
            )

        except discord.HTTPException:
            return await interaction.response.send_message(
                "認証パネルの設置に失敗しました。",
                ephemeral=True
            )

        await interaction.response.send_message(
            f"{VERIFY_EMOJI} 認証パネルを設置しました！\n"
            f"付与ロール：{role_id.mention}",
            ephemeral=True
        )


# =====================================
# Setup
# =====================================

async def setup(bot: commands.Bot):
    await bot.add_cog(Verification(bot))
