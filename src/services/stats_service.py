"""
Сервис статистики
"""

from datetime import datetime, timedelta
from typing import Dict, List

from ..database.database import Database
from ..utils.time_utils import get_today, get_date_str


class StatsService:
    """Сервис для аналитики и статистики"""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def get_daily_stats(self, date_str: str = None) -> Dict:
        """
        Получить статистику за день
        """
        if not date_str:
            date_str = get_date_str(get_today())
        
        bookings = await self.db.get_bookings_by_date(date_str)
        
        # Фильтруем неотмененные
        active = [b for b in bookings if b['status'] != 'cancelled']
        completed = [b for b in bookings if b['status'] == 'completed']
        
        revenue = sum(b['price'] for b in completed)
        
        return {
            'date': date_str,
            'total_bookings': len(active),
            'completed': len(completed),
            'revenue': revenue,
            'bookings': active
        }
    
    async def get_weekly_stats(self) -> Dict:
        """
        Получить статистику за неделю
        """
        today = get_today()
        stats_by_day = []
        
        total_bookings = 0
        total_revenue = 0
        
        for i in range(7):
            day = today + timedelta(days=i)
            day_str = get_date_str(day)
            day_stats = await self.get_daily_stats(day_str)
            
            stats_by_day.append(day_stats)
            total_bookings += day_stats['total_bookings']
            total_revenue += day_stats['revenue']
        
        return {
            'period': 'week',
            'total_bookings': total_bookings,
            'total_revenue': total_revenue,
            'daily_stats': stats_by_day
        }
    
    async def get_monthly_stats(self) -> Dict:
        """
        Получить статистику за текущий месяц
        """
        today = get_today()
        month_start = today.replace(day=1)
        
        start_str = get_date_str(month_start)
        end_str = get_date_str(today)
        
        stats = await self.db.get_stats(start_str, end_str)
        
        return {
            'period': 'month',
            'start_date': start_str,
            'end_date': end_str,
            'total_bookings': stats.get('total', 0),
            'revenue': stats.get('revenue', 0),
            'top_services': stats.get('top_services', []),
            'total_clients': stats.get('total_clients', 0)
        }
    
    async def get_popular_services(self, limit: int = 5) -> List[Dict]:
        """
        Получить самые популярные услуги
        """
        stats = await self.db.get_stats()
        return stats.get('top_services', [])[:limit]
    
    async def get_client_statistics(self, user_id: int) -> Dict:
        """
        Получить статистику по клиенту
        """
        user = await self.db.get_user(user_id)
        if not user:
            return {}
        
        # Все записи клиента
        all_bookings = await self.db.get_user_bookings(user_id)
        completed = [b for b in all_bookings if b['status'] == 'completed']
        
        # Общая потраченная сумма
        total_spent = sum(b['price'] for b in completed)
        
        # Любимая услуга
        service_counts = {}
        for booking in completed:
            service_name = booking['service_name']
            service_counts[service_name] = service_counts.get(service_name, 0) + 1
        
        favorite_service = None
        if service_counts:
            favorite_service = max(service_counts.items(), key=lambda x: x[1])
        
        return {
            'user_id': user_id,
            'first_name': user['first_name'],
            'total_visits': len(completed),
            'total_spent': total_spent,
            'loyalty_progress': user['loyalty_visits'],
            'favorite_service': favorite_service[0] if favorite_service else None,
            'favorite_service_count': favorite_service[1] if favorite_service else 0
        }
    
    async def get_master_workload(self, master_id: int, days: int = 7) -> Dict:
        """
        Получить загруженность мастера
        """
        master = await self.db.get_master(master_id)
        if not master:
            return {}
        
        today = get_today()
        workload = []
        
        total_bookings = 0
        
        for i in range(days):
            day = today + timedelta(days=i)
            day_str = get_date_str(day)
            
            bookings = await self.db.get_bookings_by_date(day_str, master_id)
            active = [b for b in bookings if b['status'] != 'cancelled']
            
            workload.append({
                'date': day_str,
                'bookings': len(active)
            })
            
            total_bookings += len(active)
        
        return {
            'master_id': master_id,
            'master_name': master['name'],
            'period_days': days,
            'total_bookings': total_bookings,
            'daily_workload': workload,
            'avg_bookings_per_day': total_bookings / days if days > 0 else 0
        }
    
    async def get_revenue_forecast(self, days: int = 7) -> Dict:
        """
        Прогноз выручки на основе подтвержденных записей
        """
        today = get_today()
        forecast = []
        
        total_forecast = 0
        
        for i in range(days):
            day = today + timedelta(days=i)
            day_str = get_date_str(day)
            
            bookings = await self.db.get_bookings_by_date(day_str)
            confirmed = [b for b in bookings if b['status'] in ['confirmed', 'pending']]
            
            day_revenue = sum(b['price'] for b in confirmed)
            
            forecast.append({
                'date': day_str,
                'expected_revenue': day_revenue,
                'bookings_count': len(confirmed)
            })
            
            total_forecast += day_revenue
        
        return {
            'period_days': days,
            'total_forecast': total_forecast,
            'daily_forecast': forecast
        }

