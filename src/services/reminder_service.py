"""
Сервис напоминаний с использованием APScheduler
"""

import asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from aiogram import Bot

from ..database.database import Database
from ..utils.config import config
from ..utils.time_utils import get_today, get_date_str, parse_date
from .notification_service import NotificationService


class ReminderService:
    """Сервис автоматических напоминаний"""
    
    def __init__(self, bot: Bot, db: Database):
        self.bot = bot
        self.db = db
        self.notification_service = NotificationService(bot, db)
        self.scheduler = AsyncIOScheduler()
    
    def start(self):
        """Запустить планировщик напоминаний"""
        # Напоминания за день до визита (в 19:00)
        reminder_time = config.REMINDER_DAY_BEFORE.split(":")
        hour = int(reminder_time[0])
        minute = int(reminder_time[1])
        
        self.scheduler.add_job(
            self.send_day_before_reminders,
            CronTrigger(hour=hour, minute=minute),
            id='day_before_reminders',
            replace_existing=True
        )
        
        # Напоминания за час до визита (каждые 10 минут проверяем)
        self.scheduler.add_job(
            self.send_hour_before_reminders,
            'interval',
            minutes=10,
            id='hour_before_reminders',
            replace_existing=True
        )
        
        self.scheduler.start()
        print("✅ Планировщик напоминаний запущен")
    
    def stop(self):
        """Остановить планировщик"""
        self.scheduler.shutdown()
        print("⏹ Планировщик напоминаний остановлен")
    
    async def send_day_before_reminders(self):
        """
        Отправить напоминания за день до визита
        Запускается в 19:00
        """
        print(f"📅 [{datetime.now().strftime('%H:%M:%S')}] Проверка напоминаний за день...")
        
        # Получаем записи на завтра
        tomorrow = get_today() + timedelta(days=1)
        tomorrow_str = get_date_str(tomorrow)
        
        bookings = await self.db.get_bookings_by_date(tomorrow_str)
        
        # Фильтруем только подтвержденные
        confirmed = [b for b in bookings if b['status'] in ['confirmed', 'pending']]
        
        sent_count = 0
        for booking in confirmed:
            try:
                await self.notification_service.send_reminder_day_before(booking)
                sent_count += 1
                await asyncio.sleep(0.5)  # Небольшая задержка между сообщениями
            except Exception as e:
                print(f"❌ Ошибка отправки напоминания для booking {booking['id']}: {e}")
        
        print(f"✅ Отправлено {sent_count} напоминаний за день до визита")
    
    async def send_hour_before_reminders(self):
        """
        Отправить напоминания за час до визита
        Запускается каждые 10 минут
        """
        now = datetime.now()
        
        # Время через час
        in_one_hour = now + timedelta(hours=1)
        target_time = in_one_hour.strftime("%H:%M")
        
        # Диапазон времени (±10 минут для учета интервала проверки)
        time_range_start = (now + timedelta(minutes=50)).strftime("%H:%M")
        time_range_end = (now + timedelta(minutes=70)).strftime("%H:%M")
        
        # Получаем записи на сегодня
        today_str = get_date_str(get_today())
        bookings = await self.db.get_bookings_by_date(today_str)
        
        # Фильтруем подходящие записи
        to_remind = []
        for booking in bookings:
            if booking['status'] not in ['confirmed', 'pending']:
                continue
            
            booking_time = booking['time']
            
            # Проверяем, попадает ли время в диапазон
            if time_range_start <= booking_time <= time_range_end:
                to_remind.append(booking)
        
        if to_remind:
            print(f"⏰ [{now.strftime('%H:%M:%S')}] Отправка напоминаний за час: {len(to_remind)} записей")
        
        sent_count = 0
        for booking in to_remind:
            try:
                await self.notification_service.send_reminder_hour_before(booking)
                sent_count += 1
                await asyncio.sleep(0.5)
            except Exception as e:
                print(f"❌ Ошибка отправки напоминания для booking {booking['id']}: {e}")
        
        if sent_count > 0:
            print(f"✅ Отправлено {sent_count} напоминаний за час до визита")
    
    async def test_reminders(self):
        """
        Тестовая отправка напоминаний (для проверки)
        """
        print("🧪 Тестирование системы напоминаний...")
        
        # Получаем ближайшие записи
        today_str = get_date_str(get_today())
        tomorrow_str = get_date_str(get_today() + timedelta(days=1))
        
        today_bookings = await self.db.get_bookings_by_date(today_str)
        tomorrow_bookings = await self.db.get_bookings_by_date(tomorrow_str)
        
        all_bookings = today_bookings + tomorrow_bookings
        confirmed = [b for b in all_bookings if b['status'] in ['confirmed', 'pending']]
        
        if not confirmed:
            print("ℹ️ Нет подтвержденных записей для теста")
            return
        
        # Берем первую запись для теста
        test_booking = confirmed[0]
        
        print(f"📧 Тестовая отправка напоминания для booking #{test_booking['id']}")
        
        try:
            await self.notification_service.send_reminder_day_before(test_booking)
            print("✅ Тестовое напоминание отправлено")
        except Exception as e:
            print(f"❌ Ошибка тестовой отправки: {e}")

