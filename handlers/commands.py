import os
from telegram import Update
from telegram.ext import ContextTypes
import logging
from keyboards import (
    get_main_inline_keyboard,
    get_services_keyboard,
    get_contacts_keyboard,
    get_consultation_keyboard,
    get_main_reply_keyboard
)

logger = logging.getLogger(__name__)


# ================== ОСНОВНЫЕ КОМАНДЫ ==================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /start"""
    user = update.effective_user

    # Проверяем, дал ли пользователь согласие
    from handlers.consent import check_consent

    if not check_consent(user.id):
        # Если согласия нет, запрашиваем его
        from handlers.consent import show_privacy_policy
        return await show_privacy_policy(update, context)

    # Если согласие есть, показываем обычное меню
    welcome_text = (
        f"🏗️ Здравствуйте, {user.first_name}!\n\n"
        f"Добро пожаловать в *ООО «Центр экспертизы строительства»*.\n\n"
        f"Используйте кнопки ниже для навигации:"
    )

    from keyboards import get_main_inline_keyboard, get_main_reply_keyboard

    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=get_main_inline_keyboard()
    )

    await update.message.reply_text(
        "Или используйте меню внизу экрана:",
        reply_markup=get_main_reply_keyboard()
    )

    welcome_text = (
        f"🏗️ Здравствуйте, {user.first_name}!\n\n"
        f"Добро пожаловать в *ООО «Центр экспертизы строительства»*.\n\n"
        f"*Мы специализируемся на:*\n"
        f"• Независимой строительно-технической экспертизе\n"
        f"• Техническом обследовании конструкций\n"
        f"• Архитектурно-строительном проектировании\n\n"
        f"Используйте кнопки ниже для навигации:"
    )

    # Отправляем приветствие с inline-клавиатурой
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=get_main_inline_keyboard()
    )

    # Также отправляем reply-клавиатуру для удобства
    await update.message.reply_text(
        "Или используйте меню внизу экрана:",
        reply_markup=get_main_reply_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /help"""
    help_text = (
        "🆘 *Помощь по использованию бота*\n\n"
        "*Основные команды:*\n"
        "/start - Перезапустить бота\n"
        "/help - Эта справка\n"
        "/services - Наши услуги\n"
        "/contacts - Контактная информация\n"
        "/privacy - Политика конфиденциальности 📄\n"
        "/consent - Дать согласие на обработку данных\n"
        "/revoke_consent - Отозвать согласие 🔄\n"
        "/delete_my_data - Удалить мои данные 🗑️\n\n"

        "*Для администраторов:*\n"
        "/admin - Панель управления\n"
        "/stats - Статистика\n\n"

        "*По всем вопросам защиты данных:*\n"
        "📞 +7(342)217-94-94\n"
        "📧 expertstroitel@yandex.ru"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown', disable_web_page_preview=True)


# ================== ИНФОРМАЦИОННЫЕ КОМАНДЫ ==================

async def services_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /services"""
    await show_services(update.message)


async def show_services(message):
    """Показывает услуги (используется и для команды и для callback)"""
    services_text = (
        "🔧 *Наши профессиональные услуги:*\n\n"

        "🏗 *1. Независимая строительно-техническая экспертиза*\n\n"     
        "🔍 *2. Техническое обследование конструкций*\n\n"
        "📐 *3. Архитектурно-строительное проектирование*"
    )
    await message.reply_text(
        services_text,
        parse_mode='Markdown',
        reply_markup=get_services_keyboard()
    )


async def contacts_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /contacts"""
    await show_contacts(update.message)


async def show_contacts(message):
    """Показывает контакты (используется и для команды и для callback)"""
    contacts_text = (
        "📞 *Контактная информация*\n\n"
        "*Компания:* ООО «Центр экспертизы строительства»\n"
        "*Телефон:* `+7(342)217-94-94`\n"
        "*Email:* expertstroitel@yandex.ru\n"
        "*Сайт:* https://expert-stroitel.ru\n"
        "*Адрес:* г. Пермь, ул. Советская, д. 68, оф.10\n\n"
        "*График работы:*\n"
        "Пн-Пт: 10:00 - 18:00\n"
        "Сб-Вс: выходной\n\n"
        "*Выберите действие:*"
    )
    await message.reply_text(
        contacts_text,
        parse_mode='Markdown',
        reply_markup=get_contacts_keyboard(),
        disable_web_page_preview=True
    )


async def all_contacts_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает все контакты развернуто"""
    all_contacts_text = (
        "📋 *Все контакты ООО «Центр экспертизы строительства»*\n\n"

        "📞 *Телефоны:*\n"
        "• Основной: `+7(342)217-94-94`\n"
        "• Мобильный: `+7 (XXX) XXX-XX-XX` (менеджер)\n\n"

        "📧 *Электронная почта:*\n"
        "• Общий: expertstroitel@yandex.ru\n"
        
        "🌐 *Онлайн:*\n"
        "• Сайт: https://expert-stroitel.ru\n"
        "• Telegram: @ces_konsultant_bot\n\n"

        "🏢 *Юридический адрес:*\n"
        "г. Пермь, ул. Советская, д. 68, офис 10\n"
        "Почтовый индекс: 614000\n\n"

        "🕐 *Режим работы:*\n"
        "• Понедельник-Пятница: 10:00 - 18:00\n"
        "• Обед: 13:00 - 14:00\n"
        "• Суббота-Воскресенье: выходной\n\n"

        "📍 *Как добраться:*\n"
        "• Общественный транспорт: ост. 'Сквер Уральских Добровольцев'\n"
        "• Парковка: бесплатная перед зданием\n"
        "• Подъезд: вход со стороны сквера Уральских Добровольцев, цокольный этаж\n\n"

        "*Для быстрой связи используйте кнопки ниже:*"
    )

    # Создаем расширенную клавиатуру
    keyboard = [
        [
            InlineKeyboardButton("📱 Позвонить", callback_data="show_phone_smart"),
            InlineKeyboardButton("📧 Написать email", url="mailto:expertstroitel@yandex.ru")
        ],
        [
            InlineKeyboardButton("🗺️ Яндекс Карты", url="https://yandex.ru/maps/-/CDuQvFqo"),
            InlineKeyboardButton("📍 2GIS", url="https://2gis.ru/perm/search/ул.%20Советская%2C%2068")
        ],
        [

            InlineKeyboardButton("✈️ Telegram", url="https://t.me/ces_konsultant_bot")
        ],
        [InlineKeyboardButton("← Главное меню", callback_data="main_menu")],
    ]

    await update.message.reply_text(
        all_contacts_text,
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )


# ================== ДОПОЛНИТЕЛЬНЫЕ КОМАНДЫ ==================

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /about или текста 'О компании'"""
    about_text = (
        "🏢 *О компании*\n\n"
        "*ООО «Центр экспертизы строительства»* — ведущая компания в Пермском крае, "
        "специализирующаяся на независимой экспертизе и проектировании.\n\n"

        "*Наша миссия:* обеспечение безопасности, качества и надежности строительных объектов "
        "через профессиональную экспертизу и проектные решения.\n\n"

        "*Преимущества:*\n"
        "✅ Более 10 лет опыта\n"
        "✅ Команда сертифицированных экспертов\n"
        "✅ Современное оборудование для диагностики\n"
        "✅ Полный цикл услуг\n"
        "✅ Работаем с юридическими и физическими лицами\n\n"

        "*Лицензии и сертификаты:*\n"
        "• Член СРО проектировщиков\n"
        "• Аттестаты соответствия\n\n"

        "_Доверьте экспертизу профессионалам!_"
    )
    photo_path = os.path.join("photos", "ces-maket.png")
    try:
        await update.message.reply_photo(
            photo=open(photo_path, 'rb'),
            caption=about_text,
            parse_mode='Markdown'
        )
    except FileNotFoundError:
        logger.warning(f"Фото не найдено по пути: {photo_path}")
        await update.message.reply_text(about_text, parse_mode='Markdown')


async def consultation_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды заказа консультации"""
    consultation_text = (
        "🛠 *Заказ консультации*\n\n"
        "Наши специалисты готовы ответить на ваши вопросы:\n\n"
        "• Подробно рассказать об услугах\n"
        "• Рассчитать предварительную стоимость\n"
        "• Проконсультировать по документации\n"
        "• Записать на выезд специалиста\n\n"
        "Мы перезвоним вам в течение 30 минут в рабочее время.\n\n"
        "Желаете заказать консультацию?"
    )
    await update.message.reply_text(
        consultation_text,
        parse_mode='Markdown',
        reply_markup=get_consultation_keyboard()
    )


async def request_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды оставить заявку"""
    request_text = (
        "📄 *Оформление заявки*\n\n"
        "Для оформления официальной заявки на услугу:\n\n"
        "1. Опишите ваш объект\n"
        "2. Укажите необходимые услуги\n"
        "3. Прикрепите документы (при наличии)\n"
        "4. Укажите контактные данные\n\n"
        "Мы подготовим коммерческое предложение в течение 3 рабочих дней.\n\n"
        "Эта функция находится в разработке и будет доступна в ближайшее время."
    )
    await update.message.reply_text(
        request_text,
        parse_mode='Markdown'
    )