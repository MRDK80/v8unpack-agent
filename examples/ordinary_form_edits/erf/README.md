# ERF: заменить запрос СКД и проверить результат

Синтетический [исходный внешний отчёт](input.erf) содержит один набор данных
`НаборДанных1`. Запрос выбирает константу 1 с именем поля `Поле1`.
[Новый запрос](query.txt) выбирает 20 с тем же именем поля, поэтому настройки
вывода продолжают работать. Для выполнения запроса достаточно пустой базы.

## Распаковка, правка, сборка и сравнение

Запустите из корня клона в Bash с активированным окружением Python 3.12
и установленными `v8unpack-agent==0.5.0` и `v8unpack==1.2.13`.
Каждый прогон создаёт отдельный рабочий каталог.

```bash
set -e
EXAMPLE="$PWD/examples/ordinary_form_edits/erf"
WORK=$(mktemp -d)
python - "$EXAMPLE/input.erf" "$WORK/original" <<'PY'
import sys
from v8unpack.v8unpack import extract

extract(sys.argv[1], sys.argv[2], processes=1, options={"auto_include": False})
PY

cp -R "$WORK/original" "$WORK/edited"
TEMPLATE='Template/ОсновнаяСхемаКомпоновкиДанных/Template.bin'
v8unpack-agent replace-skd-query "$WORK/original/$TEMPLATE" "$WORK/new.bin" \
    --dataset НаборДанных1 --query-file "$EXAMPLE/query.txt"
cp "$WORK/new.bin" "$WORK/edited/$TEMPLATE"

python - "$WORK" <<'PY'
import sys
from pathlib import Path
from v8unpack.v8unpack import build, extract

work = Path(sys.argv[1])
options = {"auto_include": False}
build(str(work / "edited"), str(work / "changed.erf"), processes=1, options=options)
extract(str(work / "changed.erf"), str(work / "repeat"), processes=1, options=options)
PY

python "$EXAMPLE/verify.py" "$WORK/original" "$WORK/repeat"
printf '%s\n' "$EXAMPLE/input.erf" "$WORK/changed.erf"
```

[Проверка](verify.py) читает запрос именно из повторно извлечённого ERF.
Она сравнивает набор файлов, их содержимое, остальную часть схемы и байты
секций настроек. Фактический вывод приёмочного прогона:

```text
НаборДанных1: 1 -> 20. Остальная схема, настройки и файлы отчёта совпали.
```

## Ручная проверка в 1С

Из того же терминала запустите клиент. В переменной `ONE` укажите путь к
исполняемому файлу вашей установленной платформы. На стенде использовалась
учебная 1С:Предприятие 8.5.4.1291 под Linux и новая файловая база.

```bash
"${ONE:?Укажите путь к клиенту 1С}" CREATEINFOBASE "File=$WORK/ib;" \
    /DisableStartupDialogs /DisableStartupMessages /Out "$WORK/create.log"
"$ONE" ENTERPRISE /F "$WORK/ib" /RunModeManagedApplication \
    /DisableStartupDialogs /DisableStartupMessages /Out "$WORK/enterprise.log"
```

1. Через **Файл → Открыть** (`Ctrl+O`) выберите первый путь, который напечатал
   скрипт, и подтвердите открытие своего файла. Нажмите **Сформировать**
   (в английском интерфейсе **Generate**). На стенде появилась одна строка со
   значением **1** в колонке **Поле1**. [Снимок исходного отчёта](proof/before.png).
2. Закройте вкладку отчёта. В том же клиенте через **Файл → Открыть** выберите
   второй путь, подтвердите открытие и снова нажмите **Сформировать**.
   Фактический результат — **20** в той же колонке.
   [Снимок пересобранного отчёта](proof/after.png).
