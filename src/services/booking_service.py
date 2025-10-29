"""
Сервис для работы с бронированием
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional

from ..database.database import Database
from ..utils.time_utils import (
    get_today, get_date_str, parse_date,
    get_working_hours, generate_time_slots
)


class BookingService:
    """Сервис управления бронированием"""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def get_available_slots(self, master_id: int, date_str: str, 
                                 service_duration: int) -> List[str]:
        """
        Получить список доступных временных слотов для мастера на дату
        """
        selected_date = parse_date(date_str)
        
        # Получаем мастера
        master = await self.db.get_master(master_id)
        if not master:
            return []
        
        # Получаем рабочие часы
        start_time, end_time = get_working_hours(selected_date, master['working_hours'])
        if not start_time:
            return []
        
        # Генерируем все возможные слоты
        all_slots = generate_time_slots(start_time, end_time, 60)
        
        # Получаем занятые слоты
        bookings = await self.db.get_bookings_by_date(date_str, master_id)
        blocked_slots = await self.db.get_blocked_slots(master_id, date_str)
        
        occupied = set()
        for booking in bookings:
            occupied.add(booking['time'])
        for slot in blocked_slots:
            occupied.add(slot['time'])
        
        # Фильтруем доступные слоты
        available = [slot for slot in all_slots if slot not in occupied]
        
        # Если это сегодня, фильтруем прошедшее время
        if selected_date == get_today():
            now = datetime.now()
            current_time = now.strftime("%H:%M")
            available = [slot for slot in available if slot > current_time]
        
        return available
    
    async def find_next_available_slot(self, service_id: int, 
                                      master_id: Optional[int] = None,
                                      days_ahead: int = 30) -> Optional[Dict]:
        """
        Найти ближайший доступный слот для услуги
        """
        service = await self.db.get_service(service_id)
        if not service:
            return None
        
        # Если мастер не указан, берем первого
        if not master_id:
            masters = await self.db.get_all_masters()
            if not masters:
                return None
            master_id = masters[0]['id']
        
        # Ищем доступный слот в ближайшие дни
        today = get_today()
        
        for i in range(days_ahead):
            check_date = today + timedelta(days=i)
            date_str = get_date_str(check_date)
            
            slots = await self.get_available_slots(master_id, date_str, service['duration'])
            
            if slots:
                return {
                    'date': date_str,
                    'time': slots[0],
                    'master_id': master_id
                }
        
        return None
    
    async def validate_booking(self, user_id: int, service_id: int, 
                              master_id: int, date_str: str, time_str: str) -> tuple[bool, str]:
        """
        Валидация записи
        Возвращает (valid, error_message)
        """
        # Проверяем существование услуги
        service = await self.db.get_service(service_id)
        if not service:
            return False, "Услуга не найдена"
        
        # Проверяем существование мастера
        master = await self.db.get_master(master_id)
        if not master:
            return False, "Мастер не найден"
        
        # Проверяем дату (не в прошлом)
        try:
            selected_date = parse_date(date_str)
            if selected_date < get_today():
                return False, "Нельзя записаться на прошедшую дату"
        except:
            return False, "Неверный формат даты"
        
        # Проверяем доступность слота
        is_available = await self.db.is_slot_available(
            master_id, date_str, time_str, service['duration']
        )
        
        if not is_available:
            return False, "Это время уже занято"
        
        # Проверяем рабочие часы мастера
        start_time, end_time = get_working_hours(selected_date, master['working_hours'])
        if not start_time:
            return False, "Мастер не работает в этот день"
        
        return True, ""
    
    async def get_upcoming_bookings(self, days_ahead: int = 1) -> List[Dict]:
        """
        Получить все предстоящие записи на N дней вперед
        Для системы напоминаний
        """
        today = get_today()
        bookings = []
        
        for i in range(days_ahead + 1):
            check_date = today + timedelta(days=i)
            date_str = get_date_str(check_date)
            
            day_bookings = await self.db.get_bookings_by_date(date_str)
            
            # Фильтруем только подтвержденные записи
            confirmed = [
                b for b in day_bookings 
                if b['status'] in ['confirmed', 'pending']
            ]
            
            bookings.extend(confirmed)
        
        return bookings
    
    async def get_bookings_for_reminders(self, reminder_time: datetime) -> List[Dict]:
        """
        Получить записи, для которых нужно отправить напоминание
        """
        # Получаем записи на завтра для напоминания "за день"
        tomorrow = get_today() + timedelta(days=1)
        tomorrow_str = get_date_str(tomorrow)
        
        bookings_tomorrow = await self.db.get_bookings_by_date(tomorrow_str)
        
        # Получаем записи на сегодня для напоминания "за час"
        today_str = get_date_str(get_today())
        bookings_today = await self.db.get_bookings_by_date(today_str)
        
        return {
            'tomorrow': [b for b in bookings_tomorrow if b['status'] in ['confirmed', 'pending']],
            'today': [b for b in bookings_today if b['status'] in ['confirmed', 'pending']]
        }

