"""Типы элементов с привязкой к данным для классификации, покрытия и контекста формы."""

# Источник: документация платформы 1С + верификация на живых данных (issue #90).
DATA_ELEMENT_TYPES: frozenset[str] = frozenset({
    "Field",
    "InputField",
    "Table",
    "CheckBox",
    "Calendar",
    "Chart",
    "Picture",
})
