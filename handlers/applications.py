import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters, CallbackQueryHandler, CommandHandler

from database import db
from utils import validate_phone, format_phone, get_service_name, get_status_name
from keyboards import get_main_reply_keyboard, get_back_to_menu_keyboard

logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
(
    WAITING_SERVICE_TYPE,
    WAITING_DESCRIPTION,
    WAITING_CONTACT_NAME,
    WAITING_CONTACT_PHONE,
    CONFIRM_APPLICATION
) = range(5)


# ================== СОЗДАНИЕ ЗАЯВКИ ==================

async def start_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало создания заявки - с обработкой таймаутов"""
    try:
        # Импорт необходимых модулей
        from handlers.consent import check_consent, get_user_data_status
        from database import db
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        from datetime import datetime
        from telegram.error import TimedOut, NetworkError  # ← ДОБАВЛЯЕМ ОБРАБОТКУ ОШИБОК

        logger.info("=" * 50)
        logger.info("НАЧАЛО СОЗДАНИЯ ЗАЯВКИ")
        logger.info("=" * 50)

        # Определяем тип обновления
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            user = query.from_user
            message = query.message
            source = "callback"
        elif update.message:
            user = update.effective_user
            message = update.message
            source = "command"
        else:
            logger.error("Неизвестный тип обновления")
            return ConversationHandler.END

        logger.info(f"Пользователь: {user.id} ({user.username})")
        logger.info(f"Источник: {source}")

        # Проверяем согласие
        consent_given = check_consent(user.id)
        logger.info(f"Согласие пользователя: {consent_given}")

        if not consent_given:
            # Получаем статус пользователя
            user_status = get_user_data_status(user.id)

            # Создаем клавиатуру
            keyboard = [
                [
                    InlineKeyboardButton("✅ Дать согласие",
                                         callback_data="start_consent"),
                    InlineKeyboardButton("📄 Политика",
                                         callback_data="download_pdf")
                ],
                [
                    InlineKeyboardButton("❌ Отмена",
                                         callback_data="cancel_application")
                ]
            ]

            # Формируем простое сообщение (без ссылок на сайт)
            message_text = (
                "❌ *Согласие на обработку данных отсутствует*\n\n"
                "Для создания заявок необходимо дать согласие.\n\n"
                "Хотите дать согласие?"
            )

            # Пытаемся отправить сообщение с обработкой таймаута
            try:
                await message.reply_text(
                    message_text,
                    parse_mode='Markdown',
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
            except (TimedOut, NetworkError) as e:
                logger.warning(f"Таймаут при отправке сообщения: {e}")
                # Пробуем отправить более простое сообщение
                try:
                    await message.reply_text(
                        "Для создания заявки нужно дать согласие на обработку данных. "
                        "Используйте команду /consent",
                        parse_mode='Markdown'
                    )
                except:
                    pass  # Если и это не получилось, просто логируем

            logger.info("Пользователю предложено дать согласие")
            return ConversationHandler.END

        # ===== ЕСЛИ СОГЛАСИЕ ЕСТЬ =====

        # Очищаем данные предыдущей сессии
        if context.user_data:
            logger.info(f"Очищены данные предыдущей сессии")
            context.user_data.clear()

        # Сохраняем минимальную информацию
        context.user_data.update({
            'user_id': user.id,
            'user_name': user.full_name,
            'start_time': datetime.now().isoformat()
        })

        # Создаем простую клавиатуру (меньше кнопок для уменьшения нагрузки)
        keyboard = [
            [InlineKeyboardButton("🏗 Экспертиза", callback_data="app_service_expertise")],
            [InlineKeyboardButton("🔍 Обследование", callback_data="app_service_inspection")],
            [InlineKeyboardButton("📐 Проектирование", callback_data="app_service_design")],
            [InlineKeyboardButton("❓ Консультация", callback_data="app_service_consultation")],
            [InlineKeyboardButton("❌ Отмена", callback_data="cancel_application")]
        ]

        # Простое сообщение без сложного форматирования
        welcome_msg = (
            f"📝 *Создание заявки*\n\n"
            f"Выберите услугу:\n\n"
            "• 🏗 Экспертиза строительства\n"
            "• 🔍 Обследование конструкций\n"
            "• 📐 Архитектурное проектирование\n"
            "• ❓ Консультация по выбору"
        )

        # Пытаемся отправить с обработкой ошибок
        try:
            await message.reply_text(
                welcome_msg,
                parse_mode='Markdown',
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except (TimedOut, NetworkError) as e:
            logger.warning(f"Таймаут при отправке меню выбора: {e}")

            # Пробуем отправить без форматирования
            try:
                await message.reply_text(
                    "Выберите услугу: Экспертиза, Обследование, Проектирование или Консультация",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
            except Exception as e2:
                logger.error(f"Не удалось отправить даже простое сообщение: {e2}")
                return ConversationHandler.END

        logger.info(f"Пользователю показан выбор услуг. Состояние: WAITING_SERVICE_TYPE")
        return WAITING_SERVICE_TYPE

    except Exception as e:
        logger.error(f"Критическая ошибка в start_application: {e}")

        # Пытаемся отправить сообщение об ошибке
        try:
            if update.callback_query:
                await update.callback_query.message.reply_text(
                    "Ошибка при создании заявки. Попробуйте позже.",
                    parse_mode='Markdown'
                )
        except:
            pass

        return ConversationHandler.END


async def choose_service_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка выбора услуги"""
    query = update.callback_query
    await query.answer()

    service_map = {
        'app_service_expertise': 'expertise',
        'app_service_inspection': 'inspection',
        'app_service_design': 'design',
        'app_service_consultation': 'consultation'
    }

    service_code = service_map.get(query.data)
    if not service_code:
        await query.message.reply_text("Пожалуйста, выберите услугу из списка.")
        return WAITING_SERVICE_TYPE

    # Сохраняем выбранную услугу в контексте
    context.user_data['service_type'] = service_code

    await query.message.reply_text(
        "📋 *Описание задачи*\n\n"
        "Пожалуйста, опишите вашу задачу:\n"
        "• Что нужно сделать?\n"
        "• Где находится объект?\n"
        "• Какие сроки?\n\n"
        "_Можете написать кратко, детали уточним при связи._",
        parse_mode='Markdown'
    )

    return WAITING_DESCRIPTION


async def get_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение описания задачи"""
    description = update.message.text

    if len(description) < 10:
        await update.message.reply_text(
            "Пожалуйста, опишите задачу подробнее (минимум 10 символов)."
        )
        return WAITING_DESCRIPTION

    # Сохраняем описание
    context.user_data['description'] = description

    # Запрашиваем имя
    await update.message.reply_text(
        "👤 *Контактное лицо*\n\n"
        "Укажите ваше имя для обращения:",
        parse_mode='Markdown'
    )

    return WAITING_CONTACT_NAME


async def get_contact_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение имени контактного лица"""
    contact_name = update.message.text.strip()

    if len(contact_name) < 2:
        await update.message.reply_text("Пожалуйста, введите корректное имя.")
        return WAITING_CONTACT_NAME

    context.user_data['contact_name'] = contact_name

    # Запрашиваем телефон
    await update.message.reply_text(
        "📞 *Контактный телефон*\n\n"
        "Укажите номер телефона для связи:\n"
        "_Пример: +7 (912) 345-67-89 или 89123456789_",
        parse_mode='Markdown'
    )

    return WAITING_CONTACT_PHONE


async def get_contact_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение телефона"""
    phone = update.message.text.strip()

    # Валидация телефона
    if not validate_phone(phone):
        await update.message.reply_text(
            "❌ Номер телефона указан некорректно.\n"
            "Пожалуйста, укажите номер в формате:\n"
            "+7 (912) 345-67-89 или 89123456789"
        )
        return WAITING_CONTACT_PHONE

    # Форматируем телефон
    formatted_phone = format_phone(phone)
    context.user_data['contact_phone'] = formatted_phone

    # Показываем сводку для подтверждения
    service_name = get_service_name(context.user_data.get('service_type'))

    summary = (
        f"✅ *Проверьте данные заявки:*\n\n"
        f"*Услуга:* {service_name}\n"
        f"*Описание:* {context.user_data.get('description', 'Не указано')}\n"
        f"*Контактное лицо:* {context.user_data.get('contact_name')}\n"
        f"*Телефон:* {formatted_phone}\n\n"
        f"Всё верно?"
    )

    keyboard = [
        [
            InlineKeyboardButton("✅ Да, отправить заявку", callback_data="confirm_app"),
            InlineKeyboardButton("❌ Нет, исправить", callback_data="restart_app")
        ]
    ]

    await update.message.reply_text(
        summary,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return CONFIRM_APPLICATION


async def confirm_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Подтверждение и сохранение заявки"""
    query = update.callback_query
    await query.answer()

    if query.data == 'restart_app':
        await query.message.reply_text("Давайте начнем заново.")
        return await start_application(update, context)

    # Сохраняем заявку в БД
    user_id = query.from_user.id
    app_id = db.create_application(
        user_id=user_id,
        application_type='request',
        service_type=context.user_data.get('service_type'),
        description=context.user_data.get('description'),
        contact_phone=context.user_data.get('contact_phone'),
        contact_name=context.user_data.get('contact_name')
    )

    if app_id:
        # Отправляем подтверждение пользователю
        service_name = get_service_name(context.user_data.get('service_type'))

        await query.message.edit_text(
            f"🎉 *Заявка №{app_id} принята!*\n\n"
            f"Спасибо за обращение в ООО «Центр экспертизы строительства».\n\n"
            f"*Детали заявки:*\n"
            f"• Услуга: {service_name}\n"
            f"• Контакт: {context.user_data.get('contact_name')}\n"
            f"• Телефон: {context.user_data.get('contact_phone')}\n\n"
            f"Наш менеджер свяжется с вами в ближайшее время.\n\n"
            f"_Вы также можете позвонить нам: +7(342)217-94-94_",
            parse_mode='Markdown'
        )

        # Очищаем данные
        context.user_data.clear()

        # Предлагаем вернуться в меню
        await query.message.reply_text(
            "Чем еще могу помочь?",
            reply_markup=get_main_reply_keyboard()
        )

        # TODO: Отправить уведомление администратору
        # await notify_admin_about_new_application(app_id, context)

    else:
        await query.message.edit_text(
            "❌ Произошла ошибка при сохранении заявки.\n"
            "Пожалуйста, попробуйте позже или свяжитесь с нами по телефону."
        )

    return ConversationHandler.END


async def cancel_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена создания заявки"""
    query = update.callback_query
    if query:
        await query.answer()
        await query.message.edit_text(
            "❌ Создание заявки отменено.",
            reply_markup=get_back_to_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "❌ Создание заявки отменено.",
            reply_markup=get_main_reply_keyboard()
        )

    # Очищаем данные
    context.user_data.clear()

    return ConversationHandler.END


# ================== МОИ ЗАЯВКИ ==================

async def my_applications(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показ заявок пользователя"""
    user_id = update.effective_user.id

    # Получаем заявки пользователя
    applications = db.get_user_applications(user_id)

    if not applications:
        await update.message.reply_text(
            "📭 У вас пока нет заявок.\n\n"
            "Хотите оставить заявку?",
            reply_markup=get_main_reply_keyboard()
        )
        return

    message = "📋 *Ваши заявки:*\n\n"

    for i, app in enumerate(applications, 1):
        service_name = get_service_name(app['service_type'])
        status_name = get_status_name(app['status'])
        created_date = app['created_at'].split()[0] if app['created_at'] else "дата неизвестна"

        message += (
            f"*{i}. Заявка №{app['id']}*\n"
            f"• Услуга: {service_name}\n"
            f"• Статус: {status_name}\n"
            f"• Дата: {created_date}\n"
        )

        if app['admin_notes']:
            message += f"• Комментарий: {app['admin_notes']}\n"

        message += "\n"

    await update.message.reply_text(
        message,
        parse_mode='Markdown',
        reply_markup=get_main_reply_keyboard()
    )


# ================== ЗАКАЗ КОНСУЛЬТАЦИИ ==================

async def quick_consultation_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Быстрая заявка на консультацию"""
    query = update.callback_query
    await query.answer()

    user = query.from_user

    # Создаем заявку на консультацию
    app_id = db.create_application(
        user_id=user.id,
        application_type='consultation',
        service_type='consultation',
        contact_name=user.first_name,
        description="Быстрая заявка на консультацию через бота"
    )

    if app_id:
        await query.message.edit_text(
            f"✅ *Заявка на консультацию №{app_id} принята!*\n\n"
            f"Наш специалист свяжется с вами для уточнения деталей.\n\n"
            f"_Для ускорения вы можете позвонить: +7(342)217-94-94_",
            parse_mode='Markdown'
        )

        # TODO: Уведомление администратору

    else:
        await query.message.edit_text(
            "❌ Ошибка при создании заявки. Попробуйте позже."
        )


# ================== СОЗДАНИЕ CONVERSATION HANDLER ==================

def get_application_conversation_handler():
    """Создание ConversationHandler для заявок"""
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_application, pattern='^create_request$'),
            CallbackQueryHandler(start_application, pattern='^start_application$')
        ],
        states={
            WAITING_SERVICE_TYPE: [
                CallbackQueryHandler(choose_service_type, pattern='^app_service_'),
                CallbackQueryHandler(cancel_application, pattern='^cancel_application$')
            ],
            WAITING_DESCRIPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_description)
            ],
            WAITING_CONTACT_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_contact_name)
            ],
            WAITING_CONTACT_PHONE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_contact_phone)
            ],
            CONFIRM_APPLICATION: [
                CallbackQueryHandler(confirm_application, pattern='^(confirm_app|restart_app)$'),
                CallbackQueryHandler(cancel_application, pattern='^cancel_application$')
            ]
        },
        fallbacks=[
            CommandHandler('cancel', cancel_application),
            CallbackQueryHandler(cancel_application, pattern='^cancel_application$'),
            MessageHandler(filters.COMMAND, cancel_application)
        ],
        allow_reentry=True,
        per_message=True
    )