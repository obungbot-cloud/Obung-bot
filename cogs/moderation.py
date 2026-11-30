
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands


def hierarchy_error(interaction, target):
    guild = interaction.guild
    actor = interaction.user
    bot_member = guild.me

    if target.id == guild.owner_id:
        return "サーバー所有者は操作できません。"

    if actor.id != guild.owner_id and target.top_role >= actor.top_role:
        return "自分と同じか上位のロールを持つメンバーは操作できません。"

    if bot_member is None or target.top_role >= bot_member.top_role:
        return "Botより上位のロールを持つメンバーは操作できません。"

    return None


class Moderation(commands.Cog):

    role = app_commands.Group(
        name="role",
        description="ロール管理"
    )

    def __init__(self, bot):
        self.bot = bot

    # BAN
    @app_commands.command(name="ban", description="メンバーをBANします")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str = "理由なし"
    ):
        if user.id == interaction.user.id or user.id == self.bot.user.id:
            return await interaction.response.send_message(
                "自分自身やBotはBANできません。",
                ephemeral=True
            )

        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        try:
            await user.ban(reason=reason)
            await interaction.response.send_message(
                f"🔨 **BANしました**\n"
                f"対象：{user.mention}\n理由：{reason}"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "BotにBAN権限がありません。",
                ephemeral=True
            )

    # UNBAN
    @app_commands.command(name="unban", description="BANを解除します")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(
        self,
        interaction: discord.Interaction,
        user_id: str
    ):
        try:
            uid = int(user_id)
            if uid <= 0:
                raise ValueError

            user = await self.bot.fetch_user(uid)
            await interaction.guild.unban(user)

            await interaction.response.send_message(
                f"✅ **BAN解除しました**\n対象：{user}"
            )

        except ValueError:
            await interaction.response.send_message(
                "正しいユーザーIDを入力してください。",
                ephemeral=True
            )
        except discord.NotFound:
            await interaction.response.send_message(
                "対象ユーザーはBANされていません。",
                ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "BotにBAN解除権限がありません。",
                ephemeral=True
            )

    # KICK
    @app_commands.command(name="kick", description="メンバーをキックします")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        if user.id == interaction.user.id or user.id == self.bot.user.id:
            return await interaction.response.send_message(
                "自分自身やBotはキックできません。",
                ephemeral=True
            )

        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        try:
            await user.kick(reason=f"実行者: {interaction.user}")
            await interaction.response.send_message(
                f"👢 **キックしました**\n対象：{user.mention}"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botにキック権限がありません。",
                ephemeral=True
            )

    # TIMEOUT
    @app_commands.command(name="timeout", description="発言を制限します")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    @app_commands.choices(unit=[
        app_commands.Choice(name="分", value="minutes"),
        app_commands.Choice(name="時間", value="hours"),
        app_commands.Choice(name="日", value="days")
    ])
    async def timeout(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        number: app_commands.Range[int, 1, 40320],
        unit: app_commands.Choice[str]
    ):
        if user.id == interaction.user.id or user.id == self.bot.user.id:
            return await interaction.response.send_message(
                "自分自身やBotには設定できません。",
                ephemeral=True
            )

        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        duration = {
            "minutes": timedelta(minutes=number),
            "hours": timedelta(hours=number),
            "days": timedelta(days=number)
        }[unit.value]

        if duration > timedelta(days=28):
            return await interaction.response.send_message(
                "タイムアウトは最大28日です。",
                ephemeral=True
            )

        try:
            await user.timeout(
                duration,
                reason=f"実行者: {interaction.user}"
            )
            await interaction.response.send_message(
                f"🔇 **タイムアウトしました**\n"
                f"対象：{user.mention}\n"
                f"期間：{number}{unit.name}"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botにタイムアウト権限がありません。",
                ephemeral=True
            )

    # UNTIMEOUT
    @app_commands.command(
        name="untimeout",
        description="発言制限を解除します"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    async def untimeout(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        try:
            await user.timeout(None)
            await interaction.response.send_message(
                f"🔊 **タイムアウト解除しました**\n"
                f"対象：{user.mention}"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botにタイムアウト解除権限がありません。",
                ephemeral=True
            )

    # CLEAR
    @app_commands.command(
        name="clear",
        description="指定ユーザーのメッセージを削除します"
    )
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_messages=True)
    async def clear(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        amount: app_commands.Range[int, 1, 100]
    ):
        channel = interaction.channel

        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            return await interaction.response.send_message(
                "このチャンネルでは使用できません。",
                ephemeral=True
            )

        await interaction.response.defer(ephemeral=True)

        try:
            targets = []

            async for message in channel.history(limit=5000):
                if message.author.id == user.id:
                    targets.append(message)

                if len(targets) >= amount:
                    break

            deleted_count = 0

            for message in targets:
                try:
                    await message.delete()
                    deleted_count += 1
                except discord.NotFound:
                    pass

            await interaction.followup.send(
                f"🧹 **削除完了**\n"
                f"対象：{user.mention}\n"
                f"削除数：{deleted_count}件",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.followup.send(
                "Botにメッセージ管理権限がありません。",
                ephemeral=True
            )

    # ROLE ADD
    @role.command(name="add", description="ロールを付与します")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def role_add(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        role: discord.Role
    ):
        guild = interaction.guild

        if role.is_default() or role.managed:
            return await interaction.response.send_message(
                "このロールは操作できません。",
                ephemeral=True
            )

        if role >= guild.me.top_role:
            return await interaction.response.send_message(
                "Botより上位のロールは付与できません。",
                ephemeral=True
            )

        if interaction.user.id != guild.owner_id:
            if role >= interaction.user.top_role:
                return await interaction.response.send_message(
                    "自分と同じか上位のロールは操作できません。",
                    ephemeral=True
                )

        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        try:
            await user.add_roles(role)
            await interaction.response.send_message(
                f"✅ {user.mention} に {role.mention} を付与しました。"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botにロール管理権限がありません。",
                ephemeral=True
            )

    # ROLE REMOVE
    @role.command(name="remove", description="ロールを削除します")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def role_remove(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        role: discord.Role
    ):
        guild = interaction.guild

        if role.is_default() or role.managed:
            return await interaction.response.send_message(
                "このロールは操作できません。",
                ephemeral=True
            )

        if role >= guild.me.top_role:
            return await interaction.response.send_message(
                "Botより上位のロールは操作できません。",
                ephemeral=True
            )

        if interaction.user.id != guild.owner_id:
            if role >= interaction.user.top_role:
                return await interaction.response.send_message(
                    "自分と同じか上位のロールは操作できません。",
                    ephemeral=True
                )

        error = hierarchy_error(interaction, user)
        if error:
            return await interaction.response.send_message(
                error, ephemeral=True
            )

        try:
            await user.remove_roles(role)
            await interaction.response.send_message(
                f"✅ {user.mention} から {role.mention} を削除しました。"
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "Botにロール管理権限がありません。",
                ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(Moderation(bot))
