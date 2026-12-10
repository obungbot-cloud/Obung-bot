import json
import discord
from discord import app_commands
from discord.ext import commands
import aiosqlite
import config
import database


MISSION_MESSAGE_GOAL = 50
MISSION_MESSAGE_REWARD = 100
MISSION_VOICE_GOAL = 5
MISSION_VOICE_REWARD = 150
CLAIMED_KEY = "claimed_missions"


class Missions(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _get_claimed_set(self, guild_id: int, user_id: int) -> set[str]:
        key = f"{CLAIMED_KEY}:{user_id}"
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur = await db.execute(
                "SELECT value FROM settings WHERE guild_id = ? AND key = ?",
                (guild_id, key),
            )
            row = await cur.fetchone()
        if not row:
            return set()
        try:
            items = json.loads(row[0])
            return set(items) if isinstance(items, list) else set()
        except json.JSONDecodeError:
            return set()

    async def _save_claimed_set(self, guild_id: int, user_id: int, claimed: set[str]):
        key = f"{CLAIMED_KEY}:{user_id}"
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            await db.execute(
                "INSERT INTO settings(guild_id, key, value) VALUES(?, ?, ?) "
                "ON CONFLICT(guild_id, key) DO UPDATE SET value = excluded.value",
                (guild_id, key, json.dumps(sorted(claimed), ensure_ascii=False)),
            )
            await db.commit()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or message.author.bot:
            return
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            await db.execute(
                "INSERT OR IGNORE INTO members(guild_id, user_id) VALUES(?, ?)",
                (message.guild.id, message.author.id),
            )
            await db.execute(
                "UPDATE members SET messages = messages + 1 WHERE guild_id = ? AND user_id = ?",
                (message.guild.id, message.author.id),
            )
            await db.commit()

    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ):
        if member.bot or not member.guild:
            return
        if before.channel is None and after.channel is not None:
            async with aiosqlite.connect(config.DATABASE_PATH) as db:
                await db.execute(
                    "INSERT OR IGNORE INTO members(guild_id, user_id) VALUES(?, ?)",
                    (member.guild.id, member.id),
                )
                await db.execute(
                    "UPDATE members SET voice_joins = voice_joins + 1 WHERE guild_id = ? AND user_id = ?",
                    (member.guild.id, member.id),
                )
                await db.commit()

    @app_commands.command(name="missions", description="現在のミッション進捗を確認します")
    async def missions(self, interaction: discord.Interaction):
        if not interaction.guild:
            return
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur = await db.execute(
                "SELECT messages, voice_joins, points FROM members WHERE guild_id = ? AND user_id = ?",
                (interaction.guild.id, interaction.user.id),
            )
            row = await cur.fetchone()
        messages = row[0] if row else 0
        voice_joins = row[1] if row else 0
        points = row[2] if row else 0
        claimed = await self._get_claimed_set(interaction.guild.id, interaction.user.id)

        if "msg_50" in claimed:
            msg_status = "🎁 受取済み"
        elif messages >= MISSION_MESSAGE_GOAL:
            msg_status = "✅ 達成可能"
        else:
            msg_status = "⏳ 進行中"

        if "vc_5" in claimed:
            vc_status = "🎁 受取済み"
        elif voice_joins >= MISSION_VOICE_GOAL:
            vc_status = "✅ 達成可能"
        else:
            vc_status = "⏳ 進行中"

        msg_display = min(messages, MISSION_MESSAGE_GOAL)
        vc_display = min(voice_joins, MISSION_VOICE_GOAL)

        embed = discord.Embed(title="🎯 ミッション進捗", color=discord.Color.blurple())
        embed.add_field(
            name=f"チャット投稿（{msg_status}）",
            value=f"`{msg_display} / {MISSION_MESSAGE_GOAL}` メッセージ（累計: {messages} / 報酬: **+{MISSION_MESSAGE_REWARD} pt**）",
            inline=False,
        )
        embed.add_field(
            name=f"VC参加（{vc_status}）",
            value=f"`{vc_display} / {MISSION_VOICE_GOAL}` 回（累計: {voice_joins} / 報酬: **+{MISSION_VOICE_REWARD} pt**）",
            inline=False,
        )
        embed.set_footer(text=f"現在の所持ポイント: {points} pt")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="mission_claim", description="達成したミッションの報酬を受け取ります")
    async def mission_claim(self, interaction: discord.Interaction):
        if not interaction.guild:
            return
        async with aiosqlite.connect(config.DATABASE_PATH) as db:
            cur = await db.execute(
                "SELECT messages, voice_joins FROM members WHERE guild_id = ? AND user_id = ?",
                (interaction.guild.id, interaction.user.id),
            )
            row = await cur.fetchone()
        messages = row[0] if row else 0
        voice_joins = row[1] if row else 0

        claimed = await self._get_claimed_set(interaction.guild.id, interaction.user.id)
        total_reward = 0
        newly_claimed: list[str] = []

        if "msg_50" not in claimed and messages >= MISSION_MESSAGE_GOAL:
            claimed.add("msg_50")
            newly_claimed.append("msg_50")
            total_reward += MISSION_MESSAGE_REWARD

        if "vc_5" not in claimed and voice_joins >= MISSION_VOICE_GOAL:
            claimed.add("vc_5")
            newly_claimed.append("vc_5")
            total_reward += MISSION_VOICE_REWARD

        if total_reward <= 0:
            return await interaction.response.send_message(
                "まだ受け取れるミッション報酬はありません。", ephemeral=True
            )

        await self._save_claimed_set(interaction.guild.id, interaction.user.id, claimed)
        new_balance = await database.add_points(interaction.guild.id, interaction.user.id, total_reward)
        await database.log_event(
            interaction.guild.id,
            "MISSION_CLAIM",
            f"{interaction.user} ({interaction.user.id}) claimed +{total_reward}pt ({', '.join(newly_claimed)})",
        )
        await interaction.response.send_message(
            f"🎉 ミッション報酬として **+{total_reward} pt** を獲得しました！（現在: **{new_balance} pt**）",
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(Missions(bot))
