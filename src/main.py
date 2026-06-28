import json
import os
from datetime import datetime
from typing import Any, cast

import pandas as pd

from src.reports import spending_by_workday
from src.services import search_bank_operations
from src.utils import read_excel_file

# Каждая функция импортируется строго на отдельной строчке
from src.views import currency_conversion, get_cards_analysis, get_greeting, get_stock_prices, get_top_5_transactions


# noinspection SpellCheckingInspection
def main() -> None:
    """Основная логика программы."""
    print("=== ЗАПУСК ВСЕХ МОДУЛЕЙ ФИНАНСОВОГО ПРИЛОЖЕНИЯ ===\n")

    # 1. Читаем Excel-файл через ваш утилитный метод
    print("Загрузка транзакций из файла operations.xlsx...")
    transactions = read_excel_file("operations.xlsx")

    # Установлена базовая дата из примера ТЗ для фильтрации дашборда за май 2020 года
    target_date_str = "2020-05-20 14:20:00"

    # 2. Считываем настройки пользователя для валют и акций из user_settings.json
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)

    # Файл ищется строго в корне проекта!
    settings_path = os.path.join(project_root, "user_settings.json")
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError) as e:
        print(f"Предупреждение: Не удалось прочитать настройки пользователя ({e}). Используются пустые параметры.")
        settings = {}

    user_currencies = settings.get("user_currencies", ["USD", "EUR"])
    user_stocks = settings.get("user_stocks", [])

    # 3. Переводим транзакции в Pandas DataFrame для подготовки данных
    df = pd.DataFrame(transactions)

    # Очищаем числовые значения для расчетов во всех модулях
    if not df.empty and "Сумма платежа" in df.columns and "Дата операции" in df.columns:
        df["Сумма платежа"] = pd.to_numeric(df["Сумма платежа"], errors="coerce")
        df["Сумма платежа"] = df["Сумма платежа"].fillna(0)
        df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True, errors="coerce")

        # Подготавливаем отфильтрованный датафрейм для дашборда (01.05.2020 - 20.05.2020)
        target_date: datetime = datetime.strptime(target_date_str, "%Y-%m-%d %H:%M:%S")
        start_date = target_date.replace(day=1, hour=0, minute=0, second=0)

        # Восстановлена фильтрация по диапазону дат
        df_filtered = df[(df["Дата операции"] >= start_date) & (df["Дата операции"] <= target_date)].copy()
        df_filtered["Дата операции"] = df_filtered["Дата операции"].dt.strftime("%d.%m.%Y")
    else:
        df_filtered = pd.DataFrame()

    # Конвертируем отфильтрованную таблицу в формат list[dict], который ожидают функции
    # Мы принудительно объясняем линтеру, что ключами словарей гарантированно являются строки (str)
    filtered_list = cast(list[dict[str, Any]], df_filtered.to_dict(orient="records"))

    # =====================================================================
    # БЛОК 1: ГЕНЕРАЦИЯ ГЛАВНОГО СВОДНОГО ОТЧЕТА (VIEWS)
    # =====================================================================
    dashboard_data = {
        "greeting": get_greeting(target_date_str),
        "cards": get_cards_analysis(filtered_list),
        "top_transactions": get_top_5_transactions(filtered_list),
        "currency_rates": currency_conversion(user_currencies),
        "stock_prices": get_stock_prices(user_stocks),
    }

    print("\n=== ЧАСТЬ 1: ИТОГОВЫЙ JSON ДАШБОРДА ===")
    print(json.dumps(dashboard_data, ensure_ascii=False, indent=2))

    # =====================================================================
    # БЛОК 2: СЕРВИС УНИВERNСАЛЬНОГО ПОИСКА (SERVICES)
    # =====================================================================
    print("\n=== ЧАСТЬ 2: СЕРВИС ПОИСКА ТРАНЗАКЦИЙ ===")
    search_query = "Лента"
    print(f"Поиск операций по ключевому слову: '{search_query}'...")

    # Функция принимает список словарей и возвращает готовую JSON-строку
    search_result_json = search_bank_operations(transactions, search_query)
    print(search_result_json)

    # =====================================================================
    # БЛОК 3: ФОРМИРОВАНИЕ ОТЧЕТА ПО ТРАТАМ (REPORTS)
    # =====================================================================
    print("\n=== ЧАСТЬ 3: ОТЧЕТ ПО РАБОЧИМ И ВЫХОДНЫМ ДНЯМ ===")

    if not df.empty:
        # Так как функция отчета строго ищет колонки "date" и "amount",
        # мы временно подготавливаем для нее копию DataFrame с правильными именами полей
        df_for_report = df.copy()
        df_for_report["date"] = df_for_report["Дата операции"]

        # Берем только расходы по модулю, как требует логика трат
        df_for_report["amount"] = df_for_report["Сумма платежа"].abs()

        # Передаем целевую дату в формате YYYY-MM-DD
        report_date_str = "2020-05-20"
        print(f"Расчет среднего чека за 3 месяца, предшествующих дате {report_date_str}...")

        # Вызываем вашу функцию отчета
        report_df = spending_by_workday(df_for_report, report_date_str)

        # Красиво выводим получившийся датафрейм отчета на экран
        print(report_df.to_string(index=False))
    else:
        print("Ошибка: Таблица транзакций пуста, отчет сформировать невозможно.")


# Прямой вызов основной функции в конце файла (в вашем стиле)
main()
