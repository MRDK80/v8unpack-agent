"""Font overrides for ordinary control appearances."""

from dataclasses import dataclass

from examples.ordinary_form_hello.create_from_scratch import quoted


@dataclass(frozen=True)
class ControlFont:
    name: str | None = None
    size_tenths: int | None = None
    bold: bool | None = None
    italic: bool | None = None
    underline: bool | None = None
    strikeout: bool | None = None
    style_item: int | str | None = None

    def wire(self) -> list:
        # The format stores only the overrides named by the mask. Name is
        # written last, although it occupies the lowest bit.
        attributes = (
            (2, self.size_tenths),
            (4, None if self.bold is None else 700 if self.bold else 400),
            (8, None if self.italic is None else int(self.italic)),
            (16, None if self.underline is None else int(self.underline)),
            (32, None if self.strikeout is None else int(self.strikeout)),
            (1, None if self.name is None else quoted(self.name)),
        )
        flags = sum(bit for bit, value in attributes if value is not None)
        base: list = [7, 3, flags]
        if self.style_item is not None:
            reference = [0, self.style_item] if isinstance(self.style_item, str) else [self.style_item]
            base = [7, 2, flags, reference]
        return [*base, *(value for _, value in attributes if value is not None), 1, 100]
