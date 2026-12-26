
import discord
from discord.ext import commands

import database


class RoleLogs(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    async def send_role_log(self, member, title, description, color):

        guild = member.guild

        try:
            channel_id = await database.get_log_channel(
                guild.id,
                "role"
            )

            if not channel_id:
                return

            channel = guild.get_channel(int(channel_id))

            if channel is None:
                channel = await guild.fetch_channel(int(channel_id))

            if not isinstance(channel, discord.TextChannel):
                return

            embed = discord.Embed(
                title=title,
                description=description,
                color=color,
                timestamp=discord.utils.utcnow()
            )

            embed.add_field(
                name="メンバー",
                value=member.mention,
                inline=False
            )

            embed.add_field(
                name="ユーザーID",
                value=f"`{member.id}`",
                inline=False
            )

            embed.set_footer(
                text="ObungBot ・ ROLE LOG"
            )

            await channel.send(embed=embed)

        except (discord.NotFound, discord.Forbidden):
            print("ObungBot: ロールログチャンネルにアクセスできません。")

        except discord.HTTPException:
            print("ObungBot: ロールログの送信に失敗しました。")

    @commands.Cog.listener()
    async def on_member_update(self, before, after):

        if before.guild.id != after.guild.id:
            return

        before_roles = set(before.roles)
        after_roles = set(after.roles)

        added_roles = after_roles - before_roles
        removed_roles = before_roles - after_roles

        for role in added_roles:
            await self.send_role_log(
                after,
                "ロール追加",
                f"{after.mention} にロールが追加されました。\n\n"
                f"**追加されたロール**\n{role.mention}\n"
                f"**ロールID**\n`{role.id}`",
                discord.Color.green()
            )

        for role in removed_roles:
            await self.send_role_log(
                after,
                "ロール削除",
                f"{after.mention} からロールが削除されました。\n\n"
                f"**削除されたロール**\n{role.name}\n"
                f"**ロールID**\n`{role.id}`",
                discord.Color.red()
            )


async def setup(bot):
    await bot.add_cog(RoleLogs(bot))
