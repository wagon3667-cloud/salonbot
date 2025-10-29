# 🚀 Быстрый старт - Telegram Бот для Салона Красоты

## Шаг 1: Установка зависимостей

```bash
cd SalonBot
pip install -r requirements.txt
```

Или с использованием виртуального окружения (рекомендуется):

```bash
cd SalonBot
python -m venv venv
source venv/bin/activate  # На Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Шаг 2: Получение токена бота

1. Откройте Telegram и найдите [@BotFather](https://t.me/BotFather)
2. Отправьте команду `/newbot`
3. Следуйте инструкциям:
   - Введите имя бота (например: "Салон Красоты")
   - Введите username бота (например: "mysalon_beauty_bot")
4. BotFather выдаст вам токен вида: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`
5. **СОХРАНИТЕ ЭТОТ ТОКЕН!**

## Шаг 3: Настройка конфигурации

Создайте файл `.env` из примера:

```bash
cp .env.example .env
```

Откройте `.env` и замените `your_bot_token_here` на ваш токен:

```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# Остальные настройки можно оставить по умолчанию или изменить под себя
SALON_NAME=Ваш Салон Красоты
SALON_ADDRESS=ул. Ваша улица, д. 1
SALON_PHONE=+7 (XXX) XXX-XX-XX
```

## Шаг 4: Первый запуск

```bash
python main.py
```

Вы увидите:

```
====================================================
🚀 Запуск бота для салона красоты
====================================================

📊 Инициализация базы данных...
✅ База данных готова

🤖 Бот: @mysalon_beauty_bot
💅 Салон: Ваш Салон Красоты
...
====================================================
✅ Бот успешно запущен и готов к работе!
====================================================
```

## Шаг 5: Настройка администратора

1. Откройте Telegram и найдите вашего бота
2. Отправьте команду `/start`
3. В консоли появится сообщение:
   ```
   👤 User started bot: Ваше Имя (ID: 123456789)
   ```
4. Скопируйте ваш ID (в примере: `123456789`)
5. Откройте файл `.env` и добавьте в `ADMIN_IDS`:
   ```env
   ADMIN_IDS=123456789
   ```
6. Перезапустите бота (Ctrl+C, затем `python main.py`)

## Шаг 6: Проверка функционала

### Для клиента:
1. `/start` - Главное меню
2. Нажмите **"📝 Записаться"**
3. Выберите услугу, мастера, дату и время
4. Подтвердите запись

### Для админа:
1. `/admin` - Админ-панель
2. Просмотр записей на сегодня
3. Управление записями (подтверждение, завершение)
4. Статистика и база клиентов

## 🎨 Настройка под ваш салон

### Изменение услуг

Отредактируйте файл `src/database/database.py`, метод `init_test_data()`:

```python
services = [
    ("Название услуги", 60, 1500, "Описание"),
    ("Маникюр", 60, 1500, "Классический маникюр"),
    ("Стрижка", 30, 800, "Мужская стрижка"),
    # добавьте свои услуги
]
```

Параметры:
- Название (str)
- Длительность в минутах (int)
- Цена в рублях (int)
- Описание (str)

### Настройка мастеров

В том же файле:

```python
masters = [
    ("Имя Мастера", "Специализация", json.dumps({
        "mon": "10:00-19:00",
        "tue": "10:00-19:00",
        "wed": "10:00-19:00",
        "thu": "10:00-19:00",
        "fri": "10:00-19:00",
        "sat": "11:00-18:00",
        "sun": "closed"
    }))
]
```

После изменений удалите файл `salon.db` и перезапустите бота для пересоздания БД.

## ⏰ Напоминания

Бот автоматически отправляет напоминания:

- **За день до визита** - в 19:00 (настраивается в `.env`: `REMINDER_DAY_BEFORE`)
- **За час до визита** - автоматически проверяет каждые 10 минут

## 🎁 Программа лояльности

По умолчанию: каждый 10-й визит бесплатный (до 3000₽).

Изменить можно в `.env`:
```env
LOYALTY_VISITS_FOR_BONUS=10
```

## 📊 База данных

База данных создается автоматически в файле `salon.db`.

Для сброса базы данных:
```bash
rm salon.db
python main.py
```

## 🐛 Решение проблем

### "❌ Ошибка: BOT_TOKEN не установлен"
- Проверьте, что файл `.env` существует
- Убедитесь, что BOT_TOKEN заполнен

### "401 Unauthorized"
- Токен бота неверный
- Получите новый токен у @BotFather

### "Бот не отвечает"
- Убедитесь, что бот запущен (`python main.py`)
- Проверьте интернет-соединение

### "У вас нет доступа к админ-панели"
- Убедитесь, что ваш user_id добавлен в `.env` в `ADMIN_IDS`
- Перезапустите бота после изменения `.env`

## 📝 Полезные команды

```bash
# Запуск бота
python main.py

# Остановка бота
Ctrl+C

# Просмотр логов в реальном времени
python main.py 2>&1 | tee bot.log

# Запуск в фоне (Linux/Mac)
nohup python main.py &

# Проверка версии Python
python --version  # Должен быть 3.9+
```

## 🚀 Деплой на сервер

### На VPS (Ubuntu/Debian):

```bash
# Установка зависимостей
sudo apt update
sudo apt install python3 python3-pip python3-venv

# Клонирование проекта
cd /opt
git clone <your-repo> SalonBot
cd SalonBot

# Настройка
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Настройка .env
cp .env.example .env
nano .env  # отредактируйте

# Запуск через systemd
sudo nano /etc/systemd/system/salonbot.service
```

Содержимое `salonbot.service`:
```ini
[Unit]
Description=Salon Beauty Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/SalonBot
Environment="PATH=/opt/SalonBot/venv/bin"
ExecStart=/opt/SalonBot/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Запуск сервиса
sudo systemctl daemon-reload
sudo systemctl start salonbot
sudo systemctl enable salonbot

# Проверка статуса
sudo systemctl status salonbot

# Просмотр логов
sudo journalctl -u salonbot -f
```

## 💡 Дополнительная помощь

- Прочитайте `README.md` для подробной информации
- Проверьте структуру проекта в `README.md`
- Все тексты бота на русском языке и легко редактируются

---

**Готово! Ваш бот для салона красоты запущен! 💅✨**

