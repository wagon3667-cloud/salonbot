"""
Конфигурация бота из переменных окружения
"""

import os
from typing import List
from dotenv import load_dotenv

# Загружаем переменные окружения из .env
load_dotenv()


class Config:
    """Класс конфигурации бота"""
    
    # Telegram Bot Token
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    
    # База данных
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "salon.db")
    
    # Настройки салона
    SALON_NAME: str = os.getenv("SALON_NAME", "Салон Красоты")
    SALON_ADDRESS: str = os.getenv("SALON_ADDRESS", "ул. Примерная, д. 1")
    SALON_PHONE: str = os.getenv("SALON_PHONE", "+7 (495) 123-45-67")
    SALON_WORKING_HOURS: str = os.getenv("SALON_WORKING_HOURS", "Пн-Пт: 10:00-20:00")
    
    # Администраторы
    @staticmethod
    def get_admin_ids() -> List[int]:
        """Получение списка ID администраторов"""
        admin_ids_str = os.getenv("ADMIN_IDS", "")
        if not admin_ids_str:
            return []
        try:
            return [int(id.strip()) for id in admin_ids_str.split(",") if id.strip()]
        except ValueError:
            return []
    
    # Программа лояльности
    LOYALTY_VISITS_FOR_BONUS: int = int(os.getenv("LOYALTY_VISITS_FOR_BONUS", "10"))
    
    # Напоминания
    REMINDER_DAY_BEFORE: str = os.getenv("REMINDER_DAY_BEFORE", "19:00")
    REMINDER_HOUR_BEFORE: int = int(os.getenv("REMINDER_HOUR_BEFORE", "1"))
    
    @classmethod
    def validate(cls) -> bool:
        """Проверка валидности конфигурации"""
        if not cls.BOT_TOKEN:
            print("❌ Ошибка: BOT_TOKEN не установлен в .env файле")
            return False
        return True


# Создаем глобальный экземпляр конфига
config = Config()

