
import sqlite3
from pathlib import Path
from contextlib import contextmanager


# =====================================
# Database Settings
# =====================================

DB_PATH = Path("obungbot.db")

ROULETTE_COST = 500


# =====================================
# Connection
# =====================================

@contextmanager
def get_connection():

    connection = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")

        yield connection

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =====================================
# Initialization
# =====================================

def initialize_database():

    with get_connection() as db:

        # 既存設定データ
        db.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        # ポイント
        db.execute("""
            CREATE TABLE IF NOT EXISTS user_points (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                points INTEGER NOT NULL DEFAULT 0
                    CHECK(points >= 0),

                PRIMARY KEY (guild_id, user_id)
            )
        """)

        # ミッション進捗
        db.execute("""
            CREATE TABLE IF NOT EXISTS mission_progress (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,

                message_count INTEGER NOT NULL DEFAULT 0,
                voice_count INTEGER NOT NULL DEFAULT 0,
                admin_game_done INTEGER NOT NULL DEFAULT 0,

                PRIMARY KEY (guild_id, user_id)
            )
        """)

        # ルーレット履歴
        db.execute("""
            CREATE TABLE IF NOT EXISTS roulette_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,

                prize TEXT NOT NULL,
                points_spent INTEGER NOT NULL DEFAULT 500,

                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,

                roblox_user_id TEXT,

                status TEXT NOT NULL DEFAULT 'pending'
            )
        """)

        # 履歴検索用インデックス
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_roulette_user
            ON roulette_history (
                guild_id,
                user_id,
                id
            )
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_roulette_status
            ON roulette_history (
                guild_id,
                status,
                expires_at
            )
        """)

        # 旧pointsテーブルからの安全な移行
        migrate_old_points(db)


# =====================================
# Legacy Migration
# =====================================

def migrate_old_points(db):

    table = db.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
          AND name='points'
    """).fetchone()

    if not table:
        return

    columns = {
        row["name"]
        for row in db.execute(
            "PRAGMA table_info(points)"
        ).fetchall()
    }

    if not {
        "guild_id",
        "user_id"
    }.issubset(columns):
        return

    if "points" in columns:
        amount_column = "points"

    elif "amount" in columns:
        amount_column = "amount"

    else:
        return

    db.execute(f"""
        INSERT OR IGNORE INTO user_points (
            guild_id,
            user_id,
            points
        )
        SELECT
            guild_id,
            user_id,
            MAX(0, {amount_column})
        FROM points
    """)


# =====================================
# Internal Helpers
# =====================================

def _get_points(db, guild_id, user_id):

    row = db.execute("""
        SELECT points
        FROM user_points
        WHERE guild_id=?
          AND user_id=?
    """, (
        guild_id,
        user_id
    )).fetchone()

    return row["points"] if row else 0


def _add_points(db, guild_id, user_id, amount):

    if amount < 0:
        raise ValueError("amount must not be negative")

    db.execute("""
        INSERT INTO user_points (
            guild_id,
            user_id,
            points
        )
        VALUES (?, ?, ?)

        ON CONFLICT(guild_id, user_id)
        DO UPDATE SET
            points = points + excluded.points
    """, (
        guild_id,
        user_id,
        amount
    ))


def _ensure_progress(db, guild_id, user_id):

    db.execute("""
        INSERT OR IGNORE INTO mission_progress (
            guild_id,
            user_id
        )
        VALUES (?, ?)
    """, (
        guild_id,
        user_id
    ))


def _get_progress(db, guild_id, user_id):

    _ensure_progress(
        db,
        guild_id,
        user_id
    )

    row = db.execute("""
        SELECT
            message_count,
            voice_count,
            admin_game_done

        FROM mission_progress

        WHERE guild_id=?
          AND user_id=?
    """, (
        guild_id,
        user_id
    )).fetchone()

    return {
        "message_count": row["message_count"],
        "voice_count": row["voice_count"],
        "admin_game_done": bool(
            row["admin_game_done"]
        )
    }


# =====================================
# Points
# =====================================

def get_points(guild_id, user_id):

    with get_connection() as db:

        return _get_points(
            db,
            guild_id,
            user_id
        )


def add_points(guild_id, user_id, amount):

    with get_connection() as db:

        _add_points(
            db,
            guild_id,
            user_id,
            amount
        )

        return _get_points(
            db,
            guild_id,
            user_id
        )


def remove_points(guild_id, user_id, amount):

    if amount < 0:
        raise ValueError("amount must not be negative")

    with get_connection() as db:

        cursor = db.execute("""
            UPDATE user_points

            SET points = points - ?

            WHERE guild_id=?
              AND user_id=?
              AND points >= ?
        """, (
            amount,
            guild_id,
            user_id,
            amount
        ))

        if cursor.rowcount == 0:
            return False

        return True


# =====================================
# Mission Progress
# =====================================

def get_mission_progress(guild_id, user_id):

    with get_connection() as db:

        return _get_progress(
            db,
            guild_id,
            user_id
        )


# =====================================
# Mission Cycle
# =====================================

def _reset_if_completed(db, guild_id, user_id):

    progress = _get_progress(
        db,
        guild_id,
        user_id
    )

    completed = (
        progress["message_count"] >= 10
        and progress["voice_count"] >= 10
        and progress["admin_game_done"]
    )

    if completed:

        db.execute("""
            UPDATE mission_progress

            SET message_count=0,
                voice_count=0,
                admin_game_done=0

            WHERE guild_id=?
              AND user_id=?
        """, (
            guild_id,
            user_id
        ))

    return completed


# =====================================
# Message Mission
# =====================================

def increment_message_progress(guild_id, user_id):

    with get_connection() as db:

        progress = _get_progress(
            db,
            guild_id,
            user_id
        )

        reward = 0

        if progress["message_count"] < 10:

            new_count = (
                progress["message_count"] + 1
            )

            db.execute("""
                UPDATE mission_progress

                SET message_count=?

                WHERE guild_id=?
                  AND user_id=?
            """, (
                new_count,
                guild_id,
                user_id
            ))

            if new_count == 10:

                reward = 5

                _add_points(
                    db,
                    guild_id,
                    user_id,
                    reward
                )

        cycle_completed = _reset_if_completed(
            db,
            guild_id,
            user_id
        )

        return {
            "progress": _get_progress(
                db,
                guild_id,
                user_id
            ),
            "reward": reward,
            "cycle_completed": cycle_completed
        }


# =====================================
# Voice Mission
# =====================================

def increment_voice_progress(guild_id, user_id):

    with get_connection() as db:

        progress = _get_progress(
            db,
            guild_id,
            user_id
        )

        reward = 0

        if progress["voice_count"] < 10:

            new_count = (
                progress["voice_count"] + 1
            )

            db.execute("""
                UPDATE mission_progress

                SET voice_count=?

                WHERE guild_id=?
                  AND user_id=?
            """, (
                new_count,
                guild_id,
                user_id
            ))

            if new_count == 10:

                reward = 5

                _add_points(
                    db,
                    guild_id,
                    user_id,
                    reward
                )

        cycle_completed = _reset_if_completed(
            db,
            guild_id,
            user_id
        )

        return {
            "progress": _get_progress(
                db,
                guild_id,
                user_id
            ),
            "reward": reward,
            "cycle_completed": cycle_completed
        }


# =====================================
# Admin Game Mission
# =====================================

def complete_admin_game_mission(
    guild_id,
    user_id
):

    with get_connection() as db:

        progress = _get_progress(
            db,
            guild_id,
            user_id
        )

        reward = 0

        if not progress["admin_game_done"]:

            db.execute("""
                UPDATE mission_progress

                SET admin_game_done=1

                WHERE guild_id=?
                  AND user_id=?
            """, (
                guild_id,
                user_id
            ))

            reward = 10

            _add_points(
                db,
                guild_id,
                user_id,
                reward
            )

        cycle_completed = _reset_if_completed(
            db,
            guild_id,
            user_id
        )

        return {
            "progress": _get_progress(
                db,
                guild_id,
                user_id
            ),
            "reward": reward,
            "cycle_completed": cycle_completed
        }


# =====================================
# Roulette
# =====================================

def execute_roulette(
    guild_id,
    user_id,
    cost,
    prize,
    created_at,
    expires_at
):

    if cost <= 0:
        raise ValueError("cost must be positive")

    with get_connection() as db:

        # ポイント消費
        cursor = db.execute("""
            UPDATE user_points

            SET points = points - ?

            WHERE guild_id=?
              AND user_id=?
              AND points >= ?
        """, (
            cost,
            guild_id,
            user_id,
            cost
        ))

        if cursor.rowcount == 0:

            return {
                "success": False,
                "balance": _get_points(
                    db,
                    guild_id,
                    user_id
                ),
                "history_id": None
            }

        # 当選・はずれの状態
        status = (
            "lost"
            if prize == "はずれ"
            else "pending"
        )

        # 履歴登録
        cursor = db.execute("""
            INSERT INTO roulette_history (
                guild_id,
                user_id,
                prize,
                points_spent,
                created_at,
                expires_at,
                status
            )

            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            guild_id,
            user_id,
            prize,
            cost,
            created_at,
            expires_at,
            status
        ))

        return {
            "success": True,
            "balance": _get_points(
                db,
                guild_id,
                user_id
            ),
            "history_id": cursor.lastrowid
        }


# =====================================
# Roulette History
# =====================================

def get_roulette_history(
    guild_id,
    user_id,
    limit=10
):

    with get_connection() as db:

        return db.execute("""
            SELECT *

            FROM roulette_history

            WHERE guild_id=?
              AND user_id=?

            ORDER BY id DESC

            LIMIT ?
        """, (
            guild_id,
            user_id,
            limit
        )).fetchall()


def get_pending_roulette(
    guild_id,
    user_id
):

    with get_connection() as db:

        return db.execute("""
            SELECT *

            FROM roulette_history

            WHERE guild_id=?
              AND user_id=?
              AND status='pending'

            ORDER BY id DESC
        """, (
            guild_id,
            user_id
        )).fetchall()


# =====================================
# Submit Roulette Claim
# =====================================

def submit_roulette_claim(
    history_id,
    guild_id,
    user_id,
    roblox_user_id,
    now
):

    if not str(roblox_user_id).isdigit():
        return False

    with get_connection() as db:

        cursor = db.execute("""
            UPDATE roulette_history

            SET roblox_user_id=?,
                status='claimed'

            WHERE id=?
              AND guild_id=?
              AND user_id=?
              AND status='pending'
              AND expires_at >= ?
        """, (
            str(roblox_user_id),
            history_id,
            guild_id,
            user_id,
            now
        ))

        return cursor.rowcount == 1


# =====================================
# Expire Roulette Claims
# =====================================

def expire_roulette_claims(now):

    with get_connection() as db:

        cursor = db.execute("""
            UPDATE roulette_history

            SET status='expired'

            WHERE status='pending'
              AND expires_at < ?
        """, (now,))

        return cursor.rowcount
