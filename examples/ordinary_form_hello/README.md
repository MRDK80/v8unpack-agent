# Обратная сборка обычной формы EPF с одной кнопкой

`template.epf` содержит одну обычную форму версии элементов `0-27` и одну
кнопку. Ее обработчик `SayHello` вызывает `Сообщить("Привет!");`.
Шаблон подготовлен из тестовой обработки и записи кнопки из тестовой
конфигурации. Для сборки используется дерево владельца этого шаблона.

## Извлечение, сборка и сравнение

Из корня репозитория, в окружении с установленным `v8unpack-agent`,
выполните команды в одном терминале Bash:

```bash
export WORK=$(mktemp -d)
python - <<'PY'
import os
import shutil
from pathlib import Path

from v8unpack.v8unpack import build, extract
from v8unpack_agent.ordinary_form_data import capture_ordinary_form
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form

work = Path(os.environ["WORK"])
source = work / "source"
options = {"auto_include": False}
extract("examples/ordinary_form_hello/template.epf", str(source), processes=1, options=options)
form_dir = "Form/Форма"
capture = capture_ordinary_form(source, form_dir)
assert len(list(source.rglob("*.elem.json"))) == 1
assert [node["type"] for node in capture["elements"]["tree"]] == ["Button"]
assert not list(source.rglob("Form.bin"))

tree = Path(shutil.copytree(source, work / "build"))
for path in restore_ordinary_form(capture, work / "restored"):
    shutil.copyfile(path, tree / form_dir / path.name)
rebuilt = work / "rebuilt.epf"
build(str(tree), str(rebuilt), processes=1, options=options)

repeat = work / "repeat"
extract(str(rebuilt), str(repeat), processes=1, options=options)
actual = capture_ordinary_form(repeat, form_dir)
assert all(capture[key] == actual[key] for key in ("identity", "elements", "module"))
print(f"UUID, элементы и модуль совпали. Собранный EPF: {rebuilt}")
PY
```

## Проверка в 1С

Откройте `$WORK/rebuilt.epf` в обычном приложении 1С:Предприятия в
отдельной временной базе. Например, с учебным клиентом Linux:

```bash
ONE=/opt/1cv8t/x86_64/8.5.4.1291/1cv8t
"$ONE" CREATEINFOBASE "File=$WORK/ib;" /DisableStartupMessages /DisableStartupDialogs
"$ONE" ENTERPRISE /F "$WORK/ib" /RunModeOrdinaryApplication /Execute "$WORK/rebuilt.epf"
```

Нажмите единственную кнопку формы. В панели сообщений должна появиться
одна строка «Привет!». В проверенном английском интерфейсе кнопка
отображалась без подписи.

В [прогоне #585](https://github.com/MRDK80/v8unpack-agent/issues/585) этот
результат подтвержден на saby v8unpack 1.2.13 и учебной 1С 8.5.4.1291.

## Создание EPF с нуля

[Скрипт create_from_scratch.py](create_from_scratch.py) сам формирует
метаданные обработки, макет одной обычной формы и BSL-модуль. Он
генерирует новые UUID и передает файлы в `v8unpack.build`. На вход
подается только путь для результата. Скрипт не читает готовый EPF,
распакованное дерево или `Form.bin`.

Из корня репозитория выполните:

```bash
WORK=$(mktemp -d)
python examples/ordinary_form_hello/create_from_scratch.py "$WORK/generated"
```

Откройте `$WORK/generated/hello.epf` в обычном приложении 1С. Например,
для учебного клиента Linux:

```bash
ONE=/opt/1cv8t/x86_64/8.5.4.1291/1cv8t
"$ONE" CREATEINFOBASE "File=$WORK/ib;" /DisableStartupMessages /DisableStartupDialogs
"$ONE" ENTERPRISE /F "$WORK/ib" /RunModeOrdinaryApplication /Execute "$WORK/generated/hello.epf"
```

В [прогоне #587](https://github.com/MRDK80/v8unpack-agent/issues/587) одна
обычная форма открылась в 1С:Предприятии 8.5.4.1291. Одно нажатие кнопки
**Hello** вывело одну строку **«Привет!»**. После повторного извлечения
saby v8unpack 1.2.13 подтвердил одну форму, кнопку `HelloButton` и
обработчик `SayHello`. Генератор рассчитан на этот пример формата `0-27`.

[Исследование #591](../../docs/research/ordinary_form_issue591/README.md) развивает пример до карточки договора с двумя полями, вложенной панелью и командой. В протоколе приведены команды сборки и фактический вывод 1С.

[Три аналога форм УТ 10.3](../../docs/research/ordinary_form_issue591/ut-forms.md) показывают выбор даты и условий договора, переходы между вкладками контрагента и редактирование табличных строк поступления.
