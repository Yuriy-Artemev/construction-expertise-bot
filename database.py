import sqlite3
import logging
from datetime import datetime
from config import DB_NAME

logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()

    def connect(self):
        """Подключение к базе данных"""
        try:
            self.conn = sqlite3.connect(DB_NAME, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Для доступа к полям по имени
            self.cursor = self.conn.cursor()
            logger.info("База данных подключена")
        except Exception as e:
            logger.error(f"Ошибка подключения к БД: {e}")

    def create_tables(self):
        """Создание таблиц"""
        try:
            # Таблица пользователей
            self.cursor.execute('''
                                CREATE TABLE IF NOT EXISTS users (
                                    user_id INTEGER PRIMARY KEY,
                                    username TEXT,
                                    first_name TEXT,
                                    last_name TEXT,
                                    phone TEXT,
                                    consent_given BOOLEAN DEFAULT FALSE,
                                    consent_date TIMESTAMP,
                                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                                )
                            ''')

            # Таблица заявок
            self.cursor.execute('''
                                CREATE TABLE IF NOT EXISTS applications (
                                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                                    user_id INTEGER,
                                    application_type TEXT,
                                    service_type TEXT,
                                    description TEXT,
                                    status TEXT DEFAULT 'new',
                                    admin_notes TEXT,
                                    contact_phone TEXT,
                                    contact_name TEXT,
                                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                                    FOREIGN KEY 
                                (
                                    user_id
                                ) REFERENCES users
                                (
                                    user_id
                                )
                                    )
                            ''')

            # Таблица сообщений
            self.cursor.execute('''
                                CREATE TABLE IF NOT EXISTS messages
                                (
                                    id
                                    INTEGER
                                    PRIMARY
                                    KEY
                                    AUTOINCREMENT,
                                    user_id
                                    INTEGER,
                                    message_type
                                    TEXT,
                                    text
                                    TEXT,
                                    created_at
                                    TIMESTAMP
                                    DEFAULT
                                    CURRENT_TIMESTAMP
                                )
                                ''')

            self.conn.commit()
            logger.info("Таблицы созданы/проверены")
        except Exception as e:
            logger.error(f"Ошибка создания таблиц: {e}")
            import traceback
            traceback.print_exc()

    def add_user(self, user_id, username, first_name, last_name=None):
        """Добавление пользователя ТОЛЬКО после согласия"""
        try:
            self.cursor.execute('''
                                INSERT
                                OR IGNORE INTO users 
                (user_id, username, first_name, last_name, consent_given, updated_at)
                VALUES (?, ?, ?, ?, FALSE, ?)
                                ''', (user_id, username, first_name, last_name, datetime.now()))
            self.conn.commit()
            logger.info(f"Пользователь {user_id} добавлен (без согласия)")
            return True
        except Exception as e:
            logger.error(f"Ошибка добавления пользователя: {e}")
            return False

    def update_user_consent(self, user_id, consent=True):
        """Обновление согласия пользователя"""
        try:
            self.cursor.execute('''
                                UPDATE users
                                SET consent_given = ?,
                                    consent_date  = ?,
                                    updated_at    = ?
                                WHERE user_id = ?
                                ''', (consent, datetime.now() if consent else None, datetime.now(), user_id))
            self.conn.commit()
            logger.info(f"Согласие пользователя {user_id} обновлено: {consent}")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления согласия: {e}")
            return False

    def update_user_phone(self, user_id, phone):
        """Обновление телефона пользователя"""
        try:
            self.cursor.execute('''
                                UPDATE users
                                SET phone      = ?,
                                    updated_at = ?
                                WHERE user_id = ?
                                ''', (phone, datetime.now(), user_id))
            self.conn.commit()
            logger.info(f"Телефон пользователя {user_id} обновлен")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления телефона: {e}")
            return False

    def create_application(self, user_id, application_type, service_type=None,
                           description=None, contact_phone=None, contact_name=None):
        """Создание новой заявки"""
        try:
            self.cursor.execute('''
                                INSERT INTO applications
                                (user_id, application_type, service_type, description,
                                 contact_phone, contact_name, created_at, updated_at)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                ''', (user_id, application_type, service_type, description,
                                      contact_phone, contact_name, datetime.now(), datetime.now()))

            app_id = self.cursor.lastrowid
            self.conn.commit()
            logger.info(f"Заявка {app_id} создана для пользователя {user_id}")
            return app_id
        except Exception as e:
            logger.error(f"Ошибка создания заявки: {e}")
            return None

    def get_applications(self, status=None, limit=50):
        """Получение заявок (всех или по статусу)"""
        try:
            if status:
                self.cursor.execute('''
                                    SELECT a.*, u.username, u.first_name, u.phone as user_phone
                                    FROM applications a
                                             LEFT JOIN users u ON a.user_id = u.user_id
                                    WHERE a.status = ?
                                    ORDER BY a.created_at DESC LIMIT ?
                                    ''', (status, limit))
            else:
                self.cursor.execute('''
                                    SELECT a.*, u.username, u.first_name, u.phone as user_phone
                                    FROM applications a
                                             LEFT JOIN users u ON a.user_id = u.user_id
                                    ORDER BY a.created_at DESC LIMIT ?
                                    ''', (limit,))

            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения заявок: {e}")
            return []

    def update_application_status(self, app_id, status, admin_notes=None):
        """Обновление статуса заявки"""
        try:
            self.cursor.execute('''
                                UPDATE applications
                                SET status      = ?,
                                    admin_notes = ?,
                                    updated_at  = ?
                                WHERE id = ?
                                ''', (status, admin_notes, datetime.now(), app_id))
            self.conn.commit()
            logger.info(f"Статус заявки {app_id} обновлен на {status}")
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления статуса: {e}")
            return False

    def get_user_applications(self, user_id):
        """Получение заявок пользователя"""
        try:
            self.cursor.execute('''
                                SELECT *
                                FROM applications
                                WHERE user_id = ?
                                ORDER BY created_at DESC LIMIT 20
                                ''', (user_id,))
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения заявок пользователя: {e}")
            return []

    def log_message(self, user_id, message_type, text):
        """Логирование сообщения"""
        try:
            self.cursor.execute('''
                                INSERT INTO messages (user_id, message_type, text)
                                VALUES (?, ?, ?)
                                ''', (user_id, message_type, text))
            self.conn.commit()
        except Exception as e:
            logger.error(f"Ошибка логирования сообщения: {e}")

    def close(self):
        """Закрытие соединения с БД"""
        if self.conn:
            self.conn.close()
            logger.info("Соединение с БД закрыто")


# Глобальный экземпляр базы данных
db = Database()