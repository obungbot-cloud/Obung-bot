import discord
from discord.ext import commands
import config

CATEGORY_NAME="個人ポイント"
PRIVATE_TOPIC_PREFIX="obungbot-private:"
ADMIN_TOPIC_PREFIX="obungbot-admin:"

class PrivateChannels(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @commands.Cog.listener()
    async def on_member_join(self,member):
        guild=member.guild
        category=discord.utils.get(guild.categories,name=CATEGORY_NAME)
        if category is None:
            category=await guild.create_category(CATEGORY_NAME)
        overwrites={guild.default_role:discord.PermissionOverwrite(view_channel=False),
                    member:discord.PermissionOverwrite(view_channel=True,read_message_history=True,send_messages=False)}
        admin_role=guild.get_role(config.ADMIN_ROLE_ID) if config.ADMIN_ROLE_ID else None
        if admin_role: overwrites[admin_role]=discord.PermissionOverwrite(view_channel=True,read_message_history=True,send_messages=True)
        channel=discord.utils.get(guild.text_channels,topic=f"{PRIVATE_TOPIC_PREFIX}{member.id}")
        if channel is None:
            channel=await guild.create_text_channel(f"{member.name}-private",category=category,overwrites=overwrites,topic=f"{PRIVATE_TOPIC_PREFIX}{member.id}")
        await channel.send(f"**お文具Bot｜個人ポイント情報**\n{member.mention} さんのポイント・ミッション情報をここに表示します。")
async def setup(bot): await bot.add_cog(PrivateChannels(bot))
