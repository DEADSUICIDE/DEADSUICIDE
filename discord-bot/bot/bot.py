import discord
from discord.ext import commands, tasks
import asyncio
import os
from config import config
from database import db

# ─────────────────────────────────────────
# Инициализация бота
# ─────────────────────────────────────────
intents = discord.Intents.all()

bot = commands.Bot(
    command_prefix=config.bot.prefix,
    intents=intents,
    help_command=None
)

# ─────────────────────────────────────────
# События
# ─────────────────────────────────────────
@bot.event
async def on_ready():
    await db.connect()

    # Синхронизируем slash-команды
    try:
        synced = await bot.tree.sync()
        print(f"✅ Синхронизировано {len(synced)} команд")
    except Exception as e:
        print(f"❌ Ошибка синхронизации: {e}")

    # Загружаем коги
    cogs = ["cogs.tickets", "cogs.logging", "cogs.moderation",
            "cogs.polls", "cogs.activity"]
    for cog in cogs:
        try:
            await bot.load_extension(cog)
            print(f"✅ Загружен: {cog}")
        except Exception as e:
            print(f"❌ Ошибка загрузки {cog}: {e}")

    # Статус бота
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name=f"{config.bot.prefix}help | {len(bot.guilds)} серверов"
        )
    )

    print(f"\n🤖 Бот запущен: {bot.user}")
    print(f"📊 Серверов: {len(bot.guilds)}")
    print(f"👥 Пользователей: {sum(g.member_count for g in bot.guilds)}")

@bot.event
async def on_disconnect():
    await db.disconnect()

# ─────────────────────────────────────────
# Запуск
# ─────────────────────────────────────────
async def main():
    async with bot:
        await bot.start(config.bot.token)

if __name__ == "__main__":
    asyncio.run(main())
