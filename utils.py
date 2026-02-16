import re
from datetime import datetime


def validate_phone(phone):
    """Проверка корректности номера телефона"""
    if not phone:
        return False

    # Убираем все символы кроме цифр
    cleaned = re.sub(r'\D', '', phone)

    # Проверяем длину (10-15 цифр)
    if len(cleaned) < 10 or len(cleaned) > 15:
        return False

    # Проверяем код страны (если есть)
    if cleaned.startswith('7') or cleaned.startswith('8'):
        if len(cleaned) != 11:  # Российский номер должен быть 11 цифр
            return False

    return True


def format_phone(phone):
    """Форматирование телефона в читаемый вид"""
    if not phone:
        return ""

    cleaned = re.sub(r'\D', '', phone)

    if len(cleaned) == 11:
        if cleaned.startswith('7') or cleaned.startswith('8'):
            # Российский формат: +7 (XXX) XXX-XX-XX
            return f"+7 ({cleaned[1:4]}) {cleaned[4:7]}-{cleaned[7:9]}-{cleaned[9:]}"

    return cleaned


def format_date(date_str):
    """Форматирование даты"""
    try:
        if isinstance(date_str, str):
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        else:
            dt = date_str

        return dt.strftime("%d.%m.%Y %H:%M")
    except:
        return date_str


def get_service_name(service_code):
    """Получение читаемого названия услуги по коду"""
    services = {
        'expertise': 'Экспертиза строительства',
        'inspection': 'Обследование конструкций',
        'design': 'Архитектурное проектирование',
        'consultation': 'Консультация',
        None: 'Не указана'
    }
    return services.get(service_code, service_code)


def get_application_type_name(app_type):
    """Получение читаемого названия типа заявки"""
    types = {
        'consultation': 'Консультация',
        'request': 'Заявка на услугу',
        'callback': 'Обратный звонок'
    }
    return types.get(app_type, app_type)


def get_status_name(status):
    """Получение читаемого названия статуса"""
    statuses = {
        'new': '🆕 Новая',
        'in_progress': '🔄 В работе',
        'completed': '✅ Завершена',
        'cancelled': '❌ Отменена'
    }
    return statuses.get(status, status)