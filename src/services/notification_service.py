"""
Сервис уведомлений
"""

from datetime import datetime, timedelta
from typing import List, Dict
from aiogram import Bot

from ..database.database import Database
from ..utils.config import config
from ..utils.time_utils import format_date_short, parse_date


class NotificationService:
    """Сервис отправки уведомлений"""
    
    def __init__(self, bot: Bot, db: Database):
        self.bot = bot
        self.db = db
    
    async def send_reminder_day_before(self, booking: Dict):
        """
        Отправить напоминание за день до визита
        """
        try:
            selected_date = parse_date(booking['date'])
            
            text = f"""⏰ Напоминание о записи

Завтра в {booking['time']} у вас запись:

💅 {booking['service_name']}
👩‍💼 Мастер: {booking['master_name']}
📍 {config.SALON_ADDRESS}

Ждем вас! 💅"""
            
            await self.bot.send_message(booking['user_id'], text)
            return True
        except Exception as e:
            print(f"❌ Ошибка отправки напоминания: {e}")
            return False
    
    async def send_reminder_hour_before(self, booking: Dict):
        """
        Отправить напоминание за час до визита
        """
        try:
            text = f"""⏰ Через час у вас запись!

🕐 {booking['time']} - {booking['service_name']}
👩‍💼 {booking['master_name']}
📍 {config.SALON_ADDRESS}

Ждем вас! 💅"""
            
            await self.bot.send_message(booking['user_id'], text)
            return True
        except Exception as e:
            print(f"❌ Ошибка отправки напоминания: {e}")
            return False
    
    async def send_booking_confirmation(self, booking_id: int):
        """
        Отправить подтверждение записи
        """
        try:
            booking = await self.db.get_booking(booking_id)
            if not booking:
                return False
            
            selected_date = parse_date(booking['date'])
            
            text = f"""✅ Ваша запись подтверждена!

💅 Услуга: {booking['service_name']}
👩‍💼 Мастер: {booking['master_name']}
📅 {format_date_short(selected_date)}
🕐 {booking['time']}

📍 {config.SALON_ADDRESS}
📞 {config.SALON_PHONE}

Ждем вас!"""
            
            await self.bot.send_message(booking['user_id'], text)
            return True
        except Exception as e:
            print(f"❌ Ошибка отправки подтверждения: {e}")
            return False
    
    async def notify_admins_new_booking(self, booking_id: int):
        """
        Уведомить админов о новой записи
        """
        try:
            booking = await self.db.get_booking(booking_id)
            if not booking:
                return False
            
            selected_date = parse_date(booking['date'])
            
            text = f"""🔔 Новая запись!

👤 Клиент: {booking['first_name']}
📱 {booking['phone']}
💅 {booking['service_name']}
📅 {format_date_short(selected_date)}, {booking['time']}
👩‍💼 Мастер: {booking['master_name']}"""
            
            admin_ids = config.get_admin_ids()
            sent = 0
            
            for admin_id in admin_ids:
                try:
                    await self.bot.send_message(admin_id, text)
                    sent += 1
                except:
                    pass
            
            return sent > 0
        except Exception as e:
            print(f"❌ Ошибка уведомления админов: {e}")
            return False
    
    async def notify_admins_booking_cancelled(self, booking_id: int):
        """
        Уведомить админов об отмене записи
        """
        try:
            booking = await self.db.get_booking(booking_id)
            if not booking:
                return False
            
            selected_date = parse_date(booking['date'])
            
            text = f"""⚠️ Клиент отменил запись

👤 {booking['first_name']}
💅 {booking['service_name']}
📅 {format_date_short(selected_date)}, {booking['time']}
👩‍💼 Мастер: {booking['master_name']}

Слот освобожден."""
            
            admin_ids = config.get_admin_ids()
            sent = 0
            
            for admin_id in admin_ids:
                try:
                    await self.bot.send_message(admin_id, text)
                    sent += 1
                except:
                    pass
            
            return sent > 0
        except Exception as e:
            print(f"❌ Ошибка уведомления админов: {e}")
            return False
    
    async def send_loyalty_bonus_notification(self, user_id: int):
        """
        Уведомить о получении бонуса по программе лояльности
        """
        try:
            text = f"""🎉 Поздравляем!

Вы заработали БОНУС в программе лояльности!

🎁 Ваш следующий визит на услугу до 3000₽ - БЕСПЛАТНО!

Бонус активируется автоматически при следующей записи."""
            
            await self.bot.send_message(user_id, text)
            return True
        except Exception as e:
            print(f"❌ Ошибка отправки уведомления о бонусе: {e}")
            return False

