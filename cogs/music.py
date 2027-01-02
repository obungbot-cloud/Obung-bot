import asyncio
import re
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import commands
import httpx

ARCHIVE_SEARCH_URL = "https://archive.org/advancedsearch.php"
SPOTIFY_OEMBED_URL = "https://open.spotify.com/oembed"
YOUTUBE_OEMBED_URL = "https://www.youtube.com/oembed"


class Music(commands.Cog):
    """Play audio that is public-domain or otherwise authorized for use."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.queues: dict[int, list[dict[str, str]]] = {}
        self.now_playing: dict[int, dict[str, str]] = {}

    async def _search_archive(self, query: str) -> list[dict[str, str]]:
        params = {
            "q": f'({query}) AND mediatype:audio',
            "fl[]": ["identifier", "title", "creator"],
            "rows": "8",
            "page": "1",
            "output": "json",
        }
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(ARCHIVE_SEARCH_URL, params=params)
            response.raise_for_status()
            docs = response.json().get("response", {}).get("docs", [])

        results = []
        async with httpx.AsyncClient(timeout=15) as client:
            for doc in docs:
                identifier = doc.get("identifier")
                if not identifier:
                    continue
                try:
                    meta_response = await client.get(
                        f"https://archive.org/metadata/{identifier}"
                    )
                    meta_response.raise_for_status()
                    metadata = meta_response.json()
                except httpx.HTTPError:
                    continue

                files = metadata.get("files", [])
                audio = next(
                    (
                        f for f in files
                        if f.get("name", "").lower().endswith(
                            (".mp3", ".ogg", ".wav", ".flac", ".m4a")
                        )
                        and f.get("private") != "true"
                    ),
                    None,
                )
                if not audio:
                    continue

                title = str(doc.get("title") or identifier)
                creator = str(doc.get("creator") or "Unknown creator")
                results.append({
                    "title": title[:180],
                    "creator": creator[:100],
                    "url": f"https://archive.org/download/{identifier}/{audio['name']}",
                    "page": f"https://archive.org/details/{identifier}",
                })
        return results

    async def _metadata_for_link(self, url: str) -> str | None:
        host = (urlparse(url).hostname or "").lower()
        endpoint = None
        if host in {"open.spotify.com", "www.spotify.com"}:
            endpoint = SPOTIFY_OEMBED_URL
        elif host in {"youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"}:
            endpoint = YOUTUBE_OEMBED_URL
        if not endpoint:
            return None

        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get(endpoint, params={"url": url, "format": "json"})
            response.raise_for_status()
            data = response.json()
        return f"**{data.get('title', 'リンク情報')}**\n{data.get('author_name', '')}".strip()

    async def _start_next(self, guild: discord.Guild):
        queue = self.queues.get(guild.id, [])
        voice = guild.voice_client
        if not queue or voice is None or voice.is_playing():
            return

        track = queue.pop(0)
        self.now_playing[guild.id] = track
        source = discord.FFmpegPCMAudio(
            track["url"],
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn",
        )

        def after_play(error):
            if error:
                print(f"Music playback error: {error}")
            coro = self._start_next(guild)
            asyncio.run_coroutine_threadsafe(coro, self.bot.loop)

        voice.play(source, after=after_play)

    @app_commands.command(name="play", description="曲名検索、または対応リンクの情報を表示します")
    @app_commands.describe(query="曲名・アーティスト名、またはYouTube / Spotifyリンク")
    async def play(self, interaction: discord.Interaction, query: str):
        await interaction.response.defer(thinking=True)

        if query.startswith(("https://", "http://")):
            try:
                info = await self._metadata_for_link(query)
            except (httpx.HTTPError, ValueError):
                info = None
            if info:
                await interaction.followup.send(
                    f"リンク情報を取得しました。\n{info}\n\n"
                    "YouTube / Spotifyのリンクから音源を直接取り出して再生する機能はありません。"
                )
                return
            await interaction.followup.send(
                "このURLは検索対象外です。曲名で検索するか、利用許可のある音声ファイルを使ってください。"
            )
            return

        try:
            results = await self._search_archive(query)
        except (httpx.HTTPError, ValueError):
            await interaction.followup.send("音源検索に失敗しました。少し時間をおいて再試行してください。")
            return

        if not results:
            await interaction.followup.send("利用可能な音源が見つかりませんでした。")
            return

        member = interaction.user
        if not isinstance(member, discord.Member) or not member.voice or not member.voice.channel:
            await interaction.followup.send("先にボイスチャンネルへ参加してください。")
            return

        voice = interaction.guild.voice_client if interaction.guild else None
        try:
            if voice and voice.channel != member.voice.channel:
                await voice.move_to(member.voice.channel)
            elif voice is None:
                voice = await member.voice.channel.connect()
        except discord.DiscordException:
            await interaction.followup.send("ボイスチャンネルに接続できませんでした。")
            return

        track = results[0]
        self.queues.setdefault(interaction.guild_id, []).append(track)
        if not voice.is_playing():
            await self._start_next(interaction.guild)

        await interaction.followup.send(
            f"再生キューに追加しました: **{track['title']}**\n"
            f"作者: {track['creator']}\n"
            f"出典: {track['page']}\n"
            "※ Internet Archive上の音源です。各音源の利用条件を確認してください。"
        )

    @app_commands.command(name="skip", description="再生中の曲をスキップします")
    async def skip(self, interaction: discord.Interaction):
        voice = interaction.guild.voice_client if interaction.guild else None
        if not voice or not voice.is_playing():
            await interaction.response.send_message("再生中の曲はありません。")
            return
        voice.stop()
        await interaction.response.send_message("スキップしました。")

    @app_commands.command(name="pause", description="再生を一時停止します")
    async def pause(self, interaction: discord.Interaction):
        voice = interaction.guild.voice_client if interaction.guild else None
        if not voice or not voice.is_playing():
            await interaction.response.send_message("再生中の曲はありません。")
            return
        voice.pause()
        await interaction.response.send_message("一時停止しました。")

    @app_commands.command(name="resume", description="再生を再開します")
    async def resume(self, interaction: discord.Interaction):
        voice = interaction.guild.voice_client if interaction.guild else None
        if not voice or not voice.is_paused():
            await interaction.response.send_message("一時停止中の曲はありません。")
            return
        voice.resume()
        await interaction.response.send_message("再生を再開しました。")

    @app_commands.command(name="stop", description="再生とキューを停止します")
    async def stop(self, interaction: discord.Interaction):
        voice = interaction.guild.voice_client if interaction.guild else None
        if interaction.guild_id:
            self.queues[interaction.guild_id] = []
            self.now_playing.pop(interaction.guild_id, None)
        if voice:
            voice.stop()
        await interaction.response.send_message("再生とキューを停止しました。")

    @app_commands.command(name="queue", description="再生中と待機中の曲を表示します")
    async def queue(self, interaction: discord.Interaction):
        if not interaction.guild_id:
            await interaction.response.send_message("サーバー内で使ってください。", ephemeral=True)
            return
        current = self.now_playing.get(interaction.guild_id)
        upcoming = self.queues.get(interaction.guild_id, [])
        lines = [f"再生中: **{current['title']}**" if current else "再生中: なし"]
        lines.extend(f"{i}. {track['title']}" for i, track in enumerate(upcoming[:10], 1))
        await interaction.response.send_message("\n".join(lines))

    @app_commands.command(name="leave", description="ボイスチャンネルから退出します")
    async def leave(self, interaction: discord.Interaction):
        voice = interaction.guild.voice_client if interaction.guild else None
        if voice:
            if interaction.guild_id:
                self.queues[interaction.guild_id] = []
                self.now_playing.pop(interaction.guild_id, None)
            await voice.disconnect()
            await interaction.response.send_message("ボイスチャンネルから退出しました。")
        else:
            await interaction.response.send_message("Botはボイスチャンネルにいません。")


async def setup(bot: commands.Bot):
    await bot.add_cog(Music(bot))
