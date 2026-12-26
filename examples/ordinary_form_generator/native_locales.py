"""Read localized captions from serialized ordinary-form records."""


def serialized_text(value: str) -> str:
    """Decode one quoted 1C string, including escaped literal quote pairs."""
    if not isinstance(value, str) or len(value) < 2 or value[0] != '"' or value[-1] != '"':
        raise ValueError("expected a quoted serialized string")
    content = value[1:-1]
    if '"' in content.replace('""', ''):
        raise ValueError("unpaired quote in a serialized string")
    return content.replace('""', '"')


def localized_text(record: list, language: str = "ru") -> str:
    """Select a language from a 0-27 localized caption record."""
    if len(record) < 2 or str(record[0]) != "1" or not str(record[1]).isdigit():
        raise ValueError("expected a localized caption record")
    if len(record) != int(record[1]) + 2:
        raise ValueError("localized caption count does not match entries")
    for pair in record[2:]:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("invalid localized caption entry")
        if serialized_text(pair[0]) == language:
            return serialized_text(pair[1])
    return ""
