# Добавить кнопку с обработчиком в CF

В тестовой конфигурации пять справочников. На обычной форме создания элемента первого справочника три кнопки. Добавим четвёртую, **Probe button**, над кнопкой закрытия. Одно нажатие должно вывести сообщение **Probe clicked**.

Команды выполняются из корня репозитория в одном терминале Bash, в активированном окружении с `v8unpack-agent==0.5.0` и `v8unpack==1.2.13`. Для проверки нужен толстый клиент и Конфигуратор 1С. Установите переменную `ONE` равной пути к исполняемому файлу вашей платформы.

## Извлечь исходное дерево и подготовить пакет формы

```bash
export SAMPLE="$PWD/examples/ordinary_form_edits/cf"
export WORK=$(mktemp -d)
export FORM_DIR='Catalog/Справочник1/CatalogForm/ФормаЭлемента1'

python - <<'PY'
import json
import os
from pathlib import Path
from v8unpack.v8unpack import extract
from v8unpack_agent.ordinary_form_data import capture_ordinary_form

work = Path(os.environ["WORK"])
extract(str(Path(os.environ["SAMPLE"]) / "button.cf"), str(work / "source"),
        processes=1, options={"auto_include": False})
capture = capture_ordinary_form(work / "source", os.environ["FORM_DIR"])
(work / "capture.json").write_text(json.dumps(capture, ensure_ascii=False), encoding="utf-8")
PY
```

## Отредактировать и собрать

Тело обработчика находится в [body.bsl](body.bsl). Команда переносит размеры исходной кнопки и смещает новую на 40 единиц вверх.

```bash
v8unpack-agent add-ordinary-form-button "$WORK/capture.json" "$WORK/edited" \
    --prototype 'Страница1/Закрыть' --name ProbeButton --caption 'Probe button' \
    --handler ProbeClick --handler-body "$SAMPLE/body.bsl" --vertical-offset -40

python - <<'PY'
import os
import shutil
from pathlib import Path
from v8unpack.v8unpack import build

work = Path(os.environ["WORK"])
tree = Path(shutil.copytree(work / "source", work / "build"))
for file in (work / "edited").iterdir():
    shutil.copyfile(file, tree / os.environ["FORM_DIR"] / file.name)
build(str(tree), str(work / "edited.cf"), processes=1, options={"auto_include": False})
PY
```

## Загрузить обе версии и сравнить в 1С

Каждый CF загружается в свою новую файловую базу. При запуске обычного приложения откройте **Операции → Справочники → Справочник1 → Добавить**. В первой базе видны только исходные кнопки. Закройте первый клиент, выполните вторую команду и нажмите **Probe button** один раз. После проверки закройте клиент.

```bash
load_sample() {
    "$ONE" CREATEINFOBASE "File=$WORK/$1;" /DisableStartupDialogs /Out "$WORK/$1-create.log" &&
    "$ONE" DESIGNER /F "$WORK/$1" /LoadCfg "$2" /DisableStartupDialogs /Out "$WORK/$1-load.log" &&
    "$ONE" DESIGNER /F "$WORK/$1" /UpdateDBCfg /DisableStartupDialogs /Out "$WORK/$1-update.log"
}
load_sample before "$SAMPLE/button.cf" && load_sample after "$WORK/edited.cf"
"$ONE" ENTERPRISE /F "$WORK/before" /RunModeOrdinaryApplication /Out "$WORK/before.log"
"$ONE" ENTERPRISE /F "$WORK/after" /RunModeOrdinaryApplication /Out "$WORK/after.log"
grep -c 'Probe clicked' "$WORK/after.log"
```

## Повторно распаковать и проверить

Собранный CF использует два внутренних контейнера. Прямое извлечение такого результата в saby v8unpack 1.2.13 может завершаться ошибкой чтения контейнера. Конфигуратор распаковывает загруженную конфигурацию через `/DumpConfigToFiles`, а скрипт сравнивает потоки макета и модуля в полученных файлах Form.bin.

```bash
"$ONE" DESIGNER /F "$WORK/before" /DumpConfigToFiles "$WORK/original" /DisableStartupDialogs /Out "$WORK/original.log"
"$ONE" DESIGNER /F "$WORK/after" /DumpConfigToFiles "$WORK/repeat" /DisableStartupDialogs /Out "$WORK/repeat.log"
python -m examples.ordinary_form_edits.cf.check_button \
    "$WORK/original" "$WORK/repeat" "$WORK/edited/CatalogForm.obj.bsl"
```

На учебной платформе 8.5.4.1291 под Linux при одном клике журнал содержал одно сообщение `Probe clicked`. После загрузки и повторного извлечения совпали имя, подпись, привязка события и сгенерированный модуль. Остальные элементы целевой формы и четыре соседние обычные формы совпали с исходными.

[Снимок после клика](button-click.jpg)
