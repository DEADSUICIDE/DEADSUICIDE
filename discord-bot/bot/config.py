import os
from dotenv import load_dotenv
from dataclasses import dataclass, field
from typing import Optional

load_dotenv()

# ─────────────────────────────────────────
# Цвета для Embed
# ─────────────────────────────────────────
class Colors:
    SUCCESS   = 0x57F287   # Зелёный
    ERROR     = 0xED4245   # Красный
    WARNING   = 0xFEE75C   # Жёлтый
    INFO      = 0x5865F2   # Синий (Discord)
    MODERATION= 0xEB459E   # Розовый
    TICKET    = 0x5865F2   # Синий
    LOG       = 0x99AAB5   # Серый
    POLL      = 0xF1C40F   # Золотой
    ACTIVITY  = 0x2ECC71   # Изумрудный

# ─────────────────────────────────────────
# Эмодзи
# ─────────────────────────────────────────
class Emojis:
    SUCCESS   = "✅"
    ERROR     = "❌"
    WARNING   = "⚠️"
    INFO      = "ℹ️"
    TICKET    = "🎫"
    LOCK      = "🔒"
    UNLOCK    = "🔓"
    BAN       = "🔨"
    KICK      = "👢"
    MUTE      = "🔇"
    UNMUTE    = "🔊"
    WARN      = "⚠️"
    LOG       = "📋"
    POLL      = "📊"
    ACTIVITY  = "📈"
    CROWN     = "👑"
    STAR      = "⭐️"
    CLOCK     = "🕐"
    TRASH     = "🗑️"
    PENCIL    = "✏️"

# ─────────────────────────────────────────
# Конфигурация бота
# ─────────────────────────────────────────
@dataclass
class BotConfig:
    # Основные настройки
    token: str = field(default_factory=lambda: os.getenv("TOKEN", ""))
    client_id: str = field(default_factory=lambda: os.getenv("CLIENT_ID", ""))
    guild_id: int = field(default_factory=lambda: int(os.getenv("GUILD_ID", 0)))
    prefix: str = "!"

    # Каналы
    log_channel_id: int = field(
        default_factory=lambda: int(os.getenv("LOG_CHANNEL_ID", 0))
    )
    ticket_category_id: int = field(
        default_factory=lambda: int(os.getenv("TICKET_CATEGORY_ID", 0))
    )
    welcome_channel_id: int = field(
        default_factory=lambda: int(os.getenv("WELCOME_CHANNEL_ID", 0))
    )

    # Роли
    mute_role_id: int = field(
        default_factory=lambda: int(os.getenv("MUTE_ROLE_ID", 0))
    )
    admin_role_id: int = field(
        default_factory=lambda: int(os.getenv("ADMIN_ROLE_ID", 0))
    )
    mod_role_id: int = field(
        default_factory=lambda: int(os.getenv("MOD_ROLE_ID", 0))
    )

    # База данных
    db_path: str = field(
        default_factory=lambda: os.getenv("DB_PATH", "./bot.db")
    )

    # Лимиты
    max_warns_before_ban: int = 5
    max_warns_before_mute: int = 3
    default_mute_duration: int = 60       # минут
    max_poll_options: int = 10
    ticket_close_delay: int = 5           # секунд
    activity_update_interval: int = 60    # секунд

    # Антиспам
    spam_message_limit: int = 5
    spam_time_window: int = 5             # секунд
    spam_mute_duration: int = 10          # минут
    def validate(self) -> list[str]:
        """Проверяет конфигурацию и возвращает список ошибок"""
        errors = []
        if not self.token:
            errors.append("TOKEN не задан в .env")
        if not self.guild_id:
            errors.append("GUILD_ID не задан в .env")
        if not self.log_channel_id:
            errors.append("LOG_CHANNEL_ID не задан в .env")
        return errors

# ─────────────────────────────────────────
# Конфигурация тикетов
# ─────────────────────────────────────────
@dataclass
class TicketConfig:
    # Сообщение при открытии тикета
    open_message: str = (
        "👋 Привет! Опишите вашу проблему, "
        "и модератор скоро вам поможет."
    )

    # Причины тикетов
    reasons: list = field(default_factory=lambda: [
        "❓ Общий вопрос",
        "🛡️ Жалоба на пользователя",
        "🐛 Сообщить об ошибке",
        "💡 Предложение",
        "💰 Покупка / Оплата",
        "🔧 Техническая проблема",
    ])

    # Максимум открытых тикетов на пользователя
    max_per_user: int = 1

    # Логировать ли закрытие
    log_on_close: bool = True

    # Сохранять ли историю
    save_transcript: bool = True

# ─────────────────────────────────────────
# Конфигурация логирования
# ─────────────────────────────────────────
@dataclass
class LogConfig:
    # Что логировать
    log_messages: bool = True
    log_joins: bool = True
    log_leaves: bool = True
    log_bans: bool = True
    log_kicks: bool = True
    log_mutes: bool = True
    log_warns: bool = True
    log_channel_updates: bool = True
    log_role_updates: bool = True
    log_voice: bool = True

    # Формат времени
    time_format: str = "%d.%m.%Y %H:%M:%S"

# ─────────────────────────────────────────
# Конфигурация активности
# ─────────────────────────────────────────
@dataclass
class ActivityConfig:
    # Очки за действия
    points_per_message: int = 1
    points_per_voice_minute: int = 2
    points_per_reaction: int = 0

    # Игнорируемые каналы (ID)
    ignored_channels: list = field(default_factory=list)

    # Игнорируемые роли (ID)
    ignored_roles: list = field(default_factory=list)

    # Топ размер
    leaderboard_size: int = 10

# ─────────────────────────────────────────
# Главный конфиг (синглтон)
# ─────────────────────────────────────────
class Config:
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

        self.bot      = BotConfig()
        self.tickets  = TicketConfig()
        self.logging  = LogConfig()
        self.activity = ActivityConfig()
        self.colors   = Colors()
        self.emojis   = Emojis()

        # Проверяем конфиг
        errors = self.bot.validate()
        if errors:
            print("⚠️  Предупреждения конфигурации:")
            for err in errors:
                print(f"   • {err}")

    def reload(self):
        """Перезагружает конфигурацию из .env"""
        load_dotenv(override=True)
        self._initialized = False
        self.__init__()
        print("✅ Конфигурация перезагружена")

# Глобальный экземпляр
config = Config()
