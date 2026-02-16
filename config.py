import os
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Получаем токен бота
BOT_TOKEN = os.getenv('BOT_TOKEN')

# Получаем ID администраторов
ADMIN_IDS_STR = os.getenv('ADMIN_IDS', '')
ADMIN_IDS = [int(id.strip()) for id in ADMIN_IDS_STR.split(',') if id.strip()]

# Таймауты для запросов
REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '60'))

# Название файла базы данных
DB_NAME = os.getenv('DB_NAME', 'database.db')

# Проверяем, что токен загружен
if BOT_TOKEN is None:
    raise ValueError("BOT_TOKEN не найден в файле .env. Проверьте его наличие.")

# Выводим информацию о конфигурации (можно убрать после отладки)
print(f"Конфигурация загружена:")
print(f"  BOT_TOKEN: {'установлен' if BOT_TOKEN else 'НЕ НАЙДЕН'}")
print(f"  ADMIN_IDS: {ADMIN_IDS}")
print(f"  REQUEST_TIMEOUT: {REQUEST_TIMEOUT} сек")
print(f"  DB_NAME: {DB_NAME}")