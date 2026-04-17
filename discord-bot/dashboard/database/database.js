const Database = require("better-sqlite3");
const path = require("path");
const config = require("../config/config");

// ─────────────────────────────────────────
// Менеджер базы данных (Singleton)
// ─────────────────────────────────────────
class DatabaseManager {
  constructor() {
    if (DatabaseManager._instance) {
      return DatabaseManager._instance;
    }
    DatabaseManager._instance = this;

    this.db = null;
    this._connect();
  }

  // ── Подключение ──────────────────────
  _connect() {
    try {
      const dbPath = path.resolve(__dirname, config.database.path);

      this.db = new Database(dbPath, config.database.options);

      // Оптимизация
      this.db.pragma("journal_mode = WAL");
      this.db.pragma("foreign_keys = ON");
      this.db.pragma("synchronous = NORMAL");
      this.db.pragma("cache_size = 10000");

      console.log(✅ БД подключена: ${dbPath});
    } catch (err) {
      console.error("❌ Ошибка подключения к БД:", err.message);
      throw err;
    }
  }

  // ── Универсальные методы ─────────────
  /**
   * Выполняет SELECT и возвращает одну строку
   */
  get(query, params = []) {
    try {
      return this.db.prepare(query).get(...params) || null;
    } catch (err) {
      console.error(DB get error: ${err.message}\nQuery: ${query});
      throw err;
    }
  }

  /**
   * Выполняет SELECT и возвращает все строки
   */
  all(query, params = []) {
    try {
      return this.db.prepare(query).all(...params);
    } catch (err) {
      console.error(DB all error: ${err.message}\nQuery: ${query});
      throw err;
    }
  }

  /**
   * Выполняет INSERT/UPDATE/DELETE
   */
  run(query, params = []) {
    try {
      return this.db.prepare(query).run(...params);
    } catch (err) {
```
      console.error(`DB run error: ${err.message}\\nQuery: ${query}`);
      throw err;
    }
  }

  /**
   * Выполняет несколько запросов в транзакции
   */
  transaction(fn) {
    return this.db.transaction(fn)();
  }

  // ─────────────────────────────────────
  // СТАТИСТИКА
  // ─────────────────────────────────────
  getStats() {
    return {
      messages: this.get(
        "SELECT COALESCE(SUM(messages), 0) as total FROM activity"
      )?.total || 0,

      voiceMinutes: this.get(
        "SELECT COALESCE(SUM(voice_minutes), 0) as total FROM activity"
      )?.total || 0,

      tickets: {
        total: this.get("SELECT COUNT(*) as c FROM tickets")?.c || 0,
        open:  this.get("SELECT COUNT(*) as c FROM tickets WHERE status='open'")?.c || 0,
        closed: this.get("SELECT COUNT(*) as c FROM tickets WHERE status='closed'")?.c || 0
      },

      punishments: {
        total: this.get("SELECT COUNT(*) as c FROM punishments")?.c || 0,
        warn:  this.get("SELECT COUNT(*) as c FROM punishments WHERE type='warn'")?.c || 0,
        mute:  this.get("SELECT COUNT(*) as c FROM punishments WHERE type='mute'")?.c || 0,
        kick:  this.get("SELECT COUNT(*) as c FROM punishments WHERE type='kick'")?.c || 0,
        ban:   this.get("SELECT COUNT(*) as c FROM punishments WHERE type='ban'")?.c || 0
      },

      polls: {
        total:  this.get("SELECT COUNT(*) as c FROM polls")?.c || 0,
        active: this.get("SELECT COUNT(*) as c FROM polls WHERE active=1")?.c || 0
      }
    };
  }

  // ─────────────────────────────────────
  // ТИКЕТЫ
  // ─────────────────────────────────────
  getTickets({ status, limit, offset } = {}) {
    const { defaultLimit } = config.pagination;
    let query = "SELECT * FROM tickets";
    const params = [];

    if (status) {
      query += " WHERE status = ?";
      params.push(status);
    }

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?";
    params.push(limit || defaultLimit, offset || 0);

    const tickets = this.all(query, params);
    const total = this.get(
      status
        ? "SELECT COUNT(*) as c FROM tickets WHERE status=?"
        : "SELECT COUNT(*) as c FROM tickets",
      status ? [status] : []
    )?.c || 0;

    return { tickets, total };
  }

  getTicketById(id) {
    return this.get("SELECT * FROM tickets WHERE id = ?", [id]);
  }

  // ─────────────────────────────────────
  // НАКАЗАНИЯ
  // ─────────────────────────────────────
  getPunishments({ type, userId, limit, offset } = {}) {
    const { defaultLimit } = config.pagination;
    let query = "SELECT * FROM punishments WHERE 1=1";
    const params = [];

    if (type)   { query += " AND type=?";    params.push(type); }
    if (userId) { query += " AND user_id=?"; params.push(userId); }

    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?";
    params.push(limit || defaultLimit, offset || 0);

    const punishments = this.all(query, params);
    const total = this.get("SELECT COUNT(*) as c FROM punishments")?.c || 0;

    return { punishments, total };
  }

  getPunishmentStats() {
    const rows = this.all(
      "SELECT type, COUNT(*) as count FROM punishments GROUP BY type"
    );
    const stats = { warn: 0, mute: 0, kick: 0, ban: 0 };
    rows.forEach(r => { stats[r.type] = r.count; });
    return stats;
  }

  deletePunishment(id) {
    return this.run("DELETE FROM punishments WHERE id=?", [id]);
  }

  // ─────────────────────────────────────
  // АКТИВНОСТЬ
  // ─────────────────────────────────────
  getTopActivity({ category = "messages", limit = 10 } = {}) {
    const orderBy = category === "voice" ? "voice_minutes" : "messages";
    return this.all(
      `SELECT user_id, messages, voice_minutes,
       (messages + voice_minutes * 2) as score
       FROM activity
       ORDER BY ${orderBy} DESC
       LIMIT ?`,
      [limit]
    );
  }

  getUserActivity(userId) {
    return this.get(
      "SELECT * FROM activity WHERE user_id=?",
      [userId]
    );
  }

  getActivityChart(limit = 7) {
    return this.all(
      `SELECT user_id, messages, voice_minutes
```
```
       FROM activity
       ORDER BY messages DESC
       LIMIT ?`,
      [limit]
    );
  }

  // ─────────────────────────────────────
  // ОПРОСЫ
  // ─────────────────────────────────────
  getPolls({ active } = {}) {
    let query = "SELECT * FROM polls";
    const params = [];

    if (active !== undefined) {
      query += " WHERE active=?";
      params.push(active);
    }

    query += " ORDER BY id DESC LIMIT 50";
    const polls = this.all(query, params);

    // Добавляем количество голосов
    return polls.map(poll => {
      const votes = this.get(
        "SELECT COUNT(*) as total FROM poll_votes WHERE poll_id=?",
        [poll.id]
      );
      return { ...poll, totalVotes: votes?.total || 0 };
    });
  }

  getPollById(id) {
    const poll = this.get("SELECT * FROM polls WHERE id=?", [id]);
    if (!poll) return null;

    const votes = this.all(
      `SELECT option_index, COUNT(*) as count
       FROM poll_votes WHERE poll_id=?
       GROUP BY option_index`,
      [id]
    );

    const options = JSON.parse(poll.options);
    const results = options.map((opt, i) => {
      const voteData = votes.find(v => v.option_index === i);
      return { option: opt, votes: voteData?.count || 0 };
    });

    const totalVotes = results.reduce((s, r) => s + r.votes, 0);
    return { ...poll, results, totalVotes };
  }

  // ─────────────────────────────────────
  // ЛОГИ
  // ─────────────────────────────────────
  getLogs({ type, userId, limit = 50 } = {}) {
    let query = "SELECT * FROM logs WHERE 1=1";
    const params = [];

    if (type)   { query += " AND type=?";    params.push(type); }
    if (userId) { query += " AND user_id=?"; params.push(userId); }

    query += " ORDER BY created_at DESC LIMIT ?";
    params.push(limit);

    return this.all(query, params);
  }

  // ─────────────────────────────────────
  // НАСТРОЙКИ
  // ─────────────────────────────────────
  getSetting(key, defaultValue = null) {
    const row = this.get(
      "SELECT value FROM guild_settings WHERE key=?",
      [key]
    );
    return row ? row.value : defaultValue;
  }

  setSetting(key, value) {
    return this.run(
      `INSERT INTO guild_settings (key, value, updated_at)
       VALUES (?, ?, datetime('now'))
       ON CONFLICT(key) DO UPDATE SET
           value=excluded.value,
           updated_at=datetime('now')`,
      [key, value]
    );
  }

  getAllSettings() {
    const rows = this.all("SELECT key, value FROM guild_settings");
    return Object.fromEntries(rows.map(r => [r.key, r.value]));
  }

  // ── Закрытие ─────────────────────────
  close() {
    if (this.db) {
      this.db.close();
      console.log("❌ БД закрыта");
    }
  }
}

// Экспортируем синглтон
module.exports = new DatabaseManager();
```

\-\-\-