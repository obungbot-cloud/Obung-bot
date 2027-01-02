import logging
import time

import discord
from discord import app_commands
from discord.ext import commands
from openai import AsyncOpenAI

import config

log = logging.getLogger(__name__)


class AIAssistant(commands.Cog):
    """OpenAI-powered chat commands for ObungBot."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = (
            AsyncOpenAI(api_key=config.OPENAI_API_KEY, timeout=45.0, max_retries=1)
            if config.OPENAI_API_KEY
            else None
        )
        # Conversation history is kept in memory and resets when the bot restarts.
        self.histories: dict[tuple[int, int], list[dict[str, str]]] = {}
        self.last_used: dict[tuple[int, int], float] = {}

    @app_commands.command(name="ai", description="お文具BotのAIに質問する")
    @app_commands.describe(question="AIに聞きたいこと")
    async def ai(self, interaction: discord.Interaction, question: str):
        if not config.OPENAI_API_KEY or self.client is None:
            await interaction.response.send_message(
                "AIの設定がまだ完了していません。管理者にOPENAI_API_KEYの設定を確認してもらってください。",
                ephemeral=True,
            )
            return

        key = (interaction.guild_id or 0, interaction.user.id)
        now = time.monotonic()
        previous = self.last_used.get(key, 0.0)
        if now - previous < 5:
            await interaction.response.send_message(
                "少し待ってからもう一度質問してください。",
                ephemeral=True,
            )
            return
        self.last_used[key] = now

        await interaction.response.defer(thinking=True)

        history = self.histories.get(key, [])
        instructions = (
            "あなたはDiscord Bot「お文具Bot」に搭載された日本語AIアシスタントです。"
            "親切で落ち着いた自然な日本語で、質問にわかりやすく答えてください。"
            "必要に応じて箇条書きを使い、知らないことは推測で断定しないでください。"
            "危険な行為や違法行為を助ける具体的な手順は案内せず、安全な代替案を示してください。"
        )

        try:
            response = await self.client.responses.create(
                model=config.OPENAI_MODEL or "gpt-6.2-sol",
                instructions=instructions,
                input=history + [{"role": "user", "content": question}],
                max_output_tokens=500,
                store=False,
            )
            answer = (response.output_text or "").strip()
            if not answer:
                answer = "うまく回答を作れませんでした。別の聞き方でもう一度試してください。"

            updated_history = history + [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ]
            # Keep only the latest six exchanges to limit request size.
            self.histories[key] = updated_history[-12:]

            if len(answer) > 1900:
                answer = answer[:1890] + "…（長文のため一部省略）"
            await interaction.followup.send(answer)

        except Exception:
            log.exception("OpenAI request failed")
            await interaction.followup.send(
                "AIとの通信中にエラーが発生しました。時間をおいてもう一度試してください。",
                ephemeral=True,
            )

    @app_commands.command(name="ai_reset", description="自分のAI会話履歴をリセットする")
    async def ai_reset(self, interaction: discord.Interaction):
        key = (interaction.guild_id or 0, interaction.user.id)
        self.histories.pop(key, None)
        self.last_used.pop(key, None)
        await interaction.response.send_message(
            "あなたのAI会話履歴をリセットしました。",
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AIAssistant(bot))
