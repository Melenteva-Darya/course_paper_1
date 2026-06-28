import json
from typing import Any

import pytest

from src.services import search_bank_operations


@pytest.fixture
def sample_data() -> list[dict[str, Any]]:
    """Тестовые данные для проверки поиска."""
    return [
        {"id": 1, "status": "Выполнено", "amount": 1500, "desc": "Перевод"},
        {"id": 2, "status": "В обработке", "amount": 4300.50, "desc": "Оплата"},
    ]


@pytest.mark.parametrize(
    "search_query, expected_count, first_id",
    [
        ("Выполнено", 1, 1),  # Обычный поиск слова
        ("выполнено", 1, 1),  # Проверка нижнего регистра
        ("ВЫПОЛНЕНО", 1, 1),  # Проверка верхнего регистра
        ("1500", 1, 1),  # Поиск по числу (проверка приведения к str)
        ("Пере", 1, 1),  # Поиск по части слова
        ("Несуществующий", 0, None),  # Если совпадений нет
    ],
)
def test_search_logic(
    sample_data: list[dict[str, Any]], search_query: str, expected_count: int, first_id: Any
) -> None:
    json_result = search_bank_operations(sample_data, search_query)
    parsed = json.loads(json_result)

    assert len(parsed) == expected_count
    if expected_count > 0:
        assert parsed[0]["id"] == first_id
