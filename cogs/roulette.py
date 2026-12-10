import random
import discord
from discord import app_commands
from discord.ext import commands
import database
from utils.permissions import is_admin

COST=500
PRIZES=[("レジェンドキーバンドル",1.0),("ウルトラキーバンドル",5.0),("バンドル類どれか1つ",10.0),("スキンケース3つ",20.5),("スキンケース1つ",62.5),("はずれ",1.0)]

class Roulette(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="roulette",description="500ptでルーレットを回します")
    async def roulette(self,interaction:discord.Interaction):
        balance=await database.get_points(interaction.guild_id,interaction.user.id)
        if balance<COST:
            return await interaction.response.send_message(f"500pt必要です。現在：{balance}pt",ephemeral=True)
        await database.add_points(interaction.guild_id,interaction.user.id,-COST)
        prize=random.choices([p[0] for p in PRIZES],weights=[p[1] for p in PRIZES],k=1)[0]
        await database.log_event(interaction.guild_id,"ROULETTE",f"{interaction.user} won {prize}")
        await interaction.response.send_message(f"🎰 結果：**{prize}**\n500ptを消費しました。景品の受け取りは管理者に連絡してください。")
async def setup(bot): await bot.add_cog(Roulette(bot))
