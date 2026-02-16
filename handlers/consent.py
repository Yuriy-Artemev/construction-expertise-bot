import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, CommandHandler
from datetime import datetime
from config import BOT_TOKEN  # Для создания ссылки

from database import db
from keyboards import get_main_reply_keyboard, ReplyKeyboardMarkup

logger = logging.getLogger(__name__)

# Путь к PDF файлу
PDF_FILE_PATH = os.path.join(os.path.dirname(__file__), '..', 'files', 'privacy_policy.pdf')

# Проверяем существование файла
if not os.path.exists(PDF_FILE_PATH):
    logger.warning(f"PDF файл не найден: {PDF_FILE_PATH}")
    # Создаем пустой файл для теста
    try:
        os.makedirs(os.path.dirname(PDF_FILE_PATH), exist_ok=True)
        with open(PDF_FILE_PATH, 'wb') as f:
            f.write("PDF файл политики конфиденциальности".encode('utf-8'))
        logger.info(f"Создан тестовый PDF файл: {PDF_FILE_PATH}")
    except Exception as e:
        logger.error(f"Не удалось создать тестовый файл: {e}")

# Текст политики конфиденциальности (сокращенный)
PRIVACY_POLICY_TEXT = """
🔒 *Политика обработки персональных данных*

ООО «Центр экспертизы строительства» обязуется соблюдать конфиденциальность ваших персональных данных.

*Какие данные мы собираем:*
• Имя и контактные данные (для связи)
• Информация о вашем запросе/заявке
• История обращений

*Для чего используем:*
• Обработка ваших запросов и заявок
• Связь с вами по вопросам услуг
• Улучшение качества обслуживания

*Хранение данных:*
• Данные хранятся в защищенной базе данных
• Доступ имеют только уполномоченные сотрудники
• Данные не передаются третьим лицам без вашего согласия

*Ваши права:*
• Вы можете запросить удаление ваших данных
• Отозвать согласие на обработку
• Получить информацию о хранимых данных

📄 *Полная версия:* 
"""


async def show_privacy_policy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать политику конфиденциальности и запросить согласие"""
    keyboard = [
        [
            InlineKeyboardButton("📥 Скачать PDF",
                                 url="https://expert-stroitel.ru/assets/files/ilovepdf_merged-11.pdf"),
            InlineKeyboardButton("✅ Да, согласен",
                                 callback_data="consent_given")
        ],
        [
            InlineKeyboardButton("❌ Нет, отказываюсь",
                                 callback_data="consent_denied")
        ]
    ]

    message_text = (
        "🔒 *Политика обработки персональных данных*\n\n"
        "📎 *Полная версия:* доступна для скачивания по ссылке выше\n\n"
        "*Краткое содержание:*\n"
        "• Обработка данных только с вашего согласия\n"
        "• Хранение: 3 года с момента последней активности\n"
        "• Безопасность: шифрование данных, защита от утечек\n"
        "• Ваши права: отзыв согласия, доступ к данным, удаление\n\n"
        "*Согласие на обработку персональных данных*\n\n"
        "Для продолжения работы с ботом необходимо дать согласие на обработку "
        "ваших персональных данных в соответствии с политикой конфиденциальности.\n\n"
        "1. Ознакомьтесь с полной версией политики\n"
        "2. Примите решение о согласии\n\n"
        "Вы согласны на обработку ваших персональных данных?"
    )

    if hasattr(update, 'message') and update.message:
        await update.message.reply_text(
            message_text,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard),
            disable_web_page_preview=True
        )
    elif hasattr(update, 'callback_query') and update.callback_query:
        await update.callback_query.message.reply_text(
            message_text,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard),
            disable_web_page_preview=True
        )


async def revoke_consent_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для отзыва согласия на обработку данных"""
    user = update.effective_user

    # Проверяем текущий статус согласия
    db.cursor.execute('SELECT consent_given FROM users WHERE user_id = ?', (user.id,))
    result = db.cursor.fetchone()

    if not result:
        await update.message.reply_text(
            "❌ *Ваши данные не найдены в системе*\n\n"
            "Вы еще не давали согласие на обработку данных.",
            parse_mode='Markdown'
        )
        return

    current_consent = result['consent_given']

    if not current_consent:
        await update.message.reply_text(
            "ℹ️ *Вы уже отозвали согласие*\n\n"
            "Согласие на обработку ваших персональных данных уже отозвано.\n\n"
            "Хотите дать согласие заново? Используйте команду /consent",
            parse_mode='Markdown'
        )
        return

    # Создаем клавиатуру для подтверждения
    keyboard = [
        [
            InlineKeyboardButton("✅ Да, отозвать согласие", callback_data="revoke_confirm"),
            InlineKeyboardButton("❌ Нет, оставить как есть", callback_data="revoke_cancel")
        ]
    ]

    await update.message.reply_text(
        "⚠️ *Отзыв согласия на обработку персональных данных*\n\n"
        "Вы действительно хотите отозвать свое согласие?\n\n"
        "*Это приведет к:*\n"
        "• Удалению ваших текущих заявок из активной обработки\n"
        "• Прекращению сохранения новых заявок\n"
        "• Ограничению функционала бота\n"
        "• Сохранению данных для отчетности на 3 года\n\n"
        "*Ваши данные будут:*\n"
        "• Переведены в архивный режим\n"
        "• Не использоваться для новых операций\n"
        "• Удалены по истечении срока хранения\n\n"
        "Подтвердите отзыв согласия:",
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_revoke_consent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка отзыва согласия"""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "revoke_confirm":
        # Обновляем статус согласия в БД
        db.cursor.execute('''
                          UPDATE users
                          SET consent_given = FALSE,
                              consent_date  = NULL,
                              updated_at    = ?
                          WHERE user_id = ?
                          ''', (datetime.now(), user.id))
        db.conn.commit()

        # Архивируем активные заявки
        db.cursor.execute('''
                          UPDATE applications
                          SET status      = 'cancelled',
                              admin_notes = CONCAT(COALESCE(admin_notes, ''),
                                                   '\n[Авто] Заявка отменена из-за отзыва согласия ' || DATE ('now'))
                          WHERE user_id = ?
                            AND status IN ('new', 'in_progress')
                          ''', (user.id,))
        db.conn.commit()

        await query.message.edit_text(
            "✅ *Согласие успешно отозвано!*\n\n"
            "Ваше согласие на обработку персональных данных отозвано.\n\n"
            "*Что изменилось:*\n"
            "• Активные заявки переведены в архив\n"
            "• Новые заявки сохраняться не будут\n"
            "• Вы получили ограниченный функционал\n\n"
            "*Ваши данные:*\n"
            "• Будут храниться в архиве 3 года\n"
            "• Будут автоматически удалены по истечении срока\n\n"
            "Если передумаете, используйте команду /consent",
            parse_mode='Markdown'
        )

        # Показываем ограниченное меню
        limited_keyboard = [
            ["📋 Наши услуги", "📞 Контакты"],
            ["ℹ️ О компании", "🔒 Политика конфиденциальности"]
        ]
        await query.message.reply_text(
            "Теперь вам доступен ограниченный функционал:",
            reply_markup=ReplyKeyboardMarkup(limited_keyboard, resize_keyboard=True)
        )

    elif query.data == "revoke_cancel":
        await query.message.edit_text(
            "❌ *Отзыв согласия отменен*\n\n"
            "Ваше согласие на обработку данных остается в силе.\n\n"
            "Продолжайте пользоваться всеми функциями бота!",
            parse_mode='Markdown'
        )


async def download_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправка ссылки на PDF файл на Яндекс.Диске"""
    query = update.callback_query

    # Пытаемся ответить на callback
    try:
        await query.answer()
    except Exception:
        pass  # Игнорируем ошибки устаревших запросов

    # Отправляем сообщение со ссылкой
    message_text = (
        "📄 *Политика конфиденциальности*\n\n"
        "🔗 *Скачать полную версию:*\n"
        "📎 [Политика_конфиденциальности_ООО_Центр_экспертизы_строительства.pdf]"
        "(https://expert-stroitel.ru/assets/files/ilovepdf_merged-11.pdf)\n\n"
        "*Краткое содержание:*\n"
        "• Обработка данных только с вашего согласия\n"
        "• Хранение данных 3 года\n"
        "• Право на отзыв согласия и удаление данных\n"
        "• Защита от передачи третьим лицам\n\n"
        "*После ознакомления нажмите кнопку ниже:*"
    )

    # Кнопки для продолжения
    keyboard = [
        [
            InlineKeyboardButton("✅ Да, согласен на обработку данных",
                                 callback_data="consent_given"),
            InlineKeyboardButton("❌ Нет, отказываюсь",
                                 callback_data="consent_denied")
        ],
        [
            InlineKeyboardButton("🔄 Открыть ссылку еще раз",
                                 url="https://expert-stroitel.ru/assets/files/ilovepdf_merged-11.pdf")
        ]
    ]

    # Если это callback от кнопки "Скачать PDF", редактируем сообщение
    if query:
        try:
            await query.message.edit_text(
                message_text,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup(keyboard),
                disable_web_page_preview=False
            )
        except Exception:
            # Если не удалось отредактировать (старое сообщение), отправляем новое
            await query.message.reply_text(
                message_text,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup(keyboard),
                disable_web_page_preview=False
            )
    else:
        # Если вызвано командой
        await update.message.reply_text(
            message_text,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(keyboard),
            disable_web_page_preview=False
        )


async def handle_consent_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка ответа на согласие"""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "consent_given":
        # Сохраняем согласие в БД
        db.cursor.execute('''
            INSERT OR REPLACE INTO users 
            (user_id, username, first_name, last_name, consent_given, consent_date, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user.id, user.username, user.first_name, user.last_name,
              True, datetime.now(), datetime.now()))
        db.conn.commit()

        await query.message.edit_text(
            "✅ *Спасибо за ваше согласие!*\n\n"
            "Теперь вы можете полноценно пользоваться всеми функциями бота.\n\n"
            "Используйте кнопки меню для навигации:",
            parse_mode='Markdown'
        )

        # Показываем главное меню
        from keyboards import get_main_reply_keyboard
        await query.message.reply_text(
            "🏗️ Добро пожаловать в ООО «Центр экспертизы строительства»!",
            reply_markup=get_main_reply_keyboard()
        )

    elif query.data == "consent_denied":
        # Сохраняем отказ
        db.cursor.execute('''
            INSERT OR REPLACE INTO users 
            (user_id, username, first_name, last_name, consent_given, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user.id, user.username, user.first_name, user.last_name, False, datetime.now()))
        db.conn.commit()

        await query.message.edit_text(
            "❌ *Вы отказались от обработки персональных данных*\n\n"
            "Без вашего согласия мы не можем:\n"
            "• Сохранять ваши заявки в системе\n"
            "• Связываться с вами для уточнения деталей\n"
            "• Предоставлять полный сервис\n\n"
            "Вы можете ограниченно пользоваться справочной информацией.\n\n"
            "Если передумаете, используйте команду /consent",
            parse_mode='Markdown'
        )

        # Показываем ограниченное меню
        limited_keyboard = [
            ["📋 Наши услуги", "📞 Контакты"],
            ["ℹ️ О компании", "🔒 Согласие на обработку данных"]
        ]
        await query.message.reply_text(
            "Доступные функции:",
            reply_markup=ReplyKeyboardMarkup(limited_keyboard, resize_keyboard=True)
        )


async def consent_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для повторного запроса согласия"""
    await show_privacy_policy(update, context)


async def privacy_policy_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для получения политики конфиденциальности"""
    message_text = (
        "🔒 *Политика обработки персональных данных*\n\n"
        "📎 *Полная версия для скачивания:*\n"
        "[Политика_конфиденциальности.pdf](https://expert-stroitel.ru/assets/files/ilovepdf_merged-11.pdf)\n\n"
        "*Основные положения:*\n"
        "1. *Сбор данных:* только необходимая информация для обработки заявок\n"
        "2. *Использование:* исключительно для связи и предоставления услуг\n"
        "3. *Хранение:* 3 года с момента последнего взаимодействия\n"
        "4. *Защита:* данные шифруются и не передаются третьим лицам\n"
        "5. *Ваши права:* можете отозвать согласие или удалить данные\n\n"
        "*Контакты по вопросам защиты данных:*\n"
        "📞 +7(342)217-94-94\n"
        "📧 expertstroitel@yandex.ru\n"
        "🏢 г. Пермь, ул. Советская, д. 68, оф.10"
    )

    keyboard = [
        [InlineKeyboardButton("📥 Скачать PDF", url="https://expert-stroitel.ru/assets/files/ilovepdf_merged-11.pdf")],
        [InlineKeyboardButton("✅ Дать согласие", callback_data="consent_given")],
        [InlineKeyboardButton("🔄 Запросить согласие заново", callback_data="start_consent")]
    ]

    await update.message.reply_text(
        message_text,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=False
    )


async def delete_my_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Удаление данных пользователя"""
    user = update.effective_user

    keyboard = [
        [
            InlineKeyboardButton("✅ Да, удалить все мои данные", callback_data="delete_data_confirm"),
            InlineKeyboardButton("❌ Отмена", callback_data="delete_data_cancel")
        ]
    ]

    await update.message.reply_text(
        "🗑️ *Удаление персональных данных*\n\n"
        "Вы действительно хотите удалить все ваши данные из нашей системы?\n\n"
        "*Будут удалены:*\n"
        "• Ваш профиль\n"
        "• Все ваши заявки\n"
        "• История обращений\n\n"
        "Это действие невозможно отменить.",
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_data_deletion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка удаления данных"""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    if query.data == "delete_data_confirm":
        # Удаляем все данные пользователя
        try:
            # Удаляем заявки
            db.cursor.execute('DELETE FROM applications WHERE user_id = ?', (user.id,))
            # Удаляем сообщения
            db.cursor.execute('DELETE FROM messages WHERE user_id = ?', (user.id,))
            # Удаляем пользователя
            db.cursor.execute('DELETE FROM users WHERE user_id = ?', (user.id,))
            db.conn.commit()

            await query.message.edit_text(
                "✅ *Все ваши данные удалены из системы*\n\n"
                "Если вы захотите снова воспользоваться нашими услугами, "
                "просто начните диалог заново с команды /start",
                parse_mode='Markdown'
            )

        except Exception as e:
            logger.error(f"Ошибка удаления данных пользователя {user.id}: {e}")
            await query.message.edit_text(
                "❌ Произошла ошибка при удалении данных. Попробуйте позже.",
                parse_mode='Markdown'
            )

    elif query.data == "delete_data_cancel":
        await query.message.edit_text(
            "❌ Удаление данных отменено.",
            parse_mode='Markdown'
        )


async def start_consent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало процесса согласия"""
    query = update.callback_query
    await query.answer()

    await show_privacy_policy(update, context)


def get_consent_handlers():
    """Возвращает обработчики для системы согласия"""
    return [
        CommandHandler("consent", consent_command),
        CommandHandler("privacy", privacy_policy_command),
        CommandHandler("revoke_consent", revoke_consent_command),
        CommandHandler("delete_my_data", delete_my_data),
        CallbackQueryHandler(handle_consent_response, pattern="^consent_"),
        CallbackQueryHandler(download_pdf, pattern="^download_pdf$"),
        CallbackQueryHandler(start_consent, pattern="^start_consent$"),
        CallbackQueryHandler(handle_revoke_consent, pattern="^revoke_"),
        CallbackQueryHandler(handle_data_deletion, pattern="^delete_data_")
    ]


def check_consent(user_id):
    """Проверяет, дал ли пользователь согласие"""
    db.cursor.execute('SELECT consent_given FROM users WHERE user_id = ?', (user_id,))
    result = db.cursor.fetchone()
    return result and result['consent_given'] == 1 if result else False


def get_user_data_status(user_id):
    """Возвращает статус данных пользователя"""
    db.cursor.execute('''
                      SELECT u.consent_given,
                             u.consent_date,
                             COUNT(a.id) as applications_count
                      FROM users u
                               LEFT JOIN applications a ON u.user_id = a.user_id
                      WHERE u.user_id = ?
                      GROUP BY u.user_id
                      ''', (user_id,))

    return db.cursor.fetchone()