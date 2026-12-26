
import aiosqlite
import config


SCHEMA = '''
CREATE TABLE IF NOT EXISTS members (
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    messages INTEGER NOT NULL DEFAULT 0,
    voice_joins INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (guild_id, user_id)
);

CREATE TABLE IF NOT EXISTS settings (
    guild_id INTEGER NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (guild_id, key)
);

CREATE TABLE IF NOT EXISTS custom_commands (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    response TEXT NOT NULL,
    PRIMARY KEY (guild_id, name)
);

CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
'''


# =====================================
# Database Initialization
# =====================================

async def init_db():

    async with aiosqlite.connect(config.DATABASE_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


# =====================================
# Settings
# =====================================

async def set_setting(guild_id: int, key: str, value: str):

    async with aiosqlite.connect(config.DATABASE_PATH) as db:

        await db.execute(
            '''
            INSERT INTO settings (guild_id, key, value)
            VALUES (?, ?, ?)
            ON CONFLICT(guild_id, key)
            DO UPDATE SET value = excluded.value
            ''',
            (guild_id, key, str(value))
        )

        await db.commit()


async def get_setting(guild_id: int, key: str, default=None):

    async with aiosqlite.connect(config.DATABASE_PATH) as db:

        cur = await db.execute(
            '''
            SELECT value
            FROM settings
            WHERE guild_id = ? AND key = ?
            ''',
            (guild_id, key)
        )

        row = await cur.fetchone()

        return row[0] if row else default


# =====================================
# Log Channel Settings
# =====================================

async def set_log_channel(
    guild_id: int,
    log_type: str,
    channel_id: int
):

    await set_setting(
        guild_id,
        f"log_channel_{log_type}",
        str(channel_id)
    )


async def get_log_channel(
    guild_id: int,
    log_type: str
):

    value = await get_setting(
        guild_id,
        f"log_channel_{log_type}"
    )

    return int(value) if value else None


# =====================================
# Points
# =====================================

async def add_points(
    guild_id: int,
    user_id: int,
    amount: int
):

    async with aiosqlite.connect(config.DATABASE_PATH) as db:

        await db.execute(
            '''
            INSERT OR IGNORE INTO members
            (guild_id, user_id)
            VALUES (?, ?)
            ''',
            (guild_id, user_id)
        )

        await db.execute(
            '''
            UPDATE members
            SET points = MAX(0, points + ?)
            WHERE guild_id = ? AND user_id = ?
            ''',
            (amount, guild_id, user_id)
        )

        await db.commit()

        cur = await db.execute(
            '''
            SELECT points
            FROM members
            WHERE guild_id = ? AND user_id = ?
            ''',
            (guild_id, user_id)
        )

        return (await cur.fetchone())[0]


async def get_points(guild_id: int, user_id: int):

    async with aiosqlite.connect(config.DATABASE_PATH) as db:

        cur = await db.execute(
            '''
            SELECT points
            FROM members
            WHERE guild_id = ? AND user_id = ?
            ''',
            (guild_id, user_id)
        )

        row = await cur.fetchone()

        return row[0] if row else 0


# =====================================
# Event Logs
# =====================================

async def log_event(
    guild_id: int,
    kind: str,
    detail: str
):

    async with aiosqlite.connect(config.DATABASE_PATH) as db:

        await db.execute(
            '''
            INSERT INTO logs (guild_id, kind, detail)
            VALUES (?, ?, ?)
            ''',
            (guild_id, kind, detail[:1000])
        )

        await db.commit()
