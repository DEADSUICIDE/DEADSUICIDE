```javascript
const express    = require("express");
const session    = require("express-session");
const passport   = require("passport");
const Discord    = require("passport-discord");
const cors       = require("cors");
const helmet     = require("helmet");
const rateLimit  = require("express-rate-limit");
const { createServer } = require("http");
const { Server }       = require("socket.io");
const path       = require("path");

// Наши модули
const config = require("./config/config");
const db     = require("./database/database");

// ─────────────────────────────────────────
const app        = express();
const httpServer = createServer(app);
const io         = new Server(httpServer, { cors: config.socket.cors });

// ─────────────────────────────────────────
// Middleware
// ─────────────────────────────────────────
app.use(helmet({ contentSecurityPolicy: false }));
app.use(cors({ origin: config.server.url, credentials: true }));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));
app.use(express.static(path.join(__dirname, "public")));

app.use(rateLimit({
  windowMs: config.rateLimit.windowMs,
  max: config.rateLimit.max
}));

app.use(session({
  secret: config.session.secret,
  resave: false,
  saveUninitialized: false,
```
  cookie: {
    secure: config.session.secure,
    maxAge: config.session.maxAge
  }
}));

app.use(passport.initialize());
app.use(passport.session());

// ─────────────────────────────────────────
// Passport
// ─────────────────────────────────────────
passport.use(new Discord.Strategy({
  clientID:    config.discord.clientId,
  clientSecret: config.discord.clientSecret,
  callbackURL: config.discord.callbackUrl,
  scope:       config.discord.scopes
}, (accessToken, refreshToken, profile, done) => done(null, profile)));

passport.serializeUser((user, done) => done(null, user));
passport.deserializeUser((user, done) => done(null, user));

// ─────────────────────────────────────────
// Auth
// ─────────────────────────────────────────
const requireAuth = (req, res, next) =>
  req.isAuthenticated()
    ? next()
    : res.status(401).json({ error: "Требуется авторизация" });

app.get("/auth/discord",  passport.authenticate("discord"));
app.get("/auth/callback",
  passport.authenticate("discord", { failureRedirect: "/" }),
  (req, res) => res.redirect("/dashboard")
);
app.get("/auth/logout", (req, res) => req.logout(() => res.redirect("/")));
app.get("/auth/user", requireAuth, (req, res) => {
  const { id, username, avatar, guilds } = req.user;
  res.json({ id, username, avatar, guilds });
});

// ─────────────────────────────────────────
// API Routes
// ─────────────────────────────────────────
app.get("/api/stats", requireAuth, (req, res) => {
  try {
    res.json(db.getStats());
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Тикеты
app.get("/api/tickets", requireAuth, (req, res) => {
  try {
    const { status, limit, offset } = req.query;
    res.json(db.getTickets({ status, limit: +limit, offset: +offset }));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/tickets/:id", requireAuth, (req, res) => {
  try {
    const ticket = db.getTicketById(req.params.id);
    ticket
      ? res.json(ticket)
      : res.status(404).json({ error: "Тикет не найден" });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Наказания
app.get("/api/punishments", requireAuth, (req, res) => {
  try {
    const { type, user_id, limit, offset } = req.query;
    res.json(db.getPunishments({
      type, userId: user_id,
      limit: +limit, offset: +offset
    }));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/punishments/stats", requireAuth, (req, res) => {
  try {
    res.json(db.getPunishmentStats());
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete("/api/punishments/:id", requireAuth, (req, res) => {
  try {
    db.deletePunishment(req.params.id);
    io.emit("punishment_deleted", { id: req.params.id });
    res.json({ success: true });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Активность
app.get("/api/activity/top", requireAuth, (req, res) => {
  try {
    const { category, limit } = req.query;
    res.json(db.getTopActivity({ category, limit: +limit }));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/activity/chart", requireAuth, (req, res) => {
  try {
    res.json(db.getActivityChart());
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/activity/user/:userId", requireAuth, (req, res) => {
  try {
    const user = db.getUserActivity(req.params.userId);
    user
      ? res.json(user)
      : res.status(404).json({ error: "Пользователь не найден" });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Опросы
app.get("/api/polls", requireAuth, (req, res) => {
  try {
    const { active } = req.query;
    const activeVal = active !== undefined ? parseInt(active) : undefined;
    res.json(db.getPolls({ active: activeVal }));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/api/polls/:id", requireAuth, (req, res) => {
  try {
    const poll = db.getPollById(req.params.id);
    poll
      ? res.json(poll)
      : res.status(404).json({ error: "Опрос не найден" });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Настройки
app.get("/api/settings", requireAuth, (req, res) => {
  try {
    res.json(db.getAllSettings());
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post("/api/settings", requireAuth, (req, res) => {
  try {
    const { key, value } = req.body;
    if (!key || value === undefined)
      return res.status(400).json({ error: "key и value обязательны" });
    db.setSetting(key, value);
    res.json({ success: true });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ─────────────────────────────────────────
// Socket.IO
// ─────────────────────────────────────────
io.on("connection", (socket) => {
  console.log(🔌 ${socket.id} подключён);

  socket.on("get_stats", () => {
    try {
      socket.emit("stats_update", db.getStats());
    } catch (err) {
      socket.emit("error", { message: err.message });
    }
  });

  socket.on("disconnect", () => {
    console.log(❌ ${socket.id} отключён);
  });
});

// Авто-обновление
setInterval(() => {
  try {
    io.emit("stats_update", {
      ...db.getStats(),
      timestamp: new Date().toISOString()
    });
  } catch (err) {
    console.error("Stats interval error:", err);
  }
}, config.socket.updateInterval);

// ─────────────────────────────────────────
// SPA Fallback
// ─────────────────────────────────────────
app.get("*", (req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

// ─────────────────────────────────────────
// Запуск
// ─────────────────────────────────────────
httpServer.listen(config.server.port, () => {
  console.log(\n🚀 Dashboard: http://localhost:${config.server.port});
  console.log(📦 Режим: ${config.server.env});
});

// Graceful shutdown
process.on("SIGINT", () => {
  db.close();
  process.exit(0);
});
