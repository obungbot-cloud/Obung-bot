import json
import discord
from discord import app_commands
from discord.ext import commands
import aiosqlite
import config
import database


SETTINGS_KEY = "reaction_role_buttons"


class RoleButtonView(discord.ui.View):
    def __init__(self, role_id: int, label: str):
        super().__init__(timeout=None)
        self.role_id = role_id
        button = discord.ui.Button(
            label=label[:80],
            style=discord.ButtonStyle.primary,
            custom_id=f"obungbot:role:{role_id}",
        )
        button.callback = self._toggle_role
        self.add_item(button)

    async def _toggle_role(self, interaction: discord.Interaction):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message(
                "サーバー内でのみ使用できます。", ephemeral=True
            )

        role = interaction.guild.get_role(self.role_id)
        if role is None:
            return await interaction.response.send_message(
                "対象のロールが見つかりません。", ephemeral=True
            )

        try:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role, reason="ObungBot role button toggle")
                await database.log_event(
                    interaction.guild.id,
                    "ROLE_REMOVE",
                    f"{interaction.user} ({interaction.user.id}) removed {role.name} ({role.id})",
                )
                await interaction.response.send_message(
                    f"ロール **{role.name}** を解除しました。", ephemeral=True
                )
            else:
                await interaction.user.add_roles(role, reason="ObungBot role button toggle")
                await database.log_event(
                    interaction.guild.id,
                    "ROLE_ADD",
                    f"{interaction.user} ({interaction.user.id}) added {role.name} ({role.id})",
                )
                await interaction.response.send_message(
                    f"ロール **{role.name}** を付与しました！", ephemeral=True
                )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botの権限（Manage Roles）が不足しているか、ロールの順番がBotより上にあるため変更できません。",
                ephemeral=True,
            )


class ReactionRoles(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _load_saved_buttons(self) -> list[dict]:
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur = await db.execute(
                "SELECT value FROM settings WHERE guild_id = ? AND key = ?",
                (0, SETTINGS_KEY),
            )
            row = await cur.fetchone()
        if not row:
            return []
        try:
            data = json.loads(row[0])
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return []

    async def _save_button(self, guild_id: int, message_id: int, role_id: int, label: str):
        buttons = await self._load_saved_buttons()
        buttons.append(
            {
                "guild_id": guild_id,
                "message_id": message_id,
                "role_id": role_id,
                "label": label[:80],
            }
        )
        # 最新200件まで保持
        buttons = buttons[-200:]
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            await db.execute(
                "INSERT INTO settings(guild_id, key, value) VALUES(?, ?, ?) "
                "ON CONFLICT(guild_id, key) DO UPDATE SET value = excluded.value",
                (0, SETTINGS_KEY, json.dumps(buttons, ensure_ascii=False)),
            )
            await db.commit()

    async def cog_load(self):
        saved_buttons = await self._load_saved_buttons()
        registered_role_ids: set[int] = set()
        for item in saved_buttons:
            role_id = item.get("role_id")
            label = item.get("label") or "ロール切替"
            if isinstance(role_id, int) and role_id not in registered_role_ids:
                self.bot.add_view(RoleButtonView(role_id=role_id, label=label))
                registered_role_ids.add(role_id)

    @app_commands.command(name="role_button", description="クリックでロールを付け外しできるボタンを設置します")
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        role="付与・解除するロール",
        label="ボタンのテキスト（省略時はロール名）",
        description="パネルの説明文（省略時は自動生成）",
    )
    async def role_button(
        self,
        interaction: discord.Interaction,
        role: discord.Role,
        label: str | None = None,
        description: str | None = None,
    ):
        if not interaction.guild:
            return
        button_label = (label or role.name)[:80]
        content = description or f"下のボタンを押して **{role.name}** ロールを付与・解除できます。"
        view = RoleButtonView(role_id=role.id, label=button_label)
        await interaction.response.send_message(content, view=view)
        sent = await interaction.original_response()
        await self._save_button(interaction.guild.id, sent.id, role.id, button_label)


async def setup(bot: commands.Bot):
    await bot.add_cog(ReactionRoles(bot))
