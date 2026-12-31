# Проверка защитных контрактов (#952)

[Карта ответственности](trust_boundaries.md) описывает границы API.
В [tests.yml](../.github/workflows/tests.yml) каждый из четырёх обязательных
`pytest / py{3.10,3.12} / {ubuntu,windows}-latest` выполняет полный набор
один раз. Для всех строк ниже обязательны **все четыре** запуска.
Имена в таблице соответствуют файлам `tests/<имя>.py`.

| Требование | Группы в отчёте pytest |
|---|---|
| #953 Входы и получатели | `test_trust_boundaries_issue953` |
| #954 Представление данных | `test_source_delivery_issue954`, `test_fragment_framed_issue460`, `test_search_context_framed_issue459`, `test_cli_representation_issue461` |
| #955 Бюджет форм | `test_form_budget_issue955` |
| #956 Запись и сохранность | `test_derived_files_issue956`, `test_snapshot_publication_issue936` |
| #957 Диагностика | `test_diagnostics_issue957`, `test_output_sanitizer_issue142`, `test_diagnostic_sanitizer_issue301` |
| #958 Метаданные и группы | `test_release_inventory_issue958` |
| #959 Ведомость и хеши | `test_release_sbom_issue959` |
| #960 Решение приложения | `test_verified_export_report_issue960`, `test_action_validation_issue483` |
| #961 Полнота отчёта | `test_contract_execution_issue961` |

Шаг `Check protective contracts` читает локальный JUnit XML и выводит
в сводку job только имена групп и число успешных тестов. Отсутствие
группы, пропуск или ошибка в обязательной группе прерывает job.
Сырые XML с путями и именем машины не загружаются. Для локальной проверки
в окружении проекта укажите путь к временному отчёту вне дерева исходников.

```bash
python -m pytest -q --junitxml=../contracts.xml
python scripts/check_contracts.py ../contracts.xml
```

Оба обязательных `lint / ruff + mypy` проверяют код на Python 3.12.
В `lint / ruff + mypy / ubuntu-latest` дополнительно выполняется
[проверка сборки #958 и #959](release_inventory.md) в отдельном окружении.
Шаг `Verify package metadata and CycloneDX` выводит SHA checkout и
хеши файлов. Артефакт `verification` содержит именно эту пару пакетов,
опись и SBOM. Для PR SHA пробного слияния в checkout может отличаться
от head SHA ветки. Выпуск и публикация в этот маршрут не входят.

Для тестов нужны только синтетические данные. Установка зависимостей
требует доступа к пакетам. Временные каталоги должны поддерживать жёсткие
ссылки. Дополнительные проверки символьных ссылок могут пропускаться
без соответствующих прав. Отдельный [исполнитель Linux](snapshot_report_executor.md)
использует dirfd и не проверяется на Windows. Эти платформенные случаи
вне перечисленных обязательных групп. Замеры времени и памяти из
[методики #955](scan_forms.md) зависят от машины и выполняются отдельно.
