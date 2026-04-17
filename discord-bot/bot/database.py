import sqlite3
import aiosqlite
import asyncio
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import config

# ─────────────────────────────────────────
# Менеджер базы данных
# ─────────────────────────────────────────
class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.db_path = config.bot.db_path
        self._connection = None

    # ── Подключение ────────────────────────
    async def connect(self):
        """Подключается к базе данных и создаёт таблицы"""
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row

        # Включаем WAL режим для производительности
        await self._connection.execute("PRAGMA journal_mode=WAL")
        await self._connection.execute("PRAGMA foreign_keys=ON")
        await self._connection.execute("PRAGMA synchronous=NORMAL")

        await self._create_tables()
        print(f"✅ База данных подключена: {self.db_path}")

    async def disconnect(self):
        """Закрывает соединение"""
        if self._connection:
            await self._connection.close()
            print("❌ База данных отключена")

    # ── Создание таблиц ────────────────────
    async def _create_tables(self):
        """Создаёт все необходимые таблицы"""
        queries = [
            # Тикеты
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     TEXT NOT NULL,
                channel_id  TEXT NOT NULL UNIQUE,
                status      TEXT NOT NULL DEFAULT 'open'
                            CHECK(status IN ('open', 'closed')),
                reason      TEXT,
                closed_by   TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                closed_at   TEXT
            )
            """,

            # Наказания
            """
            CREATE TABLE IF NOT EXISTS punishments (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                type        TEXT NOT NULL
                            CHECK(type IN ('warn','mute','kick','ban','unmute','unban')),
                user_id     TEXT NOT NULL,
                mod_id      TEXT NOT NULL,
                reason      TEXT NOT NULL DEFAULT 'Не указана',
                duration    INTEGER,
                active      INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                expires_at  TEXT
            )
            """,

            # Активность
            """
            CREATE TABLE IF NOT EXISTS activity (
                user_id         TEXT PRIMARY KEY,
                messages        INTEGER NOT NULL DEFAULT 0,
                voice_minutes   INTEGER NOT NULL DEFAULT 0,
                last_message    TEXT,
                last_voice      TEXT,
                updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,

            # Опросы
            """
            CREATE TABLE IF NOT EXISTS polls (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                question    TEXT NOT NULL,
                options     TEXT NOT NULL,
                channel_id  TEXT NOT NULL,
                message_id  TEXT,
                creator_id  TEXT NOT NULL,
                active      INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                ends_at     TEXT
            )
            """,

            # Голоса в опросах
            """
            CREATE TABLE IF NOT EXISTS poll_votes (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                poll_id      INTEGER NOT NULL,
                user_id      TEXT NOT NULL,
                option_index INTEGER NOT NULL,
                voted_at     TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(poll_id, user_id),
                FOREIGN KEY(poll_id) REFERENCES polls(id) ON DELETE CASCADE
            )
            """,

            # Логи
            """
            CREATE TABLE IF NOT EXISTS logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                type        TEXT NOT NULL,
                user_id     TEXT,
                target_id   TEXT,
                channel_id  TEXT,
                content     TEXT,
                extra       TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,

            # Настройки сервера
            """
            CREATE TABLE IF NOT EXISTS guild_settings (
                key         TEXT PRIMARY KEY,
                value       TEXT NOT NULL,
                updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """,

            # Голосовые сессии (для подсчёта времени)
            """
            CREATE TABLE IF NOT EXISTS voice_sessions (
                user_id     TEXT PRIMARY KEY,
                joined_at   TEXT NOT NULL
            )
            """
        ]

        # Индексы для производительности
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_punishments_user ON punishments(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_punishments_type ON punishments(type)",
            "CREATE INDEX IF NOT EXISTS idx_punishments_active ON punishments(active)",
            "CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status)",
            "CREATE INDEX IF NOT EXISTS idx_poll_votes_poll ON poll_votes(poll_id)",
            "CREATE INDEX IF NOT EXISTS idx_logs_type ON logs(type)",
            "CREATE INDEX IF NOT EXISTS idx_logs_user ON logs(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_activity_messages ON activity(messages DESC)",
        ]

        async with self._connection.cursor() as cur:
            for query in queries:
                await cur.execute(query)
            for index in indexes:
                await cur.execute(index)

        await self._connection.commit()

    # ── Универсальные методы ───────────────
    async def execute(self, query: str, params: tuple = ()) -> aiosqlite.Cursor:
        cur = await self._connection.execute(query, params)
        await self._connection.commit()
        return cur

    async def fetchone(self, query: str, params: tuple = ()) -> Optional[Dict]:
        async with self._connection.execute(query, params) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def fetchall(self, query: str, params: tuple = ()) -> List[Dict]:
        async with self._connection.execute(query, params) as cur:
            rows = await cur.fetchall()
            return [dict(row) for row in rows]

    # ─────────────────────────────────────
    # ТИКЕТЫ
    # ─────────────────────────────────────
    async def create_ticket(
        self,
        user_id: str,
        channel_id: str,
        reason: str = None
    ) -> int:
        cur = await self.execute(
            """INSERT INTO tickets (user_id, channel_id, reason)
               VALUES (?, ?, ?)""",
            (user_id, channel_id, reason)
        )
        return cur.lastrowid

    async def get_ticket(self, channel_id: str) -> Optional[Dict]:
        return await self.fetchone(
            "SELECT * FROM tickets WHERE channel_id = ?",
            (channel_id,)
        )

    async def get_user_tickets(
        self,
        user_id: str,
        status: str = None
    ) -> List[Dict]:
        if status:
            return await self.fetchall(
                "SELECT * FROM tickets WHERE user_id=? AND status=? ORDER BY created_at DESC",
                (user_id, status)
            )
        return await self.fetchall(
            "SELECT * FROM tickets WHERE user_id=? ORDER BY created_at DESC",
            (user_id,)
        )

    async def close_ticket(self, channel_id: str, closed_by: str) -> bool:
        cur = await self.execute(
            """UPDATE tickets
               SET status='closed', closed_by=?, closed_at=datetime('now')
               WHERE channel_id=? AND status='open'""",
            (closed_by, channel_id)
        )
        return cur.rowcount > 0

    async def count_open_tickets(self, user_id: str) -> int:
        row = await self.fetchone(
            "SELECT COUNT(*) as c FROM tickets WHERE user_id=? AND status='open'",
            (user_id,)
        )
        return row["c"] if row else 0

    # ─────────────────────────────────────
    # НАКАЗАНИЯ
    # ─────────────────────────────────────
    async def add_punishment(
        self,
        type: str,
        user_id: str,
        mod_id: str,
        reason: str = "Не указана",
        duration: int = None,
        expires_at: str = None
    ) -> int:
        cur = await self.execute(
            """INSERT INTO punishments
               (type, user_id, mod_id, reason, duration, expires_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (type, user_id, mod_id, reason, duration, expires_at)
        )
        return cur.lastrowid

    async def get_user_punishments(
        self,
        user_id: str,
        type: str = None
    ) -> List[Dict]:
        if type:
            return await self.fetchall(
                """SELECT * FROM punishments
                   WHERE user_id=? AND type=?
                   ORDER BY created_at DESC""",
                (user_id, type)
            )
        return await self.fetchall(
            "SELECT * FROM punishments WHERE user_id=? ORDER BY created_at DESC",
            (user_id,)
        )

    async def count_warns(self, user_id: str) -> int:
        row = await self.fetchone(
            "SELECT COUNT(*) as c FROM punishments WHERE user_id=? AND type='warn' AND active=1",
            (user_id,)
        )
        return row["c"] if row else 0

    async def deactivate_punishment(self, punishment_id: int) -> bool:
        cur = await self.execute(
            "UPDATE punishments SET active=0 WHERE id=?",
            (punishment_id,)
        )
        return cur.rowcount > 0

    async def get_active_mutes(self) -> List[Dict]:
        return await self.fetchall(
            """SELECT * FROM punishments
               WHERE type='mute' AND active=1
               AND expires_at IS NOT NULL
               AND expires_at <= datetime('now')"""
        )

    async def get_punishment_stats(self) -> Dict:
        rows = await self.fetchall(
            """SELECT type, COUNT(*) as count
               FROM punishments GROUP BY type"""
        )
        return {row["type"]: row["count"] for row in rows}

    # ─────────────────────────────────────
    # АКТИВНОСТЬ
    # ─────────────────────────────────────
    async def increment_messages(self, user_id: str):
        await self.execute(
            """INSERT INTO activity (user_id, messages, last_message, updated_at)
               VALUES (?, 1, datetime('now'), datetime('now'))
               ON CONFLICT(user_id) DO UPDATE SET
                   messages = messages + 1,
                   last_message = datetime('now'),
                   updated_at = datetime('now')""",
            (user_id,)
        )

    async def add_voice_minutes(self, user_id: str, minutes: int):
        await self.execute(
            """INSERT INTO activity (user_id, voice_minutes, last_voice, updated_at)
               VALUES (?, ?, datetime('now'), datetime('now'))
               ON CONFLICT(user_id) DO UPDATE SET
                   voice_minutes = voice_minutes + ?,
                   last_voice = datetime('now'),
                   updated_at = datetime('now')""",
            (user_id, minutes, minutes)
        )

    async def get_user_activity(self, user_id: str) -> Optional[Dict]:
        return await self.fetchone(
            "SELECT * FROM activity WHERE user_id = ?",
            (user_id,)
        )

    async def get_top_activity(
        self,
        limit: int = 10,
        order_by: str = "messages"
    ) -> List[Dict]:
        column = "voice_minutes" if order_by == "voice" else "messages"
        return await self.fetchall(
            f"""SELECT user_id, messages, voice_minutes,
                (messages + voice_minutes * 2) as score
                FROM activity
                ORDER BY {column} DESC
                LIMIT ?""",
            (limit,)
        )

    # ─────────────────────────────────────
    # ГОЛОСОВЫЕ СЕССИИ
    # ─────────────────────────────────────
    async def start_voice_session(self, user_id: str):
        await self.execute(
            """INSERT OR REPLACE INTO voice_sessions (user_id, joined_at)
               VALUES (?, datetime('now'))""",
            (user_id,)
        )

    async def end_voice_session(self, user_id: str) -> Optional[int]:
        """Завершает сессию и возвращает количество минут"""
        row = await self.fetchone(
            "SELECT joined_at FROM voice_sessions WHERE user_id = ?",
            (user_id,)
        )
        if not row:
            return None

        await self.execute(
            "DELETE FROM voice_sessions WHERE user_id = ?",
            (user_id,)
        )

        joined = datetime.fromisoformat(row["joined_at"])
        minutes = int((datetime.utcnow() - joined).total_seconds() / 60)
        return max(minutes, 0)

    # ─────────────────────────────────────
    # ОПРОСЫ
    # ─────────────────────────────────────
    async def create_poll(
        self,
        question: str,
        options: str,
        channel_id: str,
        creator_id: str,
        ends_at: str = None
    ) -> int:
        cur = await self.execute(
            """INSERT INTO polls
               (question, options, channel_id, creator_id, ends_at)
               VALUES (?, ?, ?, ?, ?)""",
            (question, options, channel_id, creator_id, ends_at)
        )
        return cur.lastrowid

    async def set_poll_message(self, poll_id: int, message_id: str):
        await self.execute(
            "UPDATE polls SET message_id=? WHERE id=?",
            (message_id, poll_id)
        )

    async def get_poll(self, poll_id: int) -> Optional[Dict]:
        return await self.fetchone(
            "SELECT * FROM polls WHERE id = ?",
            (poll_id,)
        )

    async def close_poll(self, poll_id: int) -> bool:
        cur = await self.execute(
            "UPDATE polls SET active=0 WHERE id=?",
            (poll_id,)
        )
        return cur.rowcount > 0

    async def add_vote(
        self,
        poll_id: int,
        user_id: str,
        option_index: int
    ) -> bool:
        """Добавляет голос. Возвращает True если успешно"""
        try:
            await self.execute(
                """INSERT INTO poll_votes (poll_id, user_id, option_index)
                   VALUES (?, ?, ?)""",
                (poll_id, user_id, option_index)
            )
            return True
        except Exception:
            return False

    async def change_vote(
        self,
        poll_id: int,
        user_id: str,
        option_index: int
    ):
        await self.execute(
            """UPDATE poll_votes
               SET option_index=?, voted_at=datetime('now')
               WHERE poll_id=? AND user_id=?""",
            (option_index, poll_id, user_id)
        )

    async def get_poll_results(self, poll_id: int) -> List[Dict]:
        return await self.fetchall(
            """SELECT option_index, COUNT(*) as votes
               FROM poll_votes WHERE poll_id=?
               GROUP BY option_index
               ORDER BY option_index""",
            (poll_id,)
        )

    async def has_voted(self, poll_id: int, user_id: str) -> Optional[int]:
        """Возвращает индекс варианта если уже голосовал"""
        row = await self.fetchone(
            "SELECT option_index FROM poll_votes WHERE poll_id=? AND user_id=?",
            (poll_id, user_id)
        )
        return row["option_index"] if row else None

    # ─────────────────────────────────────
    # ЛОГИ
    # ─────────────────────────────────────
    async def add_log(
        self,
        type: str,
        user_id: str = None,
        target_id: str = None,
        channel_id: str = None,
        content: str = None,
        extra: str = None
    ) -> int:
        cur = await self.execute(
            """INSERT INTO logs
               (type, user_id, target_id, channel_id, content, extra)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (type, user_id, target_id, channel_id, content, extra)
        )
        return cur.lastrowid

    async def get_logs(
        self,
        type: str = None,
        user_id: str = None,
        limit: int = 50
    ) -> List[Dict]:
        query = "SELECT * FROM logs WHERE 1=1"
        params = []

        if type:
            query += " AND type=?"
            params.append(type)
        if user_id:
            query += " AND user_id=?"
            params.append(user_id)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        return await self.fetchall(query, tuple(params))

    # ─────────────────────────────────────
    # НАСТРОЙКИ
    # ─────────────────────────────────────
    async def set_setting(self, key: str, value: str):
        await self.execute(
            """INSERT INTO guild_settings (key, value, updated_at)
               VALUES (?, ?, datetime('now'))
               ON CONFLICT(key) DO UPDATE SET
                   value=excluded.value,
                   updated_at=datetime('now')""",
            (key, value)
        )

    async def get_setting(self, key: str, default: str = None) -> Optional[str]:
        row = await self.fetchone(
            "SELECT value FROM guild_settings WHERE key=?",
            (key,)
        )
        return row["value"] if row else default

    async def get_all_settings(self) -> Dict:
        rows = await self.fetchall("SELECT key, value FROM guild_settings")
        return {row["key"]: row["value"] for row in rows}

# Глобальный экземпляр
db = Database()
