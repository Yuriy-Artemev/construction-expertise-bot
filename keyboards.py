from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

# ================== INLINE КЛАВИАТУРЫ ==================

def get_main_inline_keyboard():
    """Inline-клавиатура для главного меню"""
    keyboard = [
        [InlineKeyboardButton("📋 Наши услуги", callback_data="services")],
        [InlineKeyboardButton("📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton("🛠 Заказать консультацию", callback_data="request_consultation")],
        [InlineKeyboardButton("📄 Оставить заявку", callback_data="create_request")],
        [InlineKeyboardButton("📋 Мои заявки", callback_data="my_applications")],
        [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_limited_keyboard():
    """Клавиатура для пользователей без согласия"""
    keyboard = [
        ["📋 Наши услуги", "📞 Контакты"],
        ["ℹ️ О компании", "🔒 Политика конфиденциальности"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, input_field_placeholder="Выберите действие...")

def get_services_keyboard():
    """Inline-клавиатура для услуг"""
    keyboard = [
        [InlineKeyboardButton("🏗 Экспертиза строительства", callback_data="service_expertise")],
        [InlineKeyboardButton("🔍 Обследование конструкций", callback_data="service_inspection")],
        [InlineKeyboardButton("📐 Архитектурное проектирование", callback_data="service_design")],
        [InlineKeyboardButton("← Назад в меню", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_contacts_keyboard():
    """Inline-клавиатура для контактов - работает на всех устройствах"""
    keyboard = [
        [
            # Умная кнопка телефона
            InlineKeyboardButton("📞 Позвонить", callback_data="call_phone"),
            InlineKeyboardButton("📧 Email", callback_data="show_email")
        ],
        [
            InlineKeyboardButton("🌐 Сайт компании", url="https://expert-stroitel.ru"),
            InlineKeyboardButton("🗺️ Адрес на карте", url="https://yandex.ru/maps/50/perm/?text=Пермь,+ул.+Советская,+68")
        ],
        [InlineKeyboardButton("← Назад в меню", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_phone_smart_keyboard():
    """Клавиатура с вариантами для звонка - показывает и номер и ссылку"""
    keyboard = [
        [
            # Ссылка tel: для мобильных устройств
            InlineKeyboardButton("📱 Набрать номер", callback_data="call_phone")
        ],
        [
            # Альтернатива для Telegram
            # InlineKeyboardButton("💬 WhatsApp", url="https://wa.me/73422179494"),
            InlineKeyboardButton("✉️ Telegram", callback_data="telegram")
        ],
        [InlineKeyboardButton("← Назад к контактам", callback_data="contacts")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_consultation_keyboard():
    """Клавиатура для заказа консультации"""
    keyboard = [
        [InlineKeyboardButton("✅ Да, заказать консультацию", callback_data="confirm_consultation")],
        [InlineKeyboardButton("← Назад", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_to_menu_keyboard():
    """Простая клавиатура с кнопкой назад"""
    keyboard = [
        [InlineKeyboardButton("← Назад в меню", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_settings_keyboard():
    """Клавиатура настроек и приватности"""
    keyboard = [
        [InlineKeyboardButton("🔒 Политика конфиденциальности", callback_data="show_privacy")],
        [InlineKeyboardButton("✅ Управление согласием", callback_data="manage_consent")],
        [InlineKeyboardButton("🗑️ Удалить мои данные", callback_data="delete_data_request")],
        [InlineKeyboardButton("📋 Мои заявки", callback_data="my_applications")],
        [InlineKeyboardButton("← Назад в меню", callback_data="main_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

# ================== REPLY КЛАВИАТУРЫ ==================

def get_main_reply_keyboard():
    """Основная reply-клавиатура"""
    keyboard = [
        ["📋 Наши услуги", "📞 Контакты"],
        ["🛠 Заказать консультацию", "📄 Оставить заявку"],
        ["ℹ️ О компании"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, input_field_placeholder="Выберите действие...")

def get_request_contact_keyboard():
    """Клавиатура для запроса контакта"""
    keyboard = [
        [KeyboardButton("📱 Отправить контакт", request_contact=True)],
        ["Отмена"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)