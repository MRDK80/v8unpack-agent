# Инвентарь проверочной сборки

Из чистого checkout в Bash на Ubuntu с Python 3.12 создайте отдельное окружение.
Используйте новый каталог `verification` и снимите `PYTHONPATH`, чтобы исключить
пакеты из рабочего окружения. Команды не публикуют пакет.

```bash
unset PYTHONPATH
python -m venv .venv-verify
source .venv-verify/bin/activate
python -m pip install -r scripts/release-tools.txt
python -m build --no-isolation --outdir verification/dist
python -m pip install "$(echo verification/dist/*.whl)[dev,test]"
python scripts/release_inventory.py verification
```

В `verification/inventory.json` для единственной пары wheel и sdist записаны
имена файлов, SHA-256 и отдельные списки `mismatches`. Сверяются имя,
версия, ограничение Python, все `Provides-Extra` и `Requires-Dist` по
`pyproject.toml`, включая маркеры и повторения. Читаются `METADATA` wheel
и корневой `PKG-INFO` sdist. Расхождение даёт код 1 и пустой `packages`.
Отсутствующие, лишние или некорректные архивы и ошибки разрешения зависимостей
также останавливают проверку. Используйте только свою проверочную сборку.

Каждая запись `packages` описывает связь в конкретном окружении. Для прямой
связи `source` указывает объявление или venv, для транзитивной — родителя.
Версии и активные транзитивные требования взяты из установленных метаданных.
Группы `runtime`, `build`, `test`, `dev` и `tools` различают обязательные
библиотеки, backend, тесты, разработку и инструменты проверки. Сборка
с `--no-isolation` внутри отдельного venv делает версии backend наблюдаемыми.
Внешние индексы и пути в опись не входят. Прямые инструменты закреплены,
остальные версии могут отличаться между запусками и платформами.

Для остальных extras (`fast`, `local-model`) поле `declared_only` содержит
объявленные ограничения из `pyproject.toml`. Разрешение их графов,
установка модели и загрузка весов не выполняются. Общая зависимость может
при этом иметь измеренную версию в другой группе. Опись не заменяет
[проверки выпуска](RELEASING.md) или lock-файл.
