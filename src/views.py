import os
from datetime import datetime
from typing import Any, cast

import pandas as pd
import requests
from dotenv import load_dotenv

from src.reports import log


def get_greeting(format_date: str) -> str:
    """# 1. Приветствие в формате "Доброе утро", где «Доброе утро» / «Добрый день»
    / «Добрый вечер» / «Доброй ночи» в зависимости от текущего времени."""
    format_date_clear = format_date.strip()

    if not format_date_clear:
        return "Ошибка: пустая строка!"
    date_object = datetime.strptime(format_date_clear, "%Y-%m-%d %H:%M:%S")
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

    # Названия колонок строго как в файле operations.xls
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
        cashback = int(total_spent // 100)

        # Упаковываем в красивый словарь
        result.append({"card": last_four, "total_spent": total_spent, "cashback": cashback})

    return result


# 3. Топ-5 транзакций по сумме платежа.
def get_top_5_transactions(transactions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Возвращает ТОП-5 самых крупных расходов по модулю."""
    if not transactions:
        return []

    # Шаг 1: Превращаем список словарей в таблицу Pandas
    df = pd.DataFrame(transactions)

    # Название колонки строго как в файле operations.xlsx
    amount_col = "Сумма платежа"

    if amount_col not in df.columns:
        return []

    # Безопасно переводим столбец с суммами в числа
    df[amount_col] = pd.to_numeric(df[amount_col], errors="coerce").fillna(0)

    # Шаг 2: Убираем доходы, оставляем ТОЛЬКО расходы (Сумма < 0)
    expenses = df[df[amount_col] < 0].copy()

    # Шаг 3: Убираем знак минус (берем по модулю), чтобы расходы стали положительными
    expenses[amount_col] = expenses[amount_col].abs()

    if expenses.empty:
        return []

    # Шаг 4: Переименовываем под итоговый формат JSON-ответа
    # Убедитесь, что русские названия колонок совпадают с вашим файлом Excel!
    expenses = expenses.rename(
        columns={
            "Дата операции": "date",
            "Сумма платежа": "amount",
            "Категория": "category",
            "Описание": "description",
        }
    )

    # Шаг 5: Находим 5 самых крупных расходов через .nlargest()
    top_df = expenses.nlargest(5, "amount")[["date", "amount", "category", "description"]]

    # Округляем сумму до 2 знаков после запятой
    top_df["amount"] = top_df["amount"].round(2)

    # Шаг 6: Превращаем DataFrame обратно в список словарей для Python
    return cast(list[dict[str, Any]], top_df.to_dict(orient="records"))


# 4. Курс валют.
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
dotenv_path = os.path.join(project_root, ".env")

# Загружаем переменные из конкретного места
load_dotenv(dotenv_path)


def currency_conversion(transaction: list[str]) -> list[dict[str, Any]]:
    """
    Принимает транзакцию в виде списка со словарем.
    Использует URL из .env для получения курса ЦБ РФ и конвертации в рубли.
    """
    if not transaction:
        return []

    url = os.getenv("CBR_RATES_URL")
    if not url:
        return []

    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()

        result = []
        for currency_code in transaction:
            currency_code = currency_code.strip().upper()
            if currency_code in data.get("Valute", {}):
                rate = data["Valute"][currency_code]["Value"]
                result.append({"currency": currency_code, "rate": round(float(rate), 2)})
        return result  # Возвращает список словарей, а не float!

    except Exception as e:
        print(f"Ошибка при получении курсов валют ЦБ РФ: {e}")
        return []


# 5. Cтоимость акций из S&P500.


def get_stock_prices(stocks: list[str]) -> list[dict[str, Any]]:
    """
    Принимает список тикеров акций Мосбиржи.
    Использует базовый URL MOEX_RATES_URL из .env для получения стоимости.
    """
    if not stocks:
        return []

    base_url = os.getenv("MOEX_RATES_URL")
    if not base_url:
        base_url = "https://moex.com"

    result = []

    for ticker in stocks:
        ticker = ticker.strip().upper()
        url = f"{base_url}{ticker}.json"

        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()

            marketdata = data.get("marketdata", {})
            columns = marketdata.get("columns", [])
            rows = marketdata.get("data", [])

            # ПРОВЕРКА: Если таблица данных вообще пустая, пропускаем тикер
            if not rows or not isinstance(rows, list) or len(rows) == 0:
                continue

            # Достаем ПЕРВУЮ строку из таблицы данных (данные по нашей акции)
            first_row = rows[0]

            if "LAST" in columns:
                last_idx = columns.index("LAST")
                price = first_row[last_idx]  # Теперь берем из строки, а не из всей таблицы

                # Если торги закрыты (LAST равен None), пробуем взять цену закрытия
                if price is None and "LCLOSEPRICE" in columns:
                    lclose_idx = columns.index("LCLOSEPRICE")
                    price = first_row[lclose_idx]

                if price is not None:
                    result.append({"stock": ticker, "price": round(float(price), 2)})

        except Exception as e:
            print(f"Ошибка при получении стоимости акции {ticker} с MOEX: {e}")
            continue

    return result
