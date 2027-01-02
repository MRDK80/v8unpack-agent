"""Verify synchronous table initialization creates screens before using them."""

import json

from examples.ordinary_form_generator.generate import generate


def test_synchronous_initializer_creates_missing_screen_columns_before_actions(tmp_path):
    source = tmp_path / "description.json"
    columns = [
        {"name": "Key", "title": "Key label", "type": "string", "onChange": "Track"},
        {"name": "Fixed", "title": "Fixed label", "type": "number", "readOnly": True},
    ]
    source.write_text(json.dumps({
        "version": 1, "title": "Table initialization", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [4, 4, 150, 80],
             "columns": columns},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "// @DeclaredTables\nПроцедура Track(Элемент)\nКонецПроцедуры\nInitializeDeclaredTables();\n",
        encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.obj.bsl"
    compiled = form.read_text(encoding="utf-8-sig")
    statements = [
        "ТаблицаФормы.СоздатьКолонки();",
        "Для Каждого КолонкаДанных Из Rows.Колонки Цикл",
        "Если ТаблицаФормы.Колонки.Найти(КолонкаДанных.Имя) = Неопределено Тогда",
        "ЭкраннаяКолонка = ТаблицаФормы.Колонки.Добавить(КолонкаДанных.Имя);",
        "ЭкраннаяКолонка.Данные = КолонкаДанных.Имя;",
        "ЭкраннаяКолонка.ТекстШапки = КолонкаДанных.Заголовок;",
        "ЭкраннаяКолонка.ЭлементУправления.ТипЗначения = КолонкаДанных.ТипЗначения;",
        'ТаблицаФормы.Колонки.Key.ЭлементУправления.УстановитьДействие("ПриИзменении", Новый Действие("Track"));',
        "ТаблицаФормы.Колонки.Fixed.ТолькоПросмотр = Истина;",
    ]
    offsets = [compiled.index(statement) for statement in statements]
    assert offsets == sorted(offsets)
