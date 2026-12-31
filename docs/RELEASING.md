# Выпуск v8unpack-agent

Этот документ описывает воспроизводимый выпуск wheel и sdist через GitHub Actions и PyPI Trusted Publishing. Обычный CI остаётся в `.github/workflows/tests.yml`; `.github/workflows/release.yml` отвечает только за release/deployment.

## Проверенная upstream-зависимость

Upstream опубликовал `v8unpack==1.2.13` в PyPI. Wheel установлен с `--no-cache-dir` из основного индекса в чистое окружение: версия подтверждена через package metadata, `ExternalReport` зарегистрирован, публичный `.erf` fixture успешно распакован в четыре файла. Минимальная runtime-зависимость зафиксирована как `v8unpack>=1.2.13`.

Release validator продолжает блокировать direct/VCS и локальные runtime dependencies. История проверки upstream-релиза зафиксирована в `saby-integration/v8unpack#30`.

## Источник версии

Единственный источник версии — статическое поле `project.version` в `pyproject.toml`. Git-тег не вычисляет версию, а подтверждает её и обязан иметь вид `v<version>`. Например, версии `0.1.0` соответствует тег `v0.1.0`. Несовпадение блокирует workflow до upload.

## Защита публикации

- Production publish запускается только push тега `v*`.
- `workflow_dispatch` предназначен только для TestPyPI.
- Release commit должен находиться в истории `main`.
- Для того же SHA должен существовать успешный запуск `tests.yml`.
- Job `publish` получает только `id-token: write`.
- Постоянные PyPI API tokens не используются.
- Job `publish` скачивает уже проверенные artifacts и не выполняет checkout или сборку.
- Environment `pypi` должен иметь required reviewer и ограничение deployment.
- Для TestPyPI используется отдельный environment `testpypi` и отдельный trusted publisher.
- Для тегов `v*` рекомендуется ruleset, разрешающий создание только maintainer.

## Подготовка release candidate

До выпуска повторите [замеры статического анализа](research/static_measurement.md)
на зафиксированных корпусах. Сверьте расхождения с предыдущим замером.

1. Дождаться публикации upstream dependency и подтвердить её функциональным probe.
2. Заменить VCS dependency на проверенную индексную версию.
3. Установить `project.version` равным выпускаемой версии, например `0.1.0` или `0.1.0rc1`.
4. Обновить CHANGELOG и release notes, а также README (текущая версия и состав) в том же release-PR: PyPI показывает README из release commit, и опубликованную версию исправить нельзя (`0.3.0` вышла с README, где указана `0.2.0`; #421).
5. Собрать wheel и sdist локально.
6. Выполнить `twine check` и install smoke из обоих artifacts.
7. Запустить Ruff, Mypy и полный Pytest.
8. Влить PR в `main` только после зелёного CI.
9. Запустить TestPyPI через `workflow_dispatch` и проверить metadata без смешивания индексов.
10. После отдельного подтверждения создать защищённый тег, точно соответствующий версии из `pyproject.toml` и начинающийся с `v`.
11. Одобрить deployment в environment `pypi`.
12. Проверить установку опубликованной версии без локального cache.

## Финальный релиз

После успешного release candidate подготовить отдельное изменение версии на `0.1.0`, повторить все проверки и создать тег `v0.1.0` только на проверенном commit в `main`. GitHub Release создаётся отдельным подтверждённым действием и использует те же wheel и sdist. `release.yml` его не создаёт: после публикации и сверки SHA-256 артефактов workflow и PyPI создать GitHub Release для тега (`gh release create <тег> --verify-tag`) и сверить digest его файлов (#416; для `0.2.0` шаг был пропущен и выполнен позже).

## Локальная проверка artifacts

Перед тегом выполнить сборку из чистого дерева:

```bash
python -m pip install --upgrade build twine
python -m build
python -m twine check dist/*
```

Проверяются ровно один wheel и один sdist, корректные Name/Version/Requires-Dist, наличие LICENSE и README, обе команды из `[project.scripts]`, отсутствие тестов, локальных путей, credentials и временных artifacts. Wheel должен иметь tag `py3-none-any`, если состав пакета остаётся платформенно независимым.

Install smoke выполняется для wheel и sdist на Ubuntu и Windows с Python 3.10 и 3.12. После установки каждого архива запустить `python scripts/smoke_release.py` из корня проекта в соответствующем окружении. Скрипт вызывает `v8unpack-agent-run --help` и `v8unpack-agent --help` во временном каталоге без `PYTHONPATH`. Команда `v8unpack-agent restore-ordinary-form` восстанавливает синтетическую форму `ordinary-form/1`. Проверяются состав каталога и содержимое `Form.json`, `Form.id.json`, `Form.elem.json` и `Form.obj.bsl`. Для режимов `legacy` и `framed` проверяются отчёты и размеры промптов.

[Инвентарь проверочной сборки](release_inventory.md) описывает отдельную сверку зависимостей wheel и sdist без публикации пакета.

## Восстановление после ошибки

PyPI artifact одной версии нельзя заменить. При ошибке необходимо остановить дальнейшие действия, при опасном дефекте пометить релиз yanked и выпустить новую версию. Для ошибки в `0.1.0` следующей обычной версией будет `0.1.1`; удаление и повторная загрузка `0.1.0` запрещены.

README разрешается переключить на утверждение `pip install v8unpack-agent` только после фактической production-публикации и post-publish smoke test.
