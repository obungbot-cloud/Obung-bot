import discord
from discord import app_commands
from discord.ext import commands
import aiosqlite, config, database
from utils.permissions import is_admin

class Missions(commands.Cog):
    def __init__(self, bot): self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild: return
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            await db.execute("INSERT OR IGNORE INTO members(guild_id,user_id) VALUES(?,?)",(message.guild.id,message.author.id))
            await db.execute("UPDATE members SET messages=messages+1 WHERE guild_id=? AND user_id=?",(message.guild.id,message.author.id))
            cur=await db.execute("SELECT messages FROM members WHERE guild_id=? AND user_id=?",(message.guild.id,message.author.id))
            count=(await cur.fetchone())[0]
            await db.commit()
        if count and count % 10 == 0:
            await database.add_points(message.guild.id,message.author.id,5)
            await database.log_event(message.guild.id,"MISSION",f"{message.author} completed 10-message milestone")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot or not member.guild or before.channel == after.channel: return
        if after.channel is not None:
            async with aiosqlite.connect(config.DATABASE_PATH) as db:
                await db.execute("INSERT OR IGNORE INTO members(guild_id,user_id) VALUES(?,?)",(member.guild.id,member.id))
                await db.execute("UPDATE members SET voice_joins=voice_joins+1 WHERE guild_id=? AND user_id=?",(member.guild.id,member.id))
                cur=await db.execute("SELECT voice_joins FROM members WHERE guild_id=? AND user_id=?",(member.guild.id,member.id))
                count=(await cur.fetchone())[0]
                await db.commit()
            if count and count % 10 == 0:
                await database.add_points(member.guild.id,member.id,5)
                await database.log_event(member.guild.id,"MISSION",f"{member} completed 10 voice joins")

    @app_commands.command(name="missions", description="ミッション進捗を確認します")
    async def missions(self, interaction: discord.Interaction):
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur=await db.execute("SELECT messages,voice_joins FROM members WHERE guild_id=? AND user_id=?",(interaction.guild_id,interaction.user.id))
            row=await cur.fetchone()
        messages,voice=row or (0,0)
        await interaction.response.send_message(f"**ミッション進捗**\nメッセージ：{messages % 10}/10（10回ごとに5pt）\nVC参加：{voice % 10}/10（10回ごとに5pt）",ephemeral=True)
async def setup(bot): await bot.add_cog(Missions(bot))
