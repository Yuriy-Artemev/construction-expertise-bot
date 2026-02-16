import logging
import os
import sys

# ВАЖНО: Сначала импортируем все из telegram.ext
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ConversationHandler
from telegram.error import TimedOut, NetworkError

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logging.getLogger('httpx').setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# ================== ДИАГНОСТИКА ==================
logger.info("=" * 60)
logger.info("ДИАГНОСТИКА ИМПОРТОВ")
logger.info("=" * 60)

# Добавляем текущую директорию в sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
    logger.info(f"Добавлен в sys.path: {current_dir}")

# ================== ИМПОРТ КОНФИГУРАЦИИ ==================
try:
    from config import BOT_TOKEN, REQUEST_TIMEOUT
    logger.info("✅ config.py импортирован успешно")
except ImportError as e:
    logger.error(f"❌ Ошибка импорта config.py: {e}")
    sys.exit(1)

# ================== ИМПОРТ ОСНОВНЫХ ОБРАБОТЧИКОВ ==================
try:
    from handlers.commands import (
        start_command, help_command, services_command,
        contacts_command, about_command, consultation_command,
        request_command, show_services, show_contacts, all_contacts_command
    )
    logger.info("✅ handlers.commands импортирован успешно")
except ImportError as e:
    logger.error(f"❌ Ошибка импорта handlers.commands: {e}")
    sys.exit(1)

# ================== ИМПОРТ КЛАВИАТУР ==================
try:
    from keyboards import get_main_reply_keyboard
    logger.info("✅ keyboards импортирован успешно")
except ImportError as e:
    logger.error(f"❌ Ошибка импорта keyboards: {e}")
    sys.exit(1)

# ================== ИМПОРТ СИСТЕМЫ ЗАЯВОК ==================
APPLICATIONS_ENABLED = False
try:
    logger.info("Попытка импорта handlers.applications...")
    from handlers.applications import (
        get_application_conversation_handler,
        my_applications,
        quick_consultation_request
    )
    APPLICATIONS_ENABLED = True
    logger.info("✅ Система заявок импортирована успешно")
except ImportError as e:
    logger.error(f"❌ Ошибка импорта системы заявок: {e}")
    APPLICATIONS_ENABLED = False

# ================== ИМПОРТ АДМИН-ПАНЕЛИ ==================
ADMIN_ENABLED = False
try:
    logger.info("Попытка импорта handlers.admin...")
    from handlers.admin import (
        admin_panel, admin_callback_handler,
        broadcast_command, export_applications_command, stats_command
    )
    ADMIN_ENABLED = True
    logger.info("✅ Админ-панель импортирована успешно")
except ImportError as e:
    logger.error(f"❌ Ошибка импорта админ-панели: {e}")
    ADMIN_ENABLED = False

# ================== ИМПОРТ СИСТЕМЫ СОГЛАСИЯ ==================
try:
    from handlers.consent import get_consent_handlers
    CONSENT_ENABLED = True
    logger.info("✅ Система согласия импортирована успешно")
except ImportError as e:
    CONSENT_ENABLED = False
    logger.warning(f"Система согласия отключена: {e}")

logger.info("=" * 60)
logger.info(f"Система заявок: {'АКТИВНА' if APPLICATIONS_ENABLED else 'ОТКЛЮЧЕНА'}")
logger.info(f"Админ-панель: {'АКТИВНА' if ADMIN_ENABLED else 'ОТКЛЮЧЕНА'}")
logger.info(f"Система согласия: {'АКТИВНА' if CONSENT_ENABLED else 'ОТКЛЮЧЕНА'}")
logger.info("=" * 60)

# ================== ОБРАБОТЧИКИ ==================

async def callback_handler(update, context):
    """Обработчик нажатий на inline-кнопки"""
    # Импорт необходимых функций в начале
    from handlers.consent import (
        privacy_policy_command,
        consent_command,
        delete_my_data,
        download_pdf
    )
    from keyboards import get_settings_keyboard
    from handlers.commands import start_command
    from config import ADMIN_IDS

    try:
        query = update.callback_query

        # Пытаемся ответить на callback
        try:
            await query.answer()
        except Exception as answer_error:
            logger.warning(f"Не удалось ответить на callback: {answer_error}")
            # Продолжаем выполнение, даже если не смогли ответить

        user = query.from_user
        logger.info(f"Пользователь {user.id} нажал: {query.data}")

        # ========== ПЕРВЫМИ - КНОПКИ СИСТЕМЫ ЗАЯВОК ==========
        # Они должны быть переданы ConversationHandler
        # if (query.data.startswith('app_service_') or
        #         query.data in ['confirm_app', 'restart_app', 'cancel_application'] or
        #         query.data == 'create_request' or
        #         query.data == 'start_application'):
        #     logger.info(f"Кнопка системы заявок '{query.data}' - пропускаем для ConversationHandler")
        #     return  # ConversationHandler обработает этот callback

        # ========== ВТОРЫМИ - СПЕЦИФИЧНЫЕ КНОПКИ ==========

        # Кнопки настроек и приватности
        if query.data == "show_privacy":
            fake_update = Update(update.update_id, message=query.message)
            await privacy_policy_command(fake_update, context)
            return

        elif query.data == "manage_consent":
            fake_update = Update(update.update_id, message=query.message)
            await consent_command(fake_update, context)
            return

        elif query.data == "delete_data_request":
            fake_update = Update(update.update_id, message=query.message)
            await delete_my_data(fake_update, context)
            return

        elif query.data == "download_pdf":
            await download_pdf(update, context)
            return

        elif query.data == "settings":
            await query.message.reply_text(
                "⚙️ *Настройки и приватность*\n\n"
                "Управление вашими данными и настройками:",
                parse_mode='Markdown',
                reply_markup=get_settings_keyboard()
            )
            return

        elif query.data == "start_consent":
            from handlers.consent import show_privacy_policy
            await show_privacy_policy(update, context)
            return

        # ========== ТРЕТЬИМИ - ОБЩИЕ КНОПКИ МЕНЮ ==========

        if query.data == "main_menu":
            fake_update = Update(update.update_id, message=query.message)
            await start_command(fake_update, context)
            return

        elif query.data == "services":
            await show_services(query.message)
            return

        elif query.data == "contacts":
            await show_contacts(query.message)
            return

        elif query.data == "service_expertise":
            await query.message.reply_text(
                "🏗 *Экспертиза строительства*\n\n"
                "Полный комплекс независимой строительно-технической экспертизы:\n\n"
                "• Экспертиза качества строительных работ\n"
                "• Оценка сметной документации\n"
                "• Анализ дефектов и несоответствий\n"
                "• Судебная строительная экспертиза\n"
                "• Проверка проектной документации\n\n"
                "_Для подробной консультации нажмите 'Заказать консультацию'_",
                parse_mode='Markdown'
            )
            return

        elif query.data == "service_inspection":
            await query.message.reply_text(
                "🔍 *Обследование конструкций*\n\n"
                "Полный комплекс работ по обследованию:\n\n"
                "• Обследование зданий и сооружений\n"
                "• Оценка технического состояния\n"
                "• Мониторинг несущих конструкций\n"
                "• Диагностика фундаментов\n"
                "• Обследование после ЧП\n\n"
                "_Для подробной консультации нажмите 'Заказать консультацию'_",
                parse_mode='Markdown'
            )
            return

        elif query.data == "service_design":
            await query.message.reply_text(
                "📐 *Архитектурное проектирование*\n\n"
                "Полный комплекс работ по проектированию:\n\n"
                "• Разработка проектной документации\n"
                "• Реконструкция и перепланировка\n"
                "• Авторский надзор\n"
                "• Проектирование инженерных систем\n"
                "• Согласование проектов\n\n"
                "_Для подробной консультации нажмите 'Заказать консультацию'_",
                parse_mode='Markdown'
            )
            return

        elif query.data == "request_consultation":
            if APPLICATIONS_ENABLED:
                await quick_consultation_request(update, context)
            else:
                await consultation_command(update, context)
            return

        elif query.data == "confirm_consultation":
            user = query.from_user
            await query.message.reply_text(
                "✅ *Заявка на консультацию принята!*\n\n"
                "Наш менеджер свяжется с вами в ближайшее время.\n\n"
                "*Для ускорения:*\n"
                "• Позвоните: +7(342)217-94-94\n"
                "• Напишите: expertstroitel@yandex.ru",
                parse_mode='Markdown'
            )

            # Уведомление админу
            admin_message = (
                "🆕 *Новая заявка на консультацию*\n\n"
                f"👤 *Пользователь:* {user.full_name}\n"
                f"🆔 ID: `{user.id}`\n"
                f"📅 *Время:* {query.message.date.strftime('%Y-%m-%d %H:%M')}\n\n"
                f"[Написать пользователю](tg://user?id={user.id})"
            )

            for admin_id in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        chat_id=admin_id,
                        text=admin_message,
                        parse_mode='Markdown',
                        disable_web_page_preview=True
                    )
                except Exception as e:
                    logger.error(f"Не удалось уведомить админа {admin_id}: {e}")
            return

        elif query.data == "my_applications":
            if APPLICATIONS_ENABLED:
                fake_update = Update(update.update_id, message=query.message)
                await my_applications(fake_update, context)
            else:
                await query.message.reply_text(
                    "📋 *Мои заявки*\n\n"
                    "Система заявок временно недоступна.\n"
                    "Информацию о ваших заявках можно получить:\n"
                    "📞 +7(342)217-94-94\n"
                    "📧 expertstroitel@yandex.ru",
                    parse_mode='Markdown'
                )
            return

        # Обработка кнопок контактов
        elif query.data == "show_email":
            await query.message.reply_text(
                "📧 *Электронная почта:*\n"
                "expertstroitel@yandex.ru\n\n"
                "Отправьте нам письмо для консультации.",
                parse_mode='Markdown'
            )
            return

        elif query.data == "call_phone":
            await query.message.reply_text(
                "📞 *Контактный телефон:*\n"
                "+7(342)217-94-94\n\n"
                "*График работы:*\n"
                "Пн-Пт: 10:00 - 18:00\n"
                "Сб-Вс: выходной",
                parse_mode='Markdown'
            )
            return

        elif query.data == "telegram":
            await query.message.reply_text(
                "✉️ *Telegram для связи:*\n"
                "@expertstroitel\n\n"
                "Напишите нам в Telegram для быстрой консультации.",
                parse_mode='Markdown'
            )
            return

        # ========== ЕСЛИ CALLBACK НЕ ОБРАБОТАН ==========
        logger.warning(f"Неизвестный callback_data: {query.data}")
        await query.message.reply_text(
            "❌ *Неизвестная команда*\n\n"
            "Используйте кнопки меню или команду /help для справки.",
            parse_mode='Markdown'
        )

    except Exception as e:
        logger.error(f"Ошибка в callback_handler: {e}")
        import traceback
        traceback.print_exc()

        # Пытаемся отправить сообщение об ошибке
        try:
            if update.callback_query:
                await update.callback_query.message.reply_text(
                    "❌ *Произошла ошибка*\n\n"
                    "Пожалуйста, попробуйте еще раз или используйте команду /start",
                    parse_mode='Markdown'
                )
        except:
            pass


async def text_message_handler(update, context):
    """Обработчик текстовых сообщений"""
    try:
        text = update.message.text

        if text in ['📋 Наши услуги', 'услуги']:
            await services_command(update, context)

        elif text in ['📞 Контакты', 'контакты']:
            await contacts_command(update, context)

        elif text in ['🛠 Заказать консультацию', 'консультация']:
            # Временно отключаем сложную логику
            await consultation_command(update, context)

        elif text in ['📄 Оставить заявку', 'заявка']:
            if APPLICATIONS_ENABLED:
                from handlers.applications import start_application
                return await start_application(update, context)
            else:
                await request_command(update, context)

        elif text in ['ℹ️ О компании', 'о компании']:
            await about_command(update, context)

        elif text in ['🔒 Политика конфиденциальности', 'политика', 'конфиденциальность']:
            from handlers.consent import privacy_policy_command
            await privacy_policy_command(update, context)

        elif text in ['🔒 Согласие на обработку данных', 'согласие']:
            from handlers.consent import consent_command
            await consent_command(update, context)

        else:
            await update.message.reply_text(
                "Используйте кнопки меню или команды.\n"
                "Для справки: /help",
                reply_markup=get_main_reply_keyboard()
            )

    except Exception as e:
        logger.error(f"Ошибка в text_message_handler: {e}")


async def applications_callback_handler(update, context):
    """Обработчик callback'ов системы заявок"""
    query = update.callback_query

    try:
        await query.answer()
    except:
        pass

    user = query.from_user
    logger.info(f"[Заявки] Пользователь {user.id} нажал: {query.data}")

    # Импортируем функции из applications
    from handlers.applications import (
        choose_service_type,
        confirm_application,
        cancel_application
    )

    fake_update = Update(
        update.update_id,
        callback_query=query
    )

    if query.data.startswith('app_service_'):
        await choose_service_type(fake_update, context)
    elif query.data == 'confirm_app':
        await confirm_application(fake_update, context)
    elif query.data == 'cancel_application':
        await cancel_application(fake_update, context)
    elif query.data == 'create_request':
        from handlers.applications import start_application
        await start_application(fake_update, context)


async def error_handler(update, context):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}")


# ================== ОСНОВНАЯ ФУНКЦИЯ ==================

def main():
    """Запуск бота"""

    if not BOT_TOKEN:
        logger.error("Токен не найден!")
        return

    try:
        # Создаем Application
        application = Application.builder() \
            .token(BOT_TOKEN) \
            .read_timeout(REQUEST_TIMEOUT) \
            .write_timeout(REQUEST_TIMEOUT) \
            .connect_timeout(REQUEST_TIMEOUT) \
            .pool_timeout(REQUEST_TIMEOUT) \
            .get_updates_read_timeout(REQUEST_TIMEOUT) \
            .build()

        # Основные команды
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("services", services_command))
        application.add_handler(CommandHandler("contacts", contacts_command))
        application.add_handler(CommandHandler("about", about_command))
        application.add_handler(CommandHandler("consultation", consultation_command))
        application.add_handler(CommandHandler("request", request_command))
        application.add_handler(CommandHandler("allcontacts", all_contacts_command))

        # ===== РЕГИСТРАЦИЯ ОБРАБОТЧИКОВ СОГЛАСИЯ =====
        if CONSENT_ENABLED:
            for handler in get_consent_handlers():
                application.add_handler(handler)

        # ===== РЕГИСТРАЦИЯ АДМИН-ОБРАБОТЧИКОВ =====
        if ADMIN_ENABLED:
            application.add_handler(CommandHandler("stats", stats_command))
            application.add_handler(CommandHandler("admin", admin_panel))
            application.add_handler(CommandHandler("broadcast", broadcast_command))
            application.add_handler(CommandHandler("export", export_applications_command))
            application.add_handler(CallbackQueryHandler(
                admin_callback_handler,
                pattern="^admin_|^view_app_|^app_status_|^call_user_|^add_note_"
            ))

        # ===== ВАЖНО: ConversationHandler ДОЛЖЕН БЫТЬ ПЕРЕД общим CallbackQueryHandler =====
        if APPLICATIONS_ENABLED:
            application.add_handler(CommandHandler("myapplications", my_applications))
            application.add_handler(get_application_conversation_handler())
            logger.info("✅ ConversationHandler для заявок зарегистрирован")

        application.add_handler(CallbackQueryHandler(
            applications_callback_handler,
            pattern="^app_service_|^confirm_app$|^cancel_application$|^create_request$"
        ))

        # ===== ОБЩИЙ CALLBACK HANDLER - РЕГИСТРИРУЕТСЯ ПОСЛЕ ConversationHandler =====
        application.add_handler(CallbackQueryHandler(callback_handler))
        logger.info("✅ Общий CallbackQueryHandler зарегистрирован")

        # ===== ТЕКСТОВЫЕ ОБРАБОТЧИКИ =====
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))

        # ===== ОБРАБОТЧИК ОШИБОК =====
        application.add_error_handler(error_handler)

        # Запуск
        logger.info("Бот запускается...")
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )

    except KeyboardInterrupt:
        logger.info("Бот остановлен")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()