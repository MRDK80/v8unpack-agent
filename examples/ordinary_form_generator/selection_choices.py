"""Saved values and presentations of an ordinary selection field."""

from dataclasses import dataclass

from examples.ordinary_form_hello.create_from_scratch import quoted

_PRESENTATION_TYPE = "87024738-fc2a-4436-ada1-df79d395c424"


@dataclass(frozen=True)
class Choice:
    id: int
    value: list
    presentation: str | dict[str, str]

    def wire(self) -> list:
        captions = self.presentation
        if isinstance(captions, str):
            captions = {"en": captions, "ru": captions}
        localized: list[int | str] = [len(captions)]
        for language, text in captions.items():
            localized.extend((quoted(language), quoted(text)))
        return [2, self.id, 2, self.value, ['"#"', _PRESENTATION_TYPE, localized], 0]


@dataclass(frozen=True)
class ChoiceList:
    items: tuple[Choice, ...]
    last_id: int

    def wire(self) -> list:
        columns = [
            2,
            [0, '"Value"', ['"Pattern"'], quoted("Значение"), 10],
            [1, '"Presentation"', ['"Pattern"', ['"#"', _PRESENTATION_TYPE]], quoted("Представление"), 10],
        ]
        rows = [1, len(self.items), *(choice.wire() for choice in self.items)]
        return [8, columns, [2, 2, 0, 0, 1, 1, rows, -1, self.last_id]]
