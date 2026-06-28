from typing import Any
from unittest.mock import Mock, patch

import pytest

# Импорты функций из модуля views — каждый строго на отдельной строчке
from src.views import currency_conversion, get_cards_analysis, get_stock_prices, get_top_5_transactions


# =====================================================================
# 1. ТЕСТЫ ДЛЯ АНАЛИЗА КАРТ (get_cards_analysis)
# =====================================================================
def test_get_cards_analysis_success() -> None:
    """Проверяет успешный расчет расходов и целого кэшбэка по картам."""
    transactions = [
        {"Номер карты": "*5814", "Сумма платежа": -1262.00},
        {"Номер карты": "*7512", "Сумма платежа": -7.94},
    ]

    result = get_cards_analysis(transactions)

    assert len(result) == 2
    assert result[0] == {"card": "5814", "total_spent": 1262.00, "cashback": 12}
    assert result[1] == {"card": "7512", "total_spent": 7.94, "cashback": 0}


def test_get_cards_analysis_empty() -> None:
    """Проверяет поведение при пустом списке."""
    assert get_cards_analysis([]) == []


# =====================================================================
# 2. ТЕСТЫ ДЛЯ ТОП-5 ТРАНЗАКЦИЙ (get_top_5_transactions)
# =====================================================================
@pytest.fixture
def sample_transactions() -> list[dict[str, Any]]:
    """Фикстура со списком транзакций (добавлена аннотация типов)."""
    return [
        {"Дата операции": "15.12.2021", "Сумма платежа": -15000.00, "Категория": "ЖКХ", "Описание": "Квартира"},
        {"Дата операции": "16.12.2021", "Сумма платежа": -500.50, "Категория": "Супермаркеты", "Описание": "Магнит"},
        {"Дата операции": "17.12.2021", "Сумма платежа": 2000.00, "Категория": "Переводы", "Описание": "Доход"},
        {"Дата операции": "18.12.2021", "Сумма платежа": -3000.00, "Категория": "Рестораны", "Описание": "Кафе"},
        {"Дата операции": "19.12.2021", "Сумма платежа": -100.00, "Категория": "Транспорт", "Описание": "Метро"},
        {"Дата операции": "20.12.2021", "Сумма платежа": -800.00, "Категория": "Одежда", "Описание": "Zara"},
        {"Дата операции": "21.12.2021", "Сумма платежа": -4500.00, "Категория": "Техника", "Описание": "DNS"},
    ]


def test_top_5_returns_correct_fields_and_order(sample_transactions: list[dict[str, Any]]) -> None:
    """Проверяет количество, сортировку по убыванию расходов и отсутствие доходов."""
    result = get_top_5_transactions(sample_transactions)

    assert len(result) == 5

    amounts = [item["amount"] for item in result]
    assert amounts == [15000.00, 4500.00, 3000.00, 800.00, 500.50]

    assert list(result[0].keys()) == ["date", "amount", "category", "description"]
    assert result[0]["category"] == "ЖКХ"


def test_top_5_with_empty_dataframe() -> None:
    """Проверяет поведение функции на пустом списке."""
    assert get_top_5_transactions([]) == []


def test_top_5_when_less_than_5_expenses(sample_transactions: list[dict[str, Any]]) -> None:
    """Проверяет работу, если расходов меньше 5."""
    short_list = [
        sample_transactions[0],  # -15000
        sample_transactions[2],  # +2000 (доход)
        sample_transactions[3],  # -3000
    ]
    result = get_top_5_transactions(short_list)

    assert len(result) == 2
    assert result[0]["amount"] == 15000.00
    assert result[1]["amount"] == 3000.00


def test_top_5_no_expenses_at_all() -> None:
    """Проверяет, что если расходов нет (только доходы), вернется пустой список."""
    only_income = [
        {"Дата операции": "15.12.2021", "Сумма платежа": 5000.00, "Категория": "Зарплата", "Описание": "Выплата"},
    ]
    assert get_top_5_transactions(only_income) == []


# =====================================================================
# 3. ТЕСТЫ ДЛЯ КУРСА ВАЛЮТ (currency_conversion)
# =====================================================================
def test_currency_conversion_rub() -> None:
    """Проверяет, что при передаче RUB функция корректно возвращает пустой список."""
    with patch("requests.get") as mock_get:
        mock_get.return_value.json.return_value = {"Valute": {}}
        result = currency_conversion(["RUB"])
        assert result == []


@patch("os.getenv")
@patch("requests.get")
def test_currency_conversion_usd_success(mock_get: Any, mock_getenv: Any) -> None:
    """Проверяет успешное получение курса USD под формат справочных валют."""
    mock_getenv.return_value = "https://fake-cbr-url.com"
    mock_response = Mock()
    mock_response.json.return_value = {"Valute": {"USD": {"Value": 73.21}}}
    mock_get.return_value = mock_response

    result = currency_conversion(["USD"])
    assert result == [{"currency": "USD", "rate": 73.21}]


@patch("os.getenv")
@patch("requests.get")
def test_currency_conversion_api_error(mock_get: Any, mock_getenv: Any) -> None:
    """Проверяет поведение при сбое сети."""
    mock_getenv.return_value = "https://fake-cbr-url.com"
    mock_get.side_effect = Exception("CBR Server Error")
    assert currency_conversion(["USD"]) == []


# =====================================================================
# 4. ТЕСТЫ ДЛЯ СТОИМОСТИ АКЦИЙ (get_stock_prices через MOEX)
# =====================================================================
@patch("os.getenv")
@patch("requests.get")
def test_get_stock_prices_moex_success_real(mock_get: Any, mock_getenv: Any) -> None:
    """Тестирует успешный парсинг цены последней сделки LAST."""
    mock_getenv.return_value = "https://moex.com"
    mock_response = Mock()
    mock_response.json.return_value = {
        "marketdata": {"columns": ["SECID", "LAST", "LCLOSEPRICE"], "data": [["SBER", 280.50, 279.00]]}
    }
    mock_get.return_value = mock_response

    result = get_stock_prices(["SBER"])
    assert result == [{"stock": "SBER", "price": 280.50}]


@patch("os.getenv")
@patch("requests.get")
def test_get_stock_prices_moex_fallback_real(mock_get: Any, mock_getenv: Any) -> None:
    """Тестирует ветку перехода на LCLOSEPRICE, если LAST равен None."""
    mock_getenv.return_value = "https://moex.com"
    mock_response = Mock()
    mock_response.json.return_value = {
        "marketdata": {"columns": ["SECID", "LAST", "LCLOSEPRICE"], "data": [["GAZP", None, 140.20]]}
    }
    mock_get.return_value = mock_response

    result = get_stock_prices(["GAZP"])
    assert result == [{"stock": "GAZP", "price": 140.20}]


def test_get_stock_prices_empty_list_real_views() -> None:
    """Тестирует мгновенный выход из функции при пустом списке (Имя уникально)."""
    assert get_stock_prices([]) == []
