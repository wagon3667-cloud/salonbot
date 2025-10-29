"""
Главный файл запуска Telegram бота для салона красоты
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from src.database.database import Database
from src.utils.config import config
from src.services.reminder_service import ReminderService

# Импортируем роутеры
from src.handlers import start, booking, loyalty, admin

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)

logger = logging.getLogger(__name__)


async def on_startup(bot: Bot, db: Database):
    """Действия при запуске бота"""
    print("\n" + "="*50)
    print("🚀 Запуск бота для салона красоты")
    print("="*50 + "\n")
    
    # Инициализация базы данных
    print("📊 Инициализация базы данных...")
    await db.init_db()
    await db.init_test_data()
    print("✅ База данных готова\n")
    
    # Информация о боте
    bot_info = await bot.get_me()
    print(f"🤖 Бот: @{bot_info.username}")
    print(f"💅 Салон: {config.SALON_NAME}")
    print(f"📍 Адрес: {config.SALON_ADDRESS}")
    print(f"📞 Телефон: {config.SALON_PHONE}\n")
    
    # Информация об админах
    admin_ids = config.get_admin_ids()
    if admin_ids:
        print(f"👨‍💼 Администраторы: {', '.join(map(str, admin_ids))}")
    else:
        print("⚠️  Администраторы не настроены!")
        print("   Отправьте /start боту и добавьте ваш user_id в .env файл\n")
    
    print("="*50)
    print("✅ Бот успешно запущен и готов к работе!")
    print("="*50 + "\n")


async def on_shutdown(bot: Bot, reminder_service: ReminderService):
    """Действия при остановке бота"""
    print("\n⏹ Остановка бота...")
    
    # Останавливаем планировщик
    reminder_service.stop()
    
    await bot.session.close()
    print("👋 Бот остановлен\n")


async def main():
    """Главная функция"""
    
    # Проверка конфигурации
    if not config.validate():
        print("\n❌ Ошибка конфигурации! Проверьте .env файл")
        print("   Скопируйте .env.example в .env и заполните BOT_TOKEN\n")
        return
    
    # Создаем бота
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создаем диспетчер с хранилищем состояний
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Создаем базу данных
    db = Database(config.DATABASE_PATH)
    
    # Регистрируем middleware для передачи db в handlers
    @dp.update.middleware()
    async def db_middleware(handler, event, data):
        data['db'] = db
        return await handler(event, data)
    
    # Подключаем роутеры
    dp.include_router(start.router)
    dp.include_router(booking.router)
    dp.include_router(loyalty.router)
    dp.include_router(admin.router)
    
    # Запускаем бота
    await on_startup(bot, db)
    
    # Создаем и запускаем сервис напоминаний
    reminder_service = ReminderService(bot, db)
    reminder_service.start()
    
    try:
        # Запускаем polling
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )
    except KeyboardInterrupt:
        print("\n⚠️  Получен сигнал остановки...")
    finally:
        await on_shutdown(bot, reminder_service)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 До свидания!")

