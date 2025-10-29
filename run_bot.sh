#!/bin/bash

# Скрипт запуска бота для салона красоты

echo "🚀 Запуск бота для салона красоты..."
echo ""

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не установлен!"
    exit 1
fi

# Проверка .env файла
if [ ! -f .env ]; then
    echo "⚠️  Файл .env не найден!"
    echo "Копируем .env.example в .env..."
    cp .env.example .env
    echo "✅ Файл .env создан. Отредактируйте его и запустите снова."
    exit 1
fi

# Проверка BOT_TOKEN
if grep -q "your_bot_token_here" .env; then
    echo "⚠️  BOT_TOKEN не настроен в .env файле!"
    echo "Получите токен у @BotFather и добавьте в .env"
    exit 1
fi

# Проверка и создание виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
    echo "✅ Виртуальное окружение создано"
fi

# Активация виртуального окружения
echo "📦 Активация виртуального окружения..."
source venv/bin/activate

# Установка зависимостей
echo "📦 Проверка зависимостей..."
pip install -q -r requirements.txt

# Запуск бота
echo "✅ Запуск бота..."
echo ""
python main.py
