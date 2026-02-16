# Миграция для существующих пользователей
import sqlite3
from datetime import datetime

# Подключаемся к БД
conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# Добавляем новые поля если их нет
try:
    cursor.execute('ALTER TABLE users ADD COLUMN consent_given BOOLEAN DEFAULT FALSE')
    print("✅ Добавлено поле consent_given")
except:
    print("⚠️ Поле consent_given уже существует")

try:
    cursor.execute('ALTER TABLE users ADD COLUMN consent_date TIMESTAMP')
    print("✅ Добавлено поле consent_date")
except:
    print("⚠️ Поле consent_date уже существует")

# Обновляем существующих пользователей
cursor.execute('SELECT user_id FROM users WHERE consent_given IS NULL')
users = cursor.fetchall()

for user in users:
    cursor.execute('''
        UPDATE users 
        SET consent_given = FALSE 
        WHERE user_id = ?
    ''', (user[0],))
    print(f"Обновлен пользователь {user[0]}")

conn.commit()
conn.close()
print("✅ Миграция завершена")