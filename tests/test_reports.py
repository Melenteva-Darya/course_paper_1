import os

import pytest
from _pytest.capture import CaptureFixture

from src.reports import log


def test_console_success(capsys: CaptureFixture[str]) -> None:
    """Тест успешного выполнения функции с выводом в консоль"""

    @log()
    def add(a: int, b: int) -> int:
        return a + b

    result = add(3, 5)

    assert result == 8

    captured = capsys.readouterr()
    assert captured.out.strip() == "add ok"


def test_console_error(capsys: CaptureFixture[str]) -> None:
    """Тест перехвата исключения с выводом в консоль"""

    @log()
    def divide(a: int, b: int) -> float:
        return a / b

    with pytest.raises(ZeroDivisionError):
        divide(10, 0)

    captured = capsys.readouterr()
    assert captured.out.strip() == "divide error: ZeroDivisionError. Inputs: (10, 0), {}"


def test_file_success(capsys: CaptureFixture[str]) -> None:
    """Тест успешного выполнения функции с записью в файл"""
    filename = "test_success.log"

    @log(filename=filename)
    def greet(name: str) -> str:
        return f"Hello, {name}"

    try:
        greet("Alice")

        captured = capsys.readouterr()
        assert captured.out == ""

        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        assert content.strip() == "greet ok"

    finally:
        if os.path.exists(filename):
            os.remove(filename)


def test_file_error(capsys: CaptureFixture[str]) -> None:
    """Тест перехвата исключения с записью в файл"""
    filename = "test_error.log"

    @log(filename=filename)
    def get_element(lst: list[int], index: int) -> int:
        return lst[index]

    try:
        with pytest.raises(IndexError):
            get_element([10, 20], 5)

        captured = capsys.readouterr()
        assert captured.out == ""

        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
        assert content.strip() == "get_element error: IndexError. Inputs: ([10, 20], 5), {}"

    finally:
        if os.path.exists(filename):
            os.remove(filename)
