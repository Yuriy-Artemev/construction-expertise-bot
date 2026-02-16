# Панель администратора
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from database import db
from utils import (
    get_service_name, get_status_name, get_application_type_name,
    format_date, format_phone
)
from config import ADMIN_IDS

logger = logging.getLogger(__name__)


# Проверка прав администратора
def is_admin(user_id):
    """Проверяет, является ли пользователь администратором"""
    return user_id in ADMIN_IDS


async def admin_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверка прав доступа к админ-панели"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ У вас нет доступа к панели администратора.")
        return False
    return True


# ================== АДМИН КОМАНДЫ ==================

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Панель администратора - главное меню"""
    if not await admin_check(update, context):
        return

    keyboard = [
        [InlineKeyboardButton("📋 Новые заявки", callback_data="admin_new_apps")],
        [InlineKeyboardButton("🔄 Все заявки", callback_data="admin_all_apps")],
        [InlineKeyboardButton("📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton("👥 Пользователи", callback_data="admin_users")],
    ]

    await update.message.reply_text(
        "⚙️ *Панель администратора*\n\n"
        "Выберите раздел:",
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_new_applications(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать новые заявки"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        await query.message.reply_text("❌ Доступ запрещен.")
        return

    # Получаем новые заявки
    applications = db.get_applications(status='new', limit=20)

    if not applications:
        await query.message.edit_text(
            "📭 *Новых заявок нет*\n\n"
            "Все заявки обработаны.",
            parse_mode='Markdown'
        )
        return

    message = "🆕 *Новые заявки:*\n\n"

    for app in applications:
        user_info = f"👤 {app['first_name']}" + (f" (@{app['username']})" if app['username'] else "")
        service_name = get_service_name(app['service_type'])
        created = format_date(app['created_at'])

        message += (
            f"*#{app['id']}* • {service_name}\n"
            f"{user_info}\n"
            f"📞 {format_phone(app['contact_phone']) if app['contact_phone'] else app['user_phone']}\n"
            f"📅 {created}\n"
            f"[Просмотреть](/app_{app['id']})\n\n"
        )

    # Создаем клавиатуру с кнопками для каждой заявки
    keyboard = []
    row = []
    for i, app in enumerate(applications[:10], 1):  # Первые 10 заявок
        row.append(InlineKeyboardButton(f"#{app['id']}", callback_data=f"view_app_{app['id']}"))
        if i % 3 == 0:  # 3 кнопки в ряд
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton("← Назад", callback_data="admin_back")])

    await query.message.edit_text(
        message[:4000],  # Ограничение Telegram
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )


async def admin_view_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Просмотр деталей заявки"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        return

    # Извлекаем ID заявки из callback_data
    app_id = int(query.data.replace('view_app_', ''))

    # Получаем заявку из БД
    db.cursor.execute('''
                      SELECT a.*, u.username, u.first_name, u.last_name, u.phone as user_phone
                      FROM applications a
                               LEFT JOIN users u ON a.user_id = u.user_id
                      WHERE a.id = ?
                      ''', (app_id,))

    app = db.cursor.fetchone()

    if not app:
        await query.message.reply_text("❌ Заявка не найдена.")
        return

    # Форматируем данные
    service_name = get_service_name(app['service_type'])
    app_type = get_application_type_name(app['application_type'])
    status = get_status_name(app['status'])
    created = format_date(app['created_at'])
    updated = format_date(app['updated_at'])

    message = (
        f"📋 *Заявка #{app['id']}*\n\n"
        f"*Тип:* {app_type}\n"
        f"*Услуга:* {service_name}\n"
        f"*Статус:* {status}\n\n"

        f"*👤 Клиент:*\n"
        f"• Имя: {app['contact_name'] or app['first_name']}\n"
        f"• Телефон: {format_phone(app['contact_phone']) or format_phone(app['user_phone']) or 'Не указан'}\n"
        f"• User ID: `{app['user_id']}`\n"
        f"• Username: @{app['username'] or 'нет'}\n\n"

        f"*📝 Описание:*\n{app['description'] or 'Не указано'}\n\n"

        f"*📅 Даты:*\n"
        f"• Создана: {created}\n"
        f"• Обновлена: {updated}\n"
    )

    if app['admin_notes']:
        message += f"\n*💬 Комментарии:*\n{app['admin_notes']}\n"

    # Клавиатура управления заявкой
    keyboard = []

    # Кнопки изменения статуса
    if app['status'] == 'new':
        keyboard.append([
            InlineKeyboardButton("✅ В работу", callback_data=f"app_status_{app_id}_in_progress"),
            InlineKeyboardButton("📞 Позвонить", callback_data=f"call_user_{app['user_id']}")
        ])
    elif app['status'] == 'in_progress':
        keyboard.append([
            InlineKeyboardButton("✅ Завершить", callback_data=f"app_status_{app_id}_completed"),
            InlineKeyboardButton("❌ Отменить", callback_data=f"app_status_{app_id}_cancelled")
        ])

    keyboard.append([
        InlineKeyboardButton("💬 Добавить заметку", callback_data=f"add_note_{app_id}"),
        InlineKeyboardButton("✉️ Написать", url=f"tg://user?id={app['user_id']}")
    ])

    keyboard.append([InlineKeyboardButton("← Назад к списку", callback_data="admin_new_apps")])

    await query.message.edit_text(
        message,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_change_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Изменение статуса заявки"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        return

    # Формат: app_status_{id}_{status}
    parts = query.data.split('_')
    app_id = int(parts[2])
    new_status = parts[3]

    # Обновляем статус
    success = db.update_application_status(app_id, new_status)

    if success:
        status_names = {
            'in_progress': 'в работу',
            'completed': 'завершена',
            'cancelled': 'отменена'
        }

        await query.message.reply_text(
            f"✅ Статус заявки #{app_id} изменен на '{status_names.get(new_status, new_status)}'"
        )

        # Возвращаемся к просмотру заявки
        query.data = f"view_app_{app_id}"
        await admin_view_application(update, context)
    else:
        await query.message.reply_text("❌ Ошибка при изменении статуса.")


async def admin_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика по заявкам"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        return

    # Получаем статистику
    db.cursor.execute('''
                      SELECT COUNT(*)                                                as total,
                             SUM(CASE WHEN status = 'new' THEN 1 ELSE 0 END)         as new,
                             SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress,
                             SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END)   as completed,
                             SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END)   as cancelled,
                             application_type
                      FROM applications
                      GROUP BY application_type
                      ''')

    stats = db.cursor.fetchall()

    # Общая статистика
    db.cursor.execute('''
                      SELECT COUNT(DISTINCT user_id) as total_users,
                             COUNT(*)                as total_applications, DATE (created_at) as date, COUNT (*) as daily_count
                      FROM applications
                      WHERE created_at >= date ('now', '-30 days')
                      GROUP BY DATE (created_at)
                      ORDER BY date DESC
                          LIMIT 7
                      ''')

    daily_stats = db.cursor.fetchall()

    message = "📊 *Статистика заявок*\n\n"

    if stats:
        message += "*По типам:*\n"
        for row in stats:
            app_type = get_application_type_name(row['application_type'])
            message += f"• {app_type}: {row['total']} всего\n"
            message += f"  🆕 {row['new']} | 🔄 {row['in_progress']} | ✅ {row['completed']} | ❌ {row['cancelled']}\n"

    # Пользователи
    db.cursor.execute('SELECT COUNT(*) as count FROM users')
    users_count = db.cursor.fetchone()['count']

    message += f"\n*👥 Пользователи:* {users_count}\n"

    # Ежедневная статистика
    if daily_stats:
        message += "\n*📅 За последние 7 дней:*\n"
        for row in daily_stats:
            message += f"• {row['date']}: {row['daily_count']} заявок\n"

    keyboard = [[InlineKeyboardButton("← Назад", callback_data="admin_back")]]

    await query.message.edit_text(
        message,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_users_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Список пользователей"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        return

    db.cursor.execute('''
                      SELECT u.*, COUNT(a.id) as apps_count
                      FROM users u
                               LEFT JOIN applications a ON u.user_id = a.user_id
                      GROUP BY u.user_id
                      ORDER BY u.created_at DESC LIMIT 50
                      ''')

    users = db.cursor.fetchall()

    if not users:
        await query.message.edit_text("👥 Пользователей пока нет.")
        return

    message = "👥 *Последние пользователи:*\n\n"

    for user in users[:15]:  # Первые 15 пользователей
        message += (
            f"*{user['first_name']}* {user['last_name'] or ''}\n"
            f"ID: `{user['user_id']}` | @{user['username'] or 'нет'}\n"
            f"📞 {format_phone(user['phone']) if user['phone'] else 'Телефона нет'}\n"
            f"📋 Заявок: {user['apps_count']}\n"
            f"📅 Регистрация: {format_date(user['created_at'])}\n\n"
        )

    keyboard = [[InlineKeyboardButton("← Назад", callback_data="admin_back")]]

    await query.message.edit_text(
        message[:4000],
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик callback для админ-панели"""
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        return

    if query.data == "admin_back":
        await admin_panel(update, context)

    elif query.data == "admin_new_apps":
        await admin_new_applications(update, context)

    elif query.data == "admin_all_apps":
        # Можно реализовать позже
        await query.message.edit_text("📋 *Все заявки*\n\nФункция в разработке.")

    elif query.data == "admin_stats":
        await admin_statistics(update, context)

    elif query.data == "admin_users":
        await admin_users_list(update, context)

    elif query.data.startswith("view_app_"):
        await admin_view_application(update, context)

    elif query.data.startswith("app_status_"):
        await admin_change_status(update, context)

    elif query.data.startswith("call_user_"):
        user_id = query.data.replace("call_user_", "")
        await query.message.reply_text(
            f"📞 Для звонка пользователю ID: {user_id}\n"
            f"Используйте: [Написать](tg://user?id={user_id})",
            parse_mode='Markdown'
        )


# ================== УТИЛИТЫ АДМИНИСТРИРОВАНИЯ ==================

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Рассылка сообщения всем пользователям"""
    if not await admin_check(update, context):
        return

    if not context.args:
        await update.message.reply_text(
            "Использование: /broadcast <сообщение>\n\n"
            "Пример: /broadcast Всем привет! У нас акция."
        )
        return

    message = ' '.join(context.args)

    # Получаем всех пользователей
    db.cursor.execute('SELECT user_id FROM users')
    users = db.cursor.fetchall()

    if not users:
        await update.message.reply_text("❌ Нет пользователей для рассылки.")
        return

    sent = 0
    failed = 0

    await update.message.reply_text(f"📢 Начинаю рассылку для {len(users)} пользователей...")

    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user['user_id'],
                text=f"📢 *Сообщение от администратора:*\n\n{message}",
                parse_mode='Markdown'
            )
            sent += 1
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение пользователю {user['user_id']}: {e}")
            failed += 1

        # Небольшая задержка, чтобы не превышать лимиты Telegram
        import asyncio
        await asyncio.sleep(0.1)

    await update.message.reply_text(
        f"✅ Рассылка завершена:\n"
        f"• Отправлено: {sent}\n"
        f"• Не удалось: {failed}"
    )


async def export_applications_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Экспорт заявок в CSV"""
    if not await admin_check(update, context):
        return

    import csv
    import io
    from datetime import datetime

    # Получаем все заявки
    applications = db.get_applications(limit=1000)

    if not applications:
        await update.message.reply_text("❌ Нет заявок для экспорта.")
        return

    # Создаем CSV в памяти
    output = io.StringIO()
    writer = csv.writer(output)

    # Заголовки
    writer.writerow([
        'ID', 'Тип', 'Услуга', 'Статус', 'Имя', 'Телефон',
        'Описание', 'Дата создания', 'Дата обновления', 'Комментарии'
    ])

    # Данные
    for app in applications:
        writer.writerow([
            app['id'],
            get_application_type_name(app['application_type']),
            get_service_name(app['service_type']),
            get_status_name(app['status']),
            app['contact_name'] or app['first_name'],
            app['contact_phone'] or app['user_phone'] or '',
            app['description'] or '',
            format_date(app['created_at']),
            format_date(app['updated_at']),
            app['admin_notes'] or ''
        ])

    # Создаем файл
    filename = f"applications_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    await update.message.reply_document(
        document=io.BytesIO(output.getvalue().encode('utf-8')),
        filename=filename,
        caption=f"📊 Экспорт заявок ({len(applications)} записей)"
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Быстрая статистика"""
    if not await admin_check(update, context):
        return

    # Статистика за сегодня
    db.cursor.execute('''
                      SELECT COUNT(*)                                        as today_apps,
                             SUM(CASE WHEN status = 'new' THEN 1 ELSE 0 END) as today_new
                      FROM applications
                      WHERE DATE (created_at) = DATE ('now')
                      ''')

    today = db.cursor.fetchone()

    # Статистика за вчера
    db.cursor.execute('''
                      SELECT COUNT(*) as yesterday_apps
                      FROM applications
                      WHERE DATE (created_at) = DATE ('now', '-1 day')
                      ''')

    yesterday = db.cursor.fetchone()

    # Всего пользователей
    db.cursor.execute('SELECT COUNT(*) as total_users FROM users')
    users = db.cursor.fetchone()

    message = (
        "📈 *Статистика на сегодня*\n\n"
        f"*Сегодня:*\n"
        f"• Всего заявок: {today['today_apps'] or 0}\n"
        f"• Новых: {today['today_new'] or 0}\n\n"

        f"*Вчера:* {yesterday['yesterday_apps'] or 0} заявок\n\n"

        f"*Всего:*\n"
        f"• Пользователей: {users['total_users'] or 0}\n"
        f"• В базе: {len(db.get_applications())} заявок\n\n"

        "Для детальной статистики используйте /admin"
    )

    await update.message.reply_text(message, parse_mode='Markdown')