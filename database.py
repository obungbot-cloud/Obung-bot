import aiosqlite
import config

SCHEMA = '''
CREATE TABLE IF NOT EXISTS members (
  guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
  points INTEGER NOT NULL DEFAULT 0,
  messages INTEGER NOT NULL DEFAULT 0,
  voice_joins INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (guild_id, user_id)
);
CREATE TABLE IF NOT EXISTS settings (
  guild_id INTEGER NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
  PRIMARY KEY (guild_id, key)
);
CREATE TABLE IF NOT EXISTS custom_commands (
  guild_id INTEGER NOT NULL, name TEXT NOT NULL, response TEXT NOT NULL,
  PRIMARY KEY (guild_id, name)
);
CREATE TABLE IF NOT EXISTS logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
  kind TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
'''

async def init_db():
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()

async def add_points(guild_id: int, user_id: int, amount: int):
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO members(guild_id,user_id) VALUES(?,?)", (guild_id,user_id))
        await db.execute("UPDATE members SET points=MAX(0, points+?) WHERE guild_id=? AND user_id=?", (amount,guild_id,user_id))
        await db.commit()
        cur = await db.execute("SELECT points FROM members WHERE guild_id=? AND user_id=?", (guild_id,user_id))
        return (await cur.fetchone())[0]

async def get_points(guild_id: int, user_id: int):
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        cur = await db.execute("SELECT points FROM members WHERE guild_id=? AND user_id=?", (guild_id,user_id))
        row = await cur.fetchone()
        return row[0] if row else 0

async def log_event(guild_id: int, kind: str, detail: str):
    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.execute("INSERT INTO logs(guild_id,kind,detail) VALUES(?,?,?)", (guild_id,kind,detail[:1000]))
        await db.commit()
