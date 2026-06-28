from typing import Any
from unittest.mock import patch

import pandas as pd

from src.utils import read_excel_file


@patch("src.utils.pd.read_excel")
@patch("src.utils.os.path.isfile")
def test_read_excel_file_type_error(mock_isfile: Any, mock_read_excel: Any) -> None:
    """Тест: ошибка типа данных при чтении Excel (TypeError)"""
    mock_isfile.return_value = True
    mock_read_excel.side_effect = TypeError("Неверный тип данных в ячейках")

    result = read_excel_file("bad_transactions.xlsx")

    # Проверяем, что функция перехватила ошибку и вернула обычный список
    assert isinstance(result, list)
    # Проверяем, что этот список пустой
    assert len(result) == 0


@patch("src.utils.os.path.isfile")
def test_read_excel_file_not_found(mock_file: Any) -> None:
    """Тест: файл не существует, должен вернуться пустой список"""
    mock_file.return_value = False
    result = read_excel_file("transaction.xlsx")

    # Проверяем, что вернулся именно список
    assert isinstance(result, list)
    # Проверяем, что список пустой
    assert len(result) == 0


@patch("src.utils.pd.read_excel")
@patch("src.utils.os.path.isfile")
def test_read_excel_file_success(mock_isfile: Any, mock_read_excel: Any) -> None:
    """Тест: успешное чтение корректного Excel-файла"""
    mock_isfile.return_value = True

    # Создаем фейковый DataFrame, который вернет pd.read_excel внутри функции
    fake_df = pd.DataFrame([{"id": 123, "amount": 100}])
    mock_read_excel.return_value = fake_df

    result = read_excel_file("transactions.xlsx")

    # Проверяем, что на выходе получили обычный список, а не DataFrame
    assert isinstance(result, list)
    # Сравниваем полученный результат напрямую со списком словарей
    assert result == [{"id": 123, "amount": 100}]
