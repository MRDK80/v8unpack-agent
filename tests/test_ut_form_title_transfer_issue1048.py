"""Regression cases for transferring the top-level title of an ordinary form."""

import pytest

from scripts.transfer_ut_form_titles_issue1048 import transfer_title


@pytest.mark.parametrize(
    ("wire", "current", "expected"),
    [
        ('"Обработка ""Тест"""', 'Обработка ""Тест""', 'Обработка "Тест"'),
        ('"Две """" кавычки"', 'Две """" кавычки', 'Две "" кавычки'),
        ('"Две """" кавычки"', 'Две "" кавычки', 'Две "" кавычки'),
        ('"Обычный заголовок"', "Обычный заголовок", "Обычный заголовок"),
    ],
)
def test_only_the_form_title_is_transferred_once(wire, current, expected):
    record = ["1", "2", ['"en"', '"Ignored caption"'], ['"ru"', wire]]
    pages = [{"title": 'Подпись ""рамки""', "controls": [{"title": 'Подпись ""кнопки""'}]}]
    declaration = {"title": current, "pages": pages}

    transferred = transfer_title(declaration, record)

    assert transferred == {"title": expected, "pages": pages}
    assert declaration["title"] == current


def test_transfer_rejects_an_unrelated_title_override():
    record = ["1", "1", ['"ru"', '"Штатный ""заголовок"""']]
    with pytest.raises(ValueError, match="differs from the native title"):
        transfer_title({"title": "Отдельный заголовок"}, record)
