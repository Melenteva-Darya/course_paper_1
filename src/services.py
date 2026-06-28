import json
import re
from typing import Any

from src.reports import log


@log()
def search_bank_operations(data: list[dict[str, Any]], search: str) -> str:
    """Универсальный поиск по всем полям. Приводит любые типы к строке.
    Возвращает результат в формате JSON-строки."""
    dictionary_search = []

    for dict_ in data:
        for value in dict_.values():
            if re.search(search, str(value), flags=re.IGNORECASE):
                dictionary_search.append(dict_)
                break

    return json.dumps(dictionary_search, ensure_ascii=False, indent=2)
