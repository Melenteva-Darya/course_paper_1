import pytest

from src.views import get_cards_analysis
from src.views import get_greeting


@pytest.mark.parametrize(
    "user_time, expected_greeting",
    [
        ("2026-06-21 06:00:00", "Доброе утро"),
        ("2026-06-21 11:59:59", "Доброе утро"),
        ("2026-06-21 12:00:00", "Добрый день"),
        ("2026-06-21 17:59:00", "Добрый день"),
        ("2026-06-21 18:00:00", "Добрый вечер"),
        ("2026-06-21 23:59:00", "Добрый вечер"),
        ("2026-06-21 00:00:00", "Доброй ночи"),
        ("2026-06-21 05:59:59", "Доброй ночи"),
        ("", "Ошибка: пустая строка!"),              # Тест пустой строки
        ("   ", "Ошибка: пустая строка!"),           # Тест строки из одних пробелов
    ]
)
def test_get_greeting_all_cases(user_time, expected_greeting):
    """Проверяет все временные интервалы и валидацию пустых строк."""
    assert get_greeting(user_time) == expected_greeting


def test_get_cards_analysis_success() -> None:
    """Проверяет правильный расчет расходов, кэшбэка и срез 4 цифр карты."""
    # Имитируем список словарей (list[dict[str, Any]]), который выдает ваша функция чтения Excel
    mock_excel_data = [
        {"Номер карты": "4444555566667777", "Сумма платежа": -1550.0},
        {"Номер карты": "4444555566667777", "Сумма платежа": -2500.50},
        {"Номер карты": "1111222233334444", "Сумма платежа": -300.0},
        {"Номер карты": "1111222233334444", "Сумма платежа": 10000.0}  # Доход (игнорируется)
    ]

    result = get_cards_analysis(mock_excel_data)

    # 1. Должно быть найдено ровно 2 уникальные карты
    assert len(result) == 2

    # 2. Проверяем первую карту (7777): расходы 1550 + 2500.50 = 4050.50. Кешбэк 1% = 40.51
    card_7777 = next(c for c in result if c["last_digits"] == "7777")
    assert card_7777["total_spent"] == 4050.50
    assert card_7777["cashback"] == 40.51

    # 3. Проверяем вторую карту (4444): расходы 300. Кешбэк 1% = 3.0
    card_4444 = next(c for c in result if c["last_digits"] == "4444")
    assert card_4444["total_spent"] == 300.0
    assert card_4444["cashback"] == 3.0


def test_get_cards_analysis_empty_input() -> None:
    """Проверяет поведение функции при передаче пустого списка транзакций."""
    result = get_cards_analysis([])
    assert result == []


def test_get_cards_analysis_missing_columns() -> None:
    """Проверяет работу защиты 'not in df.columns', если переданы не те колонки."""
    # Передаем ломаные данные без нужных колонок "Номер карты" и "Сумма платежа"
    bad_mock_data = [
        {"Неправильная Колонка 1": "тест", "Неправильная Колонка 2": 100}
    ]

    result = get_cards_analysis(bad_mock_data)
    # Функция должна безопасно вернуть пустой список, а не упасть с ошибкой
    assert result == []


def test_get_cards_analysis_no_expenses() -> None:
    """Проверяет случай, когда в файле есть только доходы (положительные суммы)."""
    income_only_data = [
        {"Номер карты": "*5555", "Сумма платежа": 5000.0},
        {"Номер карты": "*5555", "Сумма платежа": 12000.0}
    ]

    result = get_cards_analysis(income_only_data)
    assert result == []