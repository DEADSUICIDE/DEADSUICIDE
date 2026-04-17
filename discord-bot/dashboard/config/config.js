require("dotenv").config({ path: "../bot/.env" });

// ─────────────────────────────────────────
// Конфигурация Dashboard
// ─────────────────────────────────────────
const config = {
  // Сервер
  server: {
    port: parseInt(process.env.DASHBOARD_PORT) || 3000,
    url: process.env.DASHBOARD_URL || "http://localhost:3000",
    env: process.env.NODE_ENV || "development",
    isDev: process.env.NODE_ENV !== "production"
  },

  // Discord OAuth2
  discord: {
    clientId: process.env.CLIENT_ID || "",
    clientSecret: process.env.CLIENT_SECRET || "",
    callbackUrl: process.env.CALLBACK_URL || "http://localhost:3000/auth/callback",
    scopes: ["identify", "guilds"],
    guildId: process.env.GUILD_ID || ""
  },

  // Сессия
  session: {
    secret: process.env.SESSION_SECRET || "change-me-in-production",
    maxAge: 7 * 24 * 60 * 60 * 1000,  // 7 дней
    secure: process.env.NODE_ENV === "production"
  },

  // База данных
  database: {
    path: process.env.DB_PATH || "../bot/bot.db",
    options: {
      readonly: false,
      fileMustExist: false,
      timeout: 5000,
      verbose: process.env.NODE_ENV === "development"
        ? console.log
        : null
    }
  },

  // Rate Limiting
  rateLimit: {
    windowMs: 15 * 60 * 1000,   // 15 минут
    max: 100,                     // запросов
    apiMax: 50                    // для API
  },

  // Пагинация
  pagination: {
    defaultLimit: 20,
    maxLimit: 100
  },

  // Socket.IO
  socket: {
    updateInterval: 30 * 1000,   // 30 секунд
    cors: {
      origin: process.env.DASHBOARD_URL || "*",
      methods: ["GET", "POST"]
    }
  },

  // Цвета для графиков
  charts: {
    colors: {
      primary:   "rgba(88, 101, 242, 0.8)",
      secondary: "rgba(87, 242, 135, 0.8)",
      danger:    "rgba(237, 66, 69, 0.8)",
      warning:   "rgba(254, 231, 92, 0.8)",
      orange:    "rgba(235, 108, 45, 0.8)",
      purple:    "rgba(155, 89, 182, 0.8)",
      cyan:      "rgba(52, 152, 219, 0.8)"
    },
    borderColors: {
      primary:   "rgba(88, 101, 242, 1)",
      secondary: "rgba(87, 242, 135, 1)",
      danger:    "rgba(237, 66, 69, 1)",
      warning:   "rgba(254, 231, 92, 1)"
    }
  },

  // Типы наказаний
  punishmentTypes: {
    warn: { label: "⚠️ Варн",  color: "#fee75c" },
    mute: { label: "🔇 Мут",   color: "#eb6c2d" },
    kick: { label: "👢 Кик",   color: "#ed4245" },
    ban:  { label: "🔨 Бан",   color: "#ff0000" }
  },

  // Валидация
  validate() {
    const errors = [];
    if (!this.discord.clientId)     errors.push("CLIENT_ID не задан");
    if (!this.discord.clientSecret) errors.push("CLIENT_SECRET не задан");
    if (this.session.secret === "change-me-in-production" && !this.server.isDev) {
      errors.push("SESSION_SECRET нужно изменить в production");
    }
    return errors;
  }
};

// Проверяем конфиг при запуске
const errors = config.validate();
if (errors.length > 0) {
  console.warn("⚠️  Предупреждения конфигурации:");
  errors.forEach(e => console.warn(   • ${e}));
}

module.exports = config;
