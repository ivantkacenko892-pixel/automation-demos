"""All texts the bot says, in English, German and Ukrainian."""

from __future__ import annotations

from datetime import date, datetime
from typing import Dict

LOCALES: Dict[str, Dict[str, object]] = {
    "en": {
        "weekdays": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
        "months": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        "day_format": "{weekday} {day} {month}",
        "minutes": "min",
        "welcome": "Hello{greeting_name}! I'm the booking assistant of {salon}. You can book a visit in a few taps - no calls, no waiting.",
        "menu_prompt": "How can I help?",
        "menu_book": "Book a visit",
        "menu_my": "My bookings",
        "choose_service": "What would you like to book?",
        "choose_day": "{service}: pick a day.",
        "choose_time": "{service}, {day}: pick a time.",
        "no_days": "Sorry, there are no free times for {service} in the next {days} days. Please call the salon.",
        "confirm": "Please confirm your booking:\n{service} - {price}\n{when}",
        "yes": "Yes, book it",
        "no": "No, cancel",
        "booked": "Done! {service}, {when}.\nI will remind you before your visit. See you at {salon}!",
        "slot_taken": "Sorry, that time has just been taken.",
        "aborted": "Okay, nothing was booked.",
        "no_bookings": "You have no upcoming bookings.",
        "your_bookings": "Your upcoming bookings:",
        "cancel": "Cancel {when}",
        "cancelled": "Cancelled: {service}, {when}. The time is free again.",
        "cancel_failed": "I could not find that booking - it may already be cancelled.",
        "back": "Back",
        "unknown": "I did not understand that. Please use the buttons.",
        "restart": "Let's start again.",
        "help": "I can book a visit, show your bookings and cancel them.\n/book - book a visit\n/my - my bookings",
        "reminder": "Reminder: {service} at {salon}, {when}.\nTo cancel, send /my.",
        "owner_new": "New booking: {client}, {service}, {when}",
        "owner_cancelled": "Cancelled: {client}, {service}, {when}",
    },
    "de": {
        "weekdays": ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"),
        "months": ("Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"),
        "day_format": "{weekday} {day}. {month}",
        "minutes": "Min.",
        "welcome": "Hallo{greeting_name}! Ich bin der Buchungsassistent von {salon}. Sie können in wenigen Klicks einen Termin buchen - ohne Anruf, ohne Warten.",
        "menu_prompt": "Wie kann ich helfen?",
        "menu_book": "Termin buchen",
        "menu_my": "Meine Termine",
        "choose_service": "Was möchten Sie buchen?",
        "choose_day": "{service}: Bitte wählen Sie einen Tag.",
        "choose_time": "{service}, {day}: Bitte wählen Sie eine Uhrzeit.",
        "no_days": "Leider gibt es für {service} in den nächsten {days} Tagen keine freien Termine. Bitte rufen Sie den Salon an.",
        "confirm": "Bitte bestätigen Sie Ihre Buchung:\n{service} - {price}\n{when}",
        "yes": "Ja, buchen",
        "no": "Nein, abbrechen",
        "booked": "Erledigt! {service}, {when}.\nIch erinnere Sie vor Ihrem Termin. Bis bald bei {salon}!",
        "slot_taken": "Leider wurde dieser Termin gerade vergeben.",
        "aborted": "In Ordnung, es wurde nichts gebucht.",
        "no_bookings": "Sie haben keine anstehenden Termine.",
        "your_bookings": "Ihre anstehenden Termine:",
        "cancel": "Stornieren: {when}",
        "cancelled": "Storniert: {service}, {when}. Der Termin ist wieder frei.",
        "cancel_failed": "Ich konnte diesen Termin nicht finden - vielleicht wurde er schon storniert.",
        "back": "Zurück",
        "unknown": "Das habe ich nicht verstanden. Bitte nutzen Sie die Schaltflächen.",
        "restart": "Fangen wir noch einmal an.",
        "help": "Ich kann Termine buchen, anzeigen und stornieren.\n/book - Termin buchen\n/my - meine Termine",
        "reminder": "Erinnerung: {service} bei {salon}, {when}.\nZum Stornieren senden Sie /my.",
        "owner_new": "Neue Buchung: {client}, {service}, {when}",
        "owner_cancelled": "Storniert: {client}, {service}, {when}",
    },
    "uk": {
        "weekdays": ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"),
        "months": ("січ", "лют", "бер", "кві", "тра", "чер", "лип", "сер", "вер", "жов", "лис", "гру"),
        "day_format": "{weekday} {day} {month}",
        "minutes": "хв",
        "welcome": "Привіт{greeting_name}! Я помічник із запису в {salon}. Записатися можна за кілька дотиків - без дзвінків і очікування.",
        "menu_prompt": "Чим можу допомогти?",
        "menu_book": "Записатися",
        "menu_my": "Мої записи",
        "choose_service": "На що хочете записатися?",
        "choose_day": "{service}: оберіть день.",
        "choose_time": "{service}, {day}: оберіть час.",
        "no_days": "На жаль, на найближчі {days} днів немає вільного часу для послуги «{service}». Зателефонуйте в салон.",
        "confirm": "Підтвердіть запис:\n{service} - {price}\n{when}",
        "yes": "Так, записати",
        "no": "Ні, скасувати",
        "booked": "Готово! {service}, {when}.\nЯ нагадаю про візит. До зустрічі в {salon}!",
        "slot_taken": "На жаль, цей час щойно зайняли.",
        "aborted": "Добре, нічого не заброньовано.",
        "no_bookings": "У вас немає майбутніх записів.",
        "your_bookings": "Ваші майбутні записи:",
        "cancel": "Скасувати {when}",
        "cancelled": "Скасовано: {service}, {when}. Час знову вільний.",
        "cancel_failed": "Не вдалося знайти цей запис - можливо, його вже скасовано.",
        "back": "Назад",
        "unknown": "Не зрозумів. Скористайтеся кнопками.",
        "restart": "Почнімо спочатку.",
        "help": "Я можу записати на візит, показати ваші записи та скасувати їх.\n/book - записатися\n/my - мої записи",
        "reminder": "Нагадування: {service} у {salon}, {when}.\nЩоб скасувати, надішліть /my.",
        "owner_new": "Новий запис: {client}, {service}, {when}",
        "owner_cancelled": "Скасовано: {client}, {service}, {when}",
    },
}

DEFAULT_LOCALE = "en"


def _locale(locale: str) -> Dict[str, object]:
    try:
        return LOCALES[locale]
    except KeyError:
        raise ValueError(f"unknown language {locale!r}; available: {', '.join(sorted(LOCALES))}") from None


def message(locale: str, key: str, **values: object) -> str:
    """Return the text ``key`` in ``locale`` with the ``{placeholders}`` filled in."""
    template = _locale(locale)[key]
    return str(template).format(**values)


def format_day(locale: str, day: date) -> str:
    data = _locale(locale)
    return str(data["day_format"]).format(
        weekday=data["weekdays"][day.weekday()],  # type: ignore[index]
        day=day.day,
        month=data["months"][day.month - 1],  # type: ignore[index]
    )


def format_when(locale: str, moment: datetime) -> str:
    return f"{format_day(locale, moment.date())}, {moment:%H:%M}"
