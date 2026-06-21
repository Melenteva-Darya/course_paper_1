from datetime import datetime
from typing import Any

import pandas as pd

from src.reports import log


def get_greeting(format_date: str) -> str:
    """# 1. Приветствие в формате "Доброе утро", где «Доброе утро» / «Добрый день»
    / «Добрый вечер» / «Доброй ночи» в зависимости от текущего времени."""
    format_date_clear = format_date.strip()

    if not format_date_clear:
        return "Ошибка: пустая строка!"
    date_object  = datetime.strptime(format_date_clear, "%Y-%m-%d %H:%M:%S")
    current_hour = date_object.hour

    if 6 <= current_hour <= 11:
        return "Доброе утро"  # Это ваш диапазон 06:00 – 11:59

    elif 12 <= current_hour <= 17:
        return "Добрый день"  # Это диапазон 12:00 – 17:59

    elif 18 <= current_hour <= 23:
        return "Добрый вечер"  # Это диапазон 18:00 – 23:59

    else:
        return "Доброй ночи"


# 2. По каждой карте: - последние 4 цифры карты; - общая сумма расходов; - кешбэк (1 рубль на каждые 100 рублей).
@log()
def get_cards_analysis(transactions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """По каждой карте выводит: последние 4 цифры, общую сумму расходов и кешбэк."""
    # Если копия файла пустая, сразу возвращаем пустой список
    if not transactions:
        return []

    # Шаг 1: Превращаем список словарей в таблицу Pandas
    df = pd.DataFrame(transactions)

    # Названия колонок строго как в вашем файле operations.xls
    card_col = "Номер карты"
    amount_col = "Сумма платежа"

    # Проверяем, что нужные колонки есть в таблице, чтобы избежать ошибок
    if card_col not in df.columns or amount_col not in df.columns:
        return []

    # Безопасно переводим столбец с суммами в числа
    df[amount_col] = pd.to_numeric(df[amount_col], errors="coerce").fillna(0)

    # Шаг 2: Убираем доходы, оставляем только расходы (Сумма < 0)
    expenses = df[df[amount_col] < 0].copy()

    # Убираем знак минус (берем по модулю), чтобы расходы стали положительными числами
    expenses[amount_col] = expenses[amount_col].abs()

    if expenses.empty:
        return []

    # Шаг 3: Группируем по номеру карты и складываем все расходы
    # Pandas автоматически отсортирует получившиеся строки по номеру карты
    cards_df = expenses.groupby(card_col)[amount_col].sum().reset_index()

    # Шаг 4: Цикл for по строкам таблицы для финальной упаковки
    result = []
    for _, row in cards_df.iterrows():
        raw_card = str(row[card_col]).strip()

        # Пропускаем пустые или технические строки Excel (типа NaN)
        if not raw_card or raw_card == "nan":
            continue

        # Защита: убираем ".0", если Excel превратил текстовую карту в число с плавающей точкой
        if raw_card.endswith(".0"):
            raw_card = raw_card[:-2]

        # Срез: берем последние 4 цифры карты
        last_four = raw_card[-4:] if len(raw_card) >= 4 else raw_card

        # Округляем общую сумму расходов до 2 знаков после запятой
        total_spent = round(float(row[amount_col]), 2)

        # Расчет кэшбэка 1 рубль на каждые 100 рублей расходов, то есть 1%
        cashback = round(total_spent / 100, 2)

        # Упаковываем в красивый словарь
        result.append({
            "last_digits": last_four,
            "total_spent": total_spent,
            "cashback": cashback
        })

    return result




# 3. Топ-5 транзакций по сумме платежа.

# 4. Курс валют.

# 5. Cтоимость акций из S&P500.
