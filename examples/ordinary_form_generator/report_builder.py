"""Property selectors and table providers for ordinary report builder collections."""

REPORT_BUILDER_UUID = "0dda99d9-ae9f-43d2-b7ac-44f3fb0d4059"

REPORT_BUILDER_FILTER_UUID = "4652c4ec-1d1d-4af4-b835-e33fcb43af8c"
AVAILABLE_FIELDS_UUID = "4d599114-9432-447f-ab67-2d9aafbce68e"
_ORDER = "0bbd3a56-3629-40a6-bf30-f3ea76d721a5"
_SELECTED = "12cf13c1-b5a6-4d5b-b089-f8faad42f56d"
_DIMENSIONS = "c7a7b7cd-91cd-41cc-9790-e0e9fa39e766"
_FORMAT = "7dd764b6-b22f-4712-8edc-c0d634340e60"

REPORT_BUILDER_PROPERTIES = {
    "отбор": (0, REPORT_BUILDER_FILTER_UUID),
    "доступныеполя": (1, AVAILABLE_FIELDS_UUID),
    "порядок": (2, _ORDER),
    "выбранныеполя": (3, _SELECTED),
    "измерениястроки": (4, _DIMENSIONS),
    "измеренияколонки": (5, _DIMENSIONS),
    "условноеоформление": (6, _FORMAT),
}

AVAILABLE_FIELDS_SETTINGS = {"order": (2, 0, 0, 0, 1), "select": (2, 1, 0, 0, 0)}

REPORT_BUILDER_PROVIDERS = {
    REPORT_BUILDER_FILTER_UUID: ["0e9cdf36-6766-4c9d-b31b-08edb1404abb", [2]],
    _ORDER: ["de673751-81ff-41a8-8de6-39bc49971960", [1]],
    _DIMENSIONS: ["788d52cc-d78d-4830-bf07-f880b1a63efe", [1]],
    _SELECTED: ["72ef1f4c-2696-40ac-ac9a-9aee494a1b07", [1]],
    AVAILABLE_FIELDS_UUID: ["faf09f19-d53d-4c77-b74f-c58f57530346", list(AVAILABLE_FIELDS_SETTINGS["order"])],
    _FORMAT: ["add2dce3-ca1f-4e62-ba6a-dfa47bda01d6", [1]],
}
