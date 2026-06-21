import json
import re
from turtle import pd
from typing import Any

from src.reports import log


@log()
def load_excel_to_dicts(file_path: str) -> list[dict[str, Any]]:
    """Читает файл .xlsx и превращает его в формат list[dict[str, Any]]"""

    df = pd.read_excel(file_path)  # Читаем Excel таблицу
    df = df.fillna("")  # Заменяем пустые ячейки (NaN) на пустые строки, чтобы поиск не падал

    return df.to_dict(orient="records")     # Конвертируем таблицу в список словарей



@log()
def search_bank_operations (data: list[dict[str, Any]], search: str) -> str:
    """Универсальный поиск по всем полям. Приводит любые типы к строке.
    Возвращает результат в формате JSON-строки."""
    dictionary_search = []

    for dict_ in data:
        for value in dict_.values():
            if re.search(search, str(value), flags=re.IGNORECASE):
                dictionary_search.append(dict_)
                break

    return json.dumps(dictionary_search, ensure_ascii=False, indent=2)
