"""
База данных для бота салона красоты
Использует aiosqlite для асинхронной работы с SQLite
"""

import aiosqlite
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        
    async def init_db(self):
        """Инициализация базы данных и создание таблиц"""
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    phone TEXT,
                    first_name TEXT,
                    is_admin BOOLEAN DEFAULT 0,
                    loyalty_visits INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица услуг
            await db.execute("""
                CREATE TABLE IF NOT EXISTS services (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    duration INTEGER NOT NULL,
                    price INTEGER NOT NULL,
                    description TEXT,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Таблица мастеров
            await db.execute("""
                CREATE TABLE IF NOT EXISTS masters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    specialization TEXT,
                    working_hours TEXT,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Таблица записей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    service_id INTEGER NOT NULL,
                    master_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (service_id) REFERENCES services (id),
                    FOREIGN KEY (master_id) REFERENCES masters (id)
                )
            """)
            
            # Таблица заблокированных слотов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS blocked_slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    master_id INTEGER NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    reason TEXT,
                    FOREIGN KEY (master_id) REFERENCES masters (id)
                )
            """)
            
            await db.commit()
            
    async def init_test_data(self):
        """Инициализация тестовых данных"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли уже данные
            cursor = await db.execute("SELECT COUNT(*) FROM services")
            count = await cursor.fetchone()
            
            if count[0] == 0:
                # Добавляем услуги
                services = [
                    ("Маникюр", 60, 1500, "Классический маникюр с покрытием"),
                    ("Педикюр", 90, 2000, "Аппаратный педикюр"),
                    ("Покрытие гель-лак", 120, 2500, "Покрытие гель-лак с дизайном"),
                    ("Наращивание ногтей", 180, 3500, "Наращивание гелем"),
                    ("Снятие покрытия", 30, 500, "Снятие гель-лака")
                ]
                
                await db.executemany(
                    "INSERT INTO services (name, duration, price, description) VALUES (?, ?, ?, ?)",
                    services
                )
                
                # Добавляем мастеров
                masters = [
                    ("Анна Петрова", "Маникюр, педикюр", json.dumps({
                        "mon": "10:00-19:00",
                        "tue": "10:00-19:00",
                        "wed": "10:00-19:00",
                        "thu": "10:00-19:00",
                        "fri": "10:00-19:00",
                        "sat": "11:00-18:00",
                        "sun": "closed"
                    })),
                    ("Мария Иванова", "Наращивание, дизайн", json.dumps({
                        "mon": "11:00-20:00",
                        "tue": "11:00-20:00",
                        "wed": "11:00-20:00",
                        "thu": "11:00-20:00",
                        "fri": "11:00-20:00",
                        "sat": "12:00-19:00",
                        "sun": "closed"
                    }))
                ]
                
                await db.executemany(
                    "INSERT INTO masters (name, specialization, working_hours) VALUES (?, ?, ?)",
                    masters
                )
                
                await db.commit()
                
    # ========== USERS ==========
    
    async def add_user(self, user_id: int, username: str = None, first_name: str = None):
        """Добавление нового пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
                (user_id, username, first_name)
            )
            await db.commit()
            
    async def get_user(self, user_id: int) -> Optional[Dict]:
        """Получение информации о пользователе"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
            
    async def update_user_phone(self, user_id: int, phone: str):
        """Обновление телефона пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET phone = ? WHERE user_id = ?",
                (phone, user_id)
            )
            await db.commit()
            
    async def is_admin(self, user_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT is_admin FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            return bool(row[0]) if row else False
            
    async def set_admin(self, user_id: int, is_admin: bool = True):
        """Установка прав администратора"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET is_admin = ? WHERE user_id = ?",
                (is_admin, user_id)
            )
            await db.commit()
            
    # ========== SERVICES ==========
    
    async def get_all_services(self) -> List[Dict]:
        """Получение всех активных услуг"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM services WHERE is_active = 1 ORDER BY price"
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def get_service(self, service_id: int) -> Optional[Dict]:
        """Получение услуги по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM services WHERE id = ?",
                (service_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
            
    # ========== MASTERS ==========
    
    async def get_all_masters(self) -> List[Dict]:
        """Получение всех активных мастеров"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM masters WHERE is_active = 1"
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def get_master(self, master_id: int) -> Optional[Dict]:
        """Получение мастера по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM masters WHERE id = ?",
                (master_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
            
    # ========== BOOKINGS ==========
    
    async def create_booking(self, user_id: int, service_id: int, master_id: int,
                            date: str, time: str, notes: str = None) -> int:
        """Создание новой записи"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """INSERT INTO bookings (user_id, service_id, master_id, date, time, notes)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, service_id, master_id, date, time, notes)
            )
            await db.commit()
            return cursor.lastrowid
            
    async def get_booking(self, booking_id: int) -> Optional[Dict]:
        """Получение записи по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """SELECT b.*, s.name as service_name, s.price, s.duration,
                          m.name as master_name, u.first_name, u.phone
                   FROM bookings b
                   JOIN services s ON b.service_id = s.id
                   JOIN masters m ON b.master_id = m.id
                   JOIN users u ON b.user_id = u.user_id
                   WHERE b.id = ?""",
                (booking_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
            
    async def get_user_bookings(self, user_id: int, status: str = None) -> List[Dict]:
        """Получение записей пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            if status:
                query = """SELECT b.*, s.name as service_name, s.price, s.duration,
                                  m.name as master_name
                           FROM bookings b
                           JOIN services s ON b.service_id = s.id
                           JOIN masters m ON b.master_id = m.id
                           WHERE b.user_id = ? AND b.status = ?
                           ORDER BY b.date DESC, b.time DESC"""
                cursor = await db.execute(query, (user_id, status))
            else:
                query = """SELECT b.*, s.name as service_name, s.price, s.duration,
                                  m.name as master_name
                           FROM bookings b
                           JOIN services s ON b.service_id = s.id
                           JOIN masters m ON b.master_id = m.id
                           WHERE b.user_id = ?
                           ORDER BY b.date DESC, b.time DESC"""
                cursor = await db.execute(query, (user_id,))
                
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def get_bookings_by_date(self, date: str, master_id: int = None) -> List[Dict]:
        """Получение записей на определенную дату"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            if master_id:
                query = """SELECT b.*, s.name as service_name, s.price, s.duration,
                                  m.name as master_name, u.first_name, u.phone
                           FROM bookings b
                           JOIN services s ON b.service_id = s.id
                           JOIN masters m ON b.master_id = m.id
                           JOIN users u ON b.user_id = u.user_id
                           WHERE b.date = ? AND b.master_id = ? AND b.status != 'cancelled'
                           ORDER BY b.time"""
                cursor = await db.execute(query, (date, master_id))
            else:
                query = """SELECT b.*, s.name as service_name, s.price, s.duration,
                                  m.name as master_name, u.first_name, u.phone
                           FROM bookings b
                           JOIN services s ON b.service_id = s.id
                           JOIN masters m ON b.master_id = m.id
                           JOIN users u ON b.user_id = u.user_id
                           WHERE b.date = ? AND b.status != 'cancelled'
                           ORDER BY b.time"""
                cursor = await db.execute(query, (date,))
                
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    async def update_booking_status(self, booking_id: int, status: str):
        """Обновление статуса записи"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE bookings SET status = ? WHERE id = ?",
                (status, booking_id)
            )
            await db.commit()
            
    async def is_slot_available(self, master_id: int, date: str, time: str, 
                                duration: int) -> bool:
        """Проверка доступности слота"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем существующие записи
            cursor = await db.execute(
                """SELECT COUNT(*) FROM bookings
                   WHERE master_id = ? AND date = ? AND time = ?
                   AND status NOT IN ('cancelled')""",
                (master_id, date, time)
            )
            count = await cursor.fetchone()
            if count[0] > 0:
                return False
                
            # Проверяем заблокированные слоты
            cursor = await db.execute(
                """SELECT COUNT(*) FROM blocked_slots
                   WHERE master_id = ? AND date = ? AND time = ?""",
                (master_id, date, time)
            )
            count = await cursor.fetchone()
            if count[0] > 0:
                return False
                
            return True
            
    # ========== BLOCKED SLOTS ==========
    
    async def block_slot(self, master_id: int, date: str, time: str, reason: str = None):
        """Блокировка временного слота"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO blocked_slots (master_id, date, time, reason) VALUES (?, ?, ?, ?)",
                (master_id, date, time, reason)
            )
            await db.commit()
            
    async def unblock_slot(self, slot_id: int):
        """Разблокировка временного слота"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM blocked_slots WHERE id = ?",
                (slot_id,)
            )
            await db.commit()
            
    async def get_blocked_slots(self, master_id: int, date: str) -> List[Dict]:
        """Получение заблокированных слотов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM blocked_slots WHERE master_id = ? AND date = ?",
                (master_id, date)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
            
    # ========== LOYALTY ==========
    
    async def increment_loyalty(self, user_id: int):
        """Увеличение счетчика визитов для программы лояльности"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET loyalty_visits = loyalty_visits + 1 WHERE user_id = ?",
                (user_id,)
            )
            await db.commit()
            
    async def reset_loyalty(self, user_id: int):
        """Сброс счетчика визитов (после получения бонуса)"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET loyalty_visits = 0 WHERE user_id = ?",
                (user_id,)
            )
            await db.commit()
            
    async def get_loyalty_progress(self, user_id: int) -> int:
        """Получение прогресса программы лояльности"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT loyalty_visits FROM users WHERE user_id = ?",
                (user_id,)
            )
            row = await cursor.fetchone()
            return row[0] if row else 0
            
    # ========== STATISTICS ==========
    
    async def get_stats(self, start_date: str = None, end_date: str = None) -> Dict:
        """Получение статистики"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Общее количество записей
            if start_date and end_date:
                cursor = await db.execute(
                    """SELECT COUNT(*) as total, SUM(s.price) as revenue
                       FROM bookings b
                       JOIN services s ON b.service_id = s.id
                       WHERE b.date BETWEEN ? AND ? AND b.status = 'completed'""",
                    (start_date, end_date)
                )
            else:
                cursor = await db.execute(
                    """SELECT COUNT(*) as total, SUM(s.price) as revenue
                       FROM bookings b
                       JOIN services s ON b.service_id = s.id
                       WHERE b.status = 'completed'"""
                )
                
            stats = dict(await cursor.fetchone())
            
            # Топ услуги
            if start_date and end_date:
                cursor = await db.execute(
                    """SELECT s.name, COUNT(*) as count
                       FROM bookings b
                       JOIN services s ON b.service_id = s.id
                       WHERE b.date BETWEEN ? AND ? AND b.status = 'completed'
                       GROUP BY s.id
                       ORDER BY count DESC
                       LIMIT 5""",
                    (start_date, end_date)
                )
            else:
                cursor = await db.execute(
                    """SELECT s.name, COUNT(*) as count
                       FROM bookings b
                       JOIN services s ON b.service_id = s.id
                       WHERE b.status = 'completed'
                       GROUP BY s.id
                       ORDER BY count DESC
                       LIMIT 5"""
                )
                
            top_services = [dict(row) for row in await cursor.fetchall()]
            stats['top_services'] = top_services
            
            # Количество клиентов
            cursor = await db.execute("SELECT COUNT(*) as total_clients FROM users")
            clients = await cursor.fetchone()
            stats['total_clients'] = clients[0]
            
            return stats
            
    async def get_all_clients(self, limit: int = 100) -> List[Dict]:
        """Получение базы клиентов"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """SELECT u.*, 
                          COUNT(b.id) as total_visits,
                          MAX(b.date) as last_visit
                   FROM users u
                   LEFT JOIN bookings b ON u.user_id = b.user_id AND b.status = 'completed'
                   GROUP BY u.user_id
                   ORDER BY last_visit DESC
                   LIMIT ?""",
                (limit,)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

