from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from fastapi.templating import Jinja2Templates

from web.dependencies import current_admin

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / 'templates'))

# Фильтры ниже только форматируют значения для отображения: данные и логику не меняют.

_NBSP = ' '

ROLE_LABELS = {
    'superadmin': 'Суперадмин',
    'manager': 'Менеджер',
    'employee': 'Сотрудник',
    'admin': 'Администратор',
}


def _to_decimal(value: Any) -> Decimal | None:
    if value is None or value == '':
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def fmt_num(value: Any, digits: int = 0, empty: str = '—') -> str:
    """Число с разделителем тысяч: 12345.6 → «12 346»."""
    number = _to_decimal(value)
    if number is None:
        return empty if value in (None, '') else str(value)
    text = f'{number:,.{digits}f}'.replace(',', _NBSP)
    return text.replace('.', ',') if digits else text


def fmt_money(value: Any) -> str:
    return fmt_num(value, 0, empty='0')


def fmt_hours(value: Any) -> str:
    number = _to_decimal(value)
    if number is None:
        return '—'
    if number == number.to_integral_value():
        return fmt_num(number, 0)
    return fmt_num(number, 1 if (number * 10) == (number * 10).to_integral_value() else 2)


def fmt_dt(value: Any, with_time: bool = True) -> str:
    if value in (None, ''):
        return '—'
    if isinstance(value, datetime):
        return value.strftime('%d.%m.%Y %H:%M' if with_time else '%d.%m.%Y')
    if isinstance(value, date):
        return value.strftime('%d.%m.%Y')
    text = str(value)
    for pattern in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
        try:
            return fmt_dt(datetime.strptime(text, pattern), with_time)
        except ValueError:
            continue
    return text


def fmt_date(value: Any) -> str:
    return fmt_dt(value, with_time=False)


def fmt_time(value: Any) -> str:
    if isinstance(value, datetime):
        return value.strftime('%H:%M')
    return '—' if value in (None, '') else str(value)


def role_label(value: Any) -> str:
    return ROLE_LABELS.get(str(value or ''), str(value or '—'))


def initials(value: Any) -> str:
    parts = [part for part in str(value or '').split() if part]
    if not parts:
        return '?'
    return ''.join(part[0] for part in parts[:2]).upper()


def plural(value: Any, one: str, few: str, many: str) -> str:
    """Склонение по числу: 1 смена, 2 смены, 5 смен."""
    try:
        n = abs(int(value or 0))
    except (TypeError, ValueError):
        return many
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


TEMPLATES.env.filters.update({
    'plural': plural,
    'num': fmt_num,
    'money': fmt_money,
    'hours': fmt_hours,
    'dt': fmt_dt,
    'date_ru': fmt_date,
    'time_ru': fmt_time,
    'role_label': role_label,
    'initials': initials,
})


def render(request, template_name: str, context: dict[str, Any]):
    base_context = {'request': request, 'current_admin': current_admin(request)}
    base_context.update(context)
    return TEMPLATES.TemplateResponse(template_name, base_context)
