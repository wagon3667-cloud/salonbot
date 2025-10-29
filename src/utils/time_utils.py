"""
Утилиты для работы с датами и временем
"""

from datetime import datetime, timedelta, date
from typing import List, Tuple
import json


# Названия месяцев на русском
MONTH_NAMES = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря"
}

MONTH_NAMES_FULL = {
    1: "Январь", 2: "Февраль", 3: "Март", 4: "Апрель",
    5: "Май", 6: "Июнь", 7: "Июль", 8: "Август",
    9: "Сентябрь", 10: "Октябрь", 11: "Ноябрь", 12: "Декабрь"
}

# Названия дней недели на русском
WEEKDAY_NAMES = {
    0: "Понедельник", 1: "Вторник", 2: "Среда", 3: "Четверг",
    4: "Пятница", 5: "Суббота", 6: "Воскресенье"
}

WEEKDAY_SHORT = {
    0: "Пн", 1: "Вт", 2: "Ср", 3: "Чт",
    4: "Пт", 5: "Сб", 6: "Вс"
}

# Сопоставление дней недели с ключами в JSON
WEEKDAY_TO_KEY = {
    0: "mon", 1: "tue", 2: "wed", 3: "thu",
    4: "fri", 5: "sat", 6: "sun"
}


def get_today() -> date:
    """Получить сегодняшнюю дату"""
    return date.today()


def get_date_str(dt: date) -> str:
    """Преобразовать дату в строку YYYY-MM-DD"""
    return dt.strftime("%Y-%m-%d")


def parse_date(date_str: str) -> date:
    """Преобразовать строку YYYY-MM-DD в дату"""
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def format_date_russian(dt: date) -> str:
    """Форматировать дату по-русски: 15 февраля 2025, Суббота"""
    day = dt.day
    month = MONTH_NAMES[dt.month]
    year = dt.year
    weekday = WEEKDAY_NAMES[dt.weekday()]
    return f"{day} {month} {year}, {weekday}"


def format_date_short(dt: date) -> str:
    """Форматировать дату кратко: 15 фев"""
    day = dt.day
    month = MONTH_NAMES[dt.month][:3]
    return f"{day} {month}"


def get_calendar_dates(year: int, month: int) -> List[List[date]]:
    """
    Получить календарь на месяц в виде списка недель
    Каждая неделя - список из 7 дат (или None для пустых ячеек)
    """
    # Первый день месяца
    first_day = date(year, month, 1)
    
    # Последний день месяца
    if month == 12:
        last_day = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = date(year, month + 1, 1) - timedelta(days=1)
    
    # Создаем календарь
    calendar = []
    current_week = []
    
    # Заполняем пустые дни до начала месяца
    weekday_offset = first_day.weekday()
    for _ in range(weekday_offset):
        current_week.append(None)
    
    # Заполняем дни месяца
    current_date = first_day
    while current_date <= last_day:
        current_week.append(current_date)
        
        if len(current_week) == 7:
            calendar.append(current_week)
            current_week = []
            
        current_date += timedelta(days=1)
    
    # Заполняем оставшиеся пустые дни
    if current_week:
        while len(current_week) < 7:
            current_week.append(None)
        calendar.append(current_week)
    
    return calendar


def generate_time_slots(start_time: str, end_time: str, interval: int = 60) -> List[str]:
    """
    Генерация временных слотов
    start_time, end_time в формате HH:MM
    interval - интервал в минутах
    """
    slots = []
    
    start_hour, start_minute = map(int, start_time.split(":"))
    end_hour, end_minute = map(int, end_time.split(":"))
    
    start_dt = datetime(2000, 1, 1, start_hour, start_minute)
    end_dt = datetime(2000, 1, 1, end_hour, end_minute)
    
    current = start_dt
    while current < end_dt:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=interval)
    
    return slots


def is_working_day(dt: date, working_hours: str) -> bool:
    """
    Проверить, рабочий ли день
    working_hours - JSON строка с расписанием
    """
    try:
        schedule = json.loads(working_hours)
        weekday_key = WEEKDAY_TO_KEY[dt.weekday()]
        hours = schedule.get(weekday_key, "closed")
        return hours != "closed"
    except:
        return False


def get_working_hours(dt: date, working_hours: str) -> Tuple[str, str]:
    """
    Получить рабочие часы на дату
    Возвращает (start_time, end_time) или (None, None)
    """
    try:
        schedule = json.loads(working_hours)
        weekday_key = WEEKDAY_TO_KEY[dt.weekday()]
        hours = schedule.get(weekday_key, "closed")
        
        if hours == "closed":
            return None, None
            
        start, end = hours.split("-")
        return start.strip(), end.strip()
    except:
        return None, None


def is_time_passed(date_str: str, time_str: str) -> bool:
    """
    Проверить, прошло ли указанное время
    """
    try:
        dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        return datetime.now() > dt
    except:
        return False


def get_next_days(days: int = 30) -> List[date]:
    """Получить список следующих дней"""
    today = get_today()
    return [today + timedelta(days=i) for i in range(days)]


def format_time_slot(time_str: str) -> str:
    """Форматировать время для отображения"""
    return time_str


def get_weekday_name(dt: date) -> str:
    """Получить название дня недели"""
    return WEEKDAY_NAMES[dt.weekday()]


def add_minutes_to_time(time_str: str, minutes: int) -> str:
    """
    Добавить минуты к времени
    time_str в формате HH:MM
    """
    hour, minute = map(int, time_str.split(":"))
    dt = datetime(2000, 1, 1, hour, minute)
    dt += timedelta(minutes=minutes)
    return dt.strftime("%H:%M")

