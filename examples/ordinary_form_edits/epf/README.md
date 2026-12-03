# Удаление пункта меню в EPF

В синтетической обработке [menu.epf](menu.epf) на нижней командной панели рядом стоят «Действие4» и «Действие3». У видимой кнопки «Действие4» внутреннее имя `Действие3`. CLI использует именно это имя. После удаления соседняя кнопка «Действие3» остаётся работоспособной.

## Распаковка, правка и сборка

Выполните из корня репозитория в терминале Bash с активированным окружением Python, где установлены `v8unpack-agent==0.5.0` и `v8unpack==1.2.13`.

```bash
EXAMPLE="$PWD/examples/ordinary_form_edits/epf"
RUN=$(mktemp -d)
WORK="$RUN/epf"

python "$EXAMPLE/run.py" extract "$WORK"
v8unpack-agent remove-ordinary-form-menu-item "$WORK/capture.json" "$WORK/edited" \
    --panel Страница1/ОсновныеДействияФормы --name Действие3
python "$EXAMPLE/run.py" build "$WORK"
```

Первый шаг создаёт нормализованное дерево `source` и пакет `capture.json` для `Form/Форма`. CLI записывает четыре изменённых файла в `edited`. Сборка переносит их в копию дерева владельца и создаёт `$WORK/menu-edited.epf`. Для извлечения и сборки используются один процесс и `auto_include=False`.

## Открытие в 1С и сравнение

В той же оболочке задайте `ONE` равным пути к исполняемому файлу толстого клиента. Пример команд для установки с `1cv8t` в PATH:

```bash
ONE=${ONE:-$(command -v 1cv8t)}
"$ONE" CREATEINFOBASE "File=$RUN/ib;Locale=ru_RU;" /Lru \
    /DisableStartupMessages /DisableStartupDialogs /Out "$RUN/create.log"
"$ONE" ENTERPRISE /F "$RUN/ib" /Execute "$EXAMPLE/menu.epf" \
    /RunModeOrdinaryApplication /Lru /VLru_RU /Out "$RUN/before.log"
"$ONE" ENTERPRISE /F "$RUN/ib" /Execute "$WORK/menu-edited.epf" \
    /RunModeOrdinaryApplication /Lru /VLru_RU /Out "$RUN/after.log"
```

В каждом сеансе подтвердите открытие тестовой обработки. Осмотрите нижнюю панель, один раз нажмите «Действие3» и закройте клиент.

| Что проверить | Исходная EPF | Пересобранная EPF |
|---|---|---|
| Пункты слева от «Действие2» | «Действие4», «Действие3» | «Действие3» |
| Один клик по «Действие3» | Одно сообщение `Neighbor works` | Одно сообщение `Neighbor works` |

## Повторное извлечение и фактический результат

```bash
python "$EXAMPLE/run.py" verify "$WORK"
grep -Fc 'Neighbor works' "$RUN/before.log" "$RUN/after.log"
```

Скрипт извлекает собранный файл в новый каталог `repeat` и сверяет пакет формы с исходным, учитывая одно предусмотренное изменение. В проверенном прогоне число позиций нижней панели уменьшилось с 7 до 6, включая разделитель. Все оставшиеся записи и BSL-модуль совпали. В учебной 1С 8.5.4.1291 под Linux каждый журнал содержал ровно одно сообщение `Neighbor works`. [Исходная форма после клика](before.png) · [Пересобранная форма после клика](after.png).
