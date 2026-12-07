import discord
from discord import app_commands
from discord.ext import commands
import aiosqlite, config
from utils.permissions import is_admin
class CustomCommands(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="custom_add",description="カスタムコマンドを登録します")
    async def custom_add(self,interaction:discord.Interaction,name:str,response:str):
        if not is_admin(interaction.user):
            return await interaction.response.send_message("管理者のみ使用できます。",ephemeral=True)
        name=name.lower().strip()
        if not name.isalnum() or len(name)>32:
            return await interaction.response.send_message("名前は英数字32文字以内にしてください。",ephemeral=True)
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            await db.execute("INSERT OR REPLACE INTO custom_commands(guild_id,name,response) VALUES(?,?,?)",(interaction.guild_id,name,response[:1800]))
            await db.commit()
        await interaction.response.send_message(f"!{name} を登録しました。")
    @commands.Cog.listener()
    async def on_message(self,message):
        if message.author.bot or not message.guild or not message.content.startswith("!"): return
        name=message.content[1:].split()[0].lower()
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur=await db.execute("SELECT response FROM custom_commands WHERE guild_id=? AND name=?",(message.guild.id,name))
            row=await cur.fetchone()
        if row: await message.channel.send(row[0])
async def setup(bot): await bot.add_cog(CustomCommands(bot))
