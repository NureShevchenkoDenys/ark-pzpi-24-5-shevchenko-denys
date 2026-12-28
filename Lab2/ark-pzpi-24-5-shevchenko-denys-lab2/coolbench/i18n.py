"""Локалізація повідомлень, одиниць вимірювання та порядку сортування."""

from __future__ import annotations

from flask import g, has_request_context, request

DEFAULT_LOCALE = "uk"
SUPPORTED_LOCALES = ("uk", "en")
UKRAINIAN_ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"

MESSAGES = {
    "uk": {
        "error.not_found": "Об'єкт не знайдено.",
        "error.bad_request": "Некоректний запит.",
        "error.internal": "Внутрішня помилка сервера.",
        "error.constraint_violation": "Операція порушує цілісність даних.",
        "error.field_required": "Поле «{field}» є обов'язковим.",
        "error.field_invalid": "Поле «{field}» має неприпустиме значення.",
        "error.credentials_invalid": "Неправильна адреса або пароль.",
        "error.token_invalid": "Потрібно увійти в систему.",
        "error.device_key_invalid": "Ключ пристрою недійсний.",
        "error.role_insufficient": "Недостатньо повноважень.",
        "error.email_taken": "Користувач із такою адресою вже існує.",
        "error.consent_required": "Потрібна згода на обробку персональних даних.",
        "error.profile_not_approved": "Профіль охолодження не погоджено.",
        "error.profile_locked": "Погоджений профіль змінювати не можна.",
        "error.stand_busy": "На стенді вже є незавершене випробування.",
        "error.run_state_invalid": "Дія неможлива для поточного стану випробування.",
        "error.not_enough_data": "Недостатньо вимірювань для аналізу.",
        "error.runs_incompatible": "Порівнювати можна лише випробування одного стенда.",
        "error.last_administrator": "Не можна вилучити останнього адміністратора.",
        "error.backup_invalid": "Файл резервної копії пошкоджено або не знайдено.",
        "error.import_invalid": "Файл імпорту має неправильну структуру.",
        "alert.overheat": "Перегрівання стенда",
        "alert.condensation": "Ризик утворення конденсату",
        "alert.fan_stall": "Вентилятор не обертається",
        "advice.best": "Рекомендовано профіль «{profile}»: інтегральна оцінка "
        "{score:.2f}, середня потужність {power:.2f} Вт, похибка {error:.2f} {unit}.",
        "advice.saving": "Порівняно з профілем «{profile}» економія енергії "
        "становить {saving:.1f} %.",
        "advice.single": "Для порівняння потрібні щонайменше два різні профілі.",
    },
    "en": {
        "error.not_found": "Object not found.",
        "error.bad_request": "Bad request.",
        "error.internal": "Internal server error.",
        "error.constraint_violation": "The operation violates data integrity.",
        "error.field_required": "Field '{field}' is required.",
        "error.field_invalid": "Field '{field}' has an invalid value.",
        "error.credentials_invalid": "Invalid e-mail or password.",
        "error.token_invalid": "Authentication is required.",
        "error.device_key_invalid": "The device key is invalid.",
        "error.role_insufficient": "Insufficient permissions.",
        "error.email_taken": "A user with this e-mail already exists.",
        "error.consent_required": "Consent to personal data processing is required.",
        "error.profile_not_approved": "The cooling profile is not approved.",
        "error.profile_locked": "An approved profile cannot be changed.",
        "error.stand_busy": "The stand already has an unfinished test run.",
        "error.run_state_invalid": "The action is not allowed in the current state.",
        "error.not_enough_data": "Not enough measurements for analysis.",
        "error.runs_incompatible": "Only runs of the same stand can be compared.",
        "error.last_administrator": "The last administrator cannot be removed.",
        "error.backup_invalid": "The backup file is damaged or missing.",
        "error.import_invalid": "The import file has an invalid structure.",
        "alert.overheat": "Stand overheating",
        "alert.condensation": "Condensation risk",
        "alert.fan_stall": "The fan is not rotating",
        "advice.best": "Recommended profile '{profile}': overall score {score:.2f}, "
        "average power {power:.2f} W, error {error:.2f} {unit}.",
        "advice.saving": "Compared with profile '{profile}', the energy saving "
        "is {saving:.1f} %.",
        "advice.single": "At least two different profiles are needed to compare.",
    },
}


def current_locale() -> str:
    """Визначає мову: налаштування користувача, потім заголовок запиту."""
    if not has_request_context():
        return DEFAULT_LOCALE
    user = g.get("user")
    if user is not None:
        return user.locale
    return request.accept_languages.best_match(SUPPORTED_LOCALES) or DEFAULT_LOCALE


def translate(key: str, **parameters: object) -> str:
    """Повертає повідомлення поточною мовою."""
    return MESSAGES[current_locale()][key].format(**parameters)


def is_imperial() -> bool:
    """Повідомляє, чи обрав користувач американську систему мір."""
    user = g.get("user") if has_request_context() else None
    return user is not None and user.unit_system == "imperial"


def temperature_unit() -> str:
    return "°F" if is_imperial() else "°C"


def localize_temperature(celsius: float) -> float:
    """Перетворює абсолютну температуру на одиниці користувача."""
    value = celsius * 9 / 5 + 32 if is_imperial() else celsius
    return round(value, 2)


def localize_temperature_difference(kelvins: float) -> float:
    """Перетворює різницю температур, для якої зсув шкали не потрібен."""
    return round(kelvins * 9 / 5 if is_imperial() else kelvins, 2)


def alphabetical_key(text: str) -> list[tuple[int, int]]:
    """Ключ сортування за українською абеткою, а не за кодами символів."""
    key = []
    for char in text.lower():
        position = UKRAINIAN_ALPHABET.find(char)
        # Цифри та латиниця стоять перед кирилицею.
        key.append((1, position) if position >= 0 else (0, ord(char)))
    return key
