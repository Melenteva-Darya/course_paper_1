import functools
from datetime import datetime
from turtle import pd
from typing import Any
from typing import Callable
from typing import Optional


def log(filename: Optional[str] = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Декоратор log автоматически логирует начало и конец выполнения функции,
    а также ее результаты или возникшие ошибки.
    Параметры: filename (str, optional):
    Путь к файлу для записи логов. Если не задан, логи выводятся в консоль."""

    def my_decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            func_name = func.__name__

            try:
                result = func(*args, **kwargs)
                if filename:
                    with open(filename, "a", encoding="utf-8") as file_object:
                        file_object.write(f"{func_name} ok\n")
                else:
                    print(f"{func_name} ok")

                return result

            except Exception as error:
                error_name = type(error).__name__

                if filename:
                    with open(filename, "a", encoding="utf-8") as file_object:
                        file_object.write(f"{func_name} error: {error_name}. Inputs: {args}, {kwargs}\n")
                else:
                    print(f"{func_name} error: {error_name}. Inputs: {args}, {kwargs}")

                raise error

        return wrapper

    return my_decorator


@log()
def spending_by_workday(transactions: pd.DataFrame, date: Optional[str] = None) -> pd.DataFrame:
    """Вычисляет средние траты в рабочие и выходные дни за последние 3 месяца от указанной даты."""

    # Если дата не передана, берем текущую
    if date is None:
        target_date = pd.to_datetime(datetime.now().date())
    else:
        target_date = pd.to_datetime(date)

    if transactions.empty:
        return pd.DataFrame(columns=["day_type", "average_spending"])

    df = transactions.copy()
    df["date"] = pd.to_datetime(df["date"])

    # Вычисляем начало интервала (минус 3 месяца)
    start_date = target_date - pd.DateOffset(months=3)

    # Фильтруем данные при помощи логического оператора &
    filtered_df = df[(df["date"] >= start_date) & (df["date"] <= target_date)]

    if filtered_df.empty:
        return pd.DataFrame(columns=["day_type", "average_spending"])

    # Разделяем дни на рабочие и выходные (0-4 — будни, 5-6 — выходные)
    filtered_df["day_type"] = filtered_df["date"].dt.dayofweek.apply(
        lambda x: "рабочий день" if x < 5 else "выходной день"
    )

    # Группируем и считаем среднее
    result_df = (
        filtered_df.groupby("day_type")["amount"]
        .mean()
        .reset_index()
        .rename(columns={"amount": "average_spending"})
    )

    return result_df
