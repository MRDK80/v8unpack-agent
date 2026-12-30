"""Observed ordinary table paths through the settings composer."""

from .type_patterns import (
    SETTINGS_COMPOSER_OUTPUT_PARAMETERS_UUID,
    SETTINGS_COMPOSER_STRUCTURE_UUID,
)

_PARAMETERS_PROVIDER = "b803753d-24b9-46e1-8a96-74cc73cb1b5d"
_AVAILABLE_FIELDS = "9d9f5b23-a154-4b09-8a43-d8f7cbcff42e"

REPORT_COMPOSER_MEMBER = "b9754f01-29e9-11d6-a3c7-0050bae0a776"
REPORT_FILTER_PATH = (("0", REPORT_COMPOSER_MEMBER), ("0",), ("1",))
SETTINGS_COMPOSER_FILTER_UUID = "f6841c6b-6c71-4c82-ae9e-d08b49db326c"

# Console and report structure settings use the same selectors, types and providers.
_ROW_TABLES = {
    2: ("6217eee1-6289-49d2-9315-d87888cd2d62", _PARAMETERS_PROVIDER, [2, 0]),
    3: (SETTINGS_COMPOSER_FILTER_UUID, "44c6793c-98d3-4635-bbfe-58bbded2bb4e", [3, 0, 0]),
    4: ("e2e2f2e9-e309-4212-9c70-3ab32dd93b4d", "5d52334a-6752-4bd6-9544-f879216de4d9", [1]),
    5: ("a549d202-3b0a-420b-ab2b-6b396fd38da2", "7e0c08b7-bc6b-4422-9d63-d6cae918e5d2", [1]),
    6: ("11743ff3-2db3-4cfc-9404-90ed8209437f", "ee5b5ab5-3a8d-41ae-b8a3-a18d4f7ef07c", [1]),
    7: ("93de27ad-a2d8-4b10-a82b-483c9b0648fe", "de52c514-c814-4fe9-9ce1-6c80734b7bc2", [2, 0]),
    8: (SETTINGS_COMPOSER_OUTPUT_PARAMETERS_UUID, _PARAMETERS_PROVIDER, [2, 0]),
    9: ("58f85874-8948-4976-b0a6-b1b5fee095ba", "93c7a11a-e116-40d6-a99d-5ef45c7d3ca6", [1]),
}

REPORT_SETTINGS_TYPES = {
    0: _ROW_TABLES[2][0],
    1: SETTINGS_COMPOSER_FILTER_UUID,
    3: _ROW_TABLES[6][0],
    4: _ROW_TABLES[7][0],
}

SETTINGS_COMPOSER_DIRECT_PATHS = {
    **{(0, selector): (SETTINGS_COMPOSER_STRUCTURE_UUID, uid) for selector, uid in REPORT_SETTINGS_TYPES.items()},
    (0, 5): (SETTINGS_COMPOSER_STRUCTURE_UUID, SETTINGS_COMPOSER_OUTPUT_PARAMETERS_UUID),
    (0, 6): (SETTINGS_COMPOSER_STRUCTURE_UUID, _ROW_TABLES[9][0]),
    (0, 2, 0): (SETTINGS_COMPOSER_STRUCTURE_UUID, _ROW_TABLES[5][0], _AVAILABLE_FIELDS),
}

SETTINGS_COMPOSER_ROW_PATHS: dict[tuple[int, ...], tuple[str, ...]] = {
    (selector,): (type_id,) for selector, (type_id, _, _) in _ROW_TABLES.items()
}
SETTINGS_COMPOSER_ROW_PATHS.update({
    (selector, 0): (_ROW_TABLES[selector][0], _AVAILABLE_FIELDS) for selector in (3, 4, 5, 6)
})

SETTINGS_COMPOSER_ROW_PROVIDERS = {
    type_id: [provider, body] for type_id, provider, body in _ROW_TABLES.values()
}
SETTINGS_COMPOSER_ROW_PROVIDERS[_AVAILABLE_FIELDS] = ["52443d85-454a-4d26-8c5d-e0fc71a8e23b", [2, 0]]
