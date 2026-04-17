`javascript
// ─────────────────────────────────────────
// Главный модуль
// ─────────────────────────────────────────
const App = (() => {
  const socket = io();
  let currentPage = "home";
  let activityChart = null;
  let ticketsChart = null;

  // ── Инициализация ──────────────────────
  async function init() {
    await loadUser();
    setupNavigation();
    setupSocket();
    setupMobileMenu();
    navigateTo("home");
  }

  // ── Пользователь ───────────────────────
  async function loadUser() {
    try {
      const res = await fetch("/auth/user");
      if (!res.ok) { window.location.href = "/auth/discord"; return; }

      const user = await res.json();
      const avatar = user.avatar
        ? https://cdn.discordapp.com/avatars/${user.id}/${user.avatar}.png
        : "https://cdn.discordapp.com/embed/avatars/0.png";

      document.getElementById("user-avatar").src = avatar;
      document.getElementById("user-name").textContent = user.username;
    } catch (err) {
      console.error("Auth error:", err);
    }
  }

  // ── Навигация ──────────────────────────
  function setupNavigation() {
    document.querySelectorAll("[data-page]").forEach(el => {
      el.addEventListener("click", e => {
        e.preventDefault();
        navigateTo(el.dataset.page);
        document.getElementById("sidebar").classList.remove("open");
      });
    });
  }

  function navigateTo(page) {
    document.querySelectorAll(".nav-item").forEach(i => i.classList.remove("active"));
    document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));

    const navItem = document.querySelector(.nav-item[data-page="${page}"]);
    if (navItem) navItem.classList.add("active");

    const pageEl = document.getElementById(page-${page});
    if (pageEl) pageEl.classList.add("active");

    currentPage = page;
switch (page) {
      case "home":       loadHome();                  break;
      case "tickets":    TicketsModule.load();        break;
      case "moderation": ModerationModule.load();     break;
      case "polls":      PollsModule.load();          break;
      case "activity":   ActivityModule.load();       break;
    }
  }

  // ── Socket ─────────────────────────────
  function setupSocket() {
    socket.on("connect", () => {
      setConnectionStatus(true);
      socket.emit("get_stats");
    });

    socket.on("disconnect", () => setConnectionStatus(false));

    socket.on("stats_update", data => {
      updateStatCards(data);
      updateLastTime();
      if (currentPage === "home") updateTicketsBadge(data);
    });
  }

  function setConnectionStatus(online) {
    const dot  = document.querySelector(".status-dot");
    const text = document.querySelector(".connection-status span:last-child");
    dot.style.background = online ? "var(--accent-green)" : "var(--accent-red)";
    text.textContent = online ? "Подключено" : "Отключено";
  }

  function updateLastTime() {
    document.getElementById("last-update").textContent =
      "Обновлено: " + new Date().toLocaleTimeString("ru-RU", {
        hour: "2-digit", minute: "2-digit"
      });
  }

  function updateTicketsBadge(data) {
    const badge = document.getElementById("tickets-badge");
    if (badge & data.tickets) {
      badge.textContent = data.tickets.open || 0;
    }
  }

  // ── Мобильное меню ─────────────────────
  function setupMobileMenu() {
    document.getElementById("menu-toggle").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });
  }

  // ── Главная страница ───────────────────
  async function loadHome() {
    await loadStats();
    await loadCharts();
    await loadRecentPunishments();
  }

  async function loadStats() {
    try {
      const res  = await fetch("/api/stats");
      const data = await res.json();
      updateStatCards(data);
    } catch (err) {
      showToast("Ошибка загрузки статистики", "error");
    }
  }

  function updateStatCards(data) {
    if (data.messages !== undefined)
      animateNumber("stat-messages", data.messages);

    if (data.tickets) {
      animateNumber("stat-tickets", data.tickets.open);
      const badge = document.getElementById("tickets-badge");
      if (badge) badge.textContent = data.tickets.open;
    }

    if (data.punishments !== undefined) {
      const val = typeof data.punishments === "object"
        ? data.punishments.total
        : data.punishments;
      animateNumber("stat-punishments", val);
    }

    if (data.polls !== undefined) {
      const val = typeof data.polls === "object"
        ? data.polls.active
        : data.polls;
      animateNumber("stat-polls", val);
    }
  }

  //