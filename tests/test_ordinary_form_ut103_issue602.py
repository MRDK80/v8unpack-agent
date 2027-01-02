"""Verify the three published UT ordinary form profiles without proprietary inputs."""

import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from examples.ordinary_form_generator.generate import generate

PROFILES = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_ut103"
ENUMS = ("ВидыДоговоровКонтрагентов", "Важность", "СтадииВзаимоотношенийСПокупателями", "ABCКлассификация")
CATALOGS = (
    "ТипыЦенНоменклатуры",
    "ТипыЦенНоменклатурыКонтрагентов",
    "Контрагенты",
    "КонтактныеЛицаКонтрагентов",
    "ИсточникиИнформацииПриОбращенииПокупателей",
    "Номенклатура",
    "Организации",
    "Склады",
    "Валюты",
    "ЕдиницыИзмерения",
)


def _type_id(kind, name):
    return str(uuid5(NAMESPACE_URL, f"test.ordinary-forms/{kind}Ref.{name}"))


def _write_metadata(root, folder, kind, name, extra=""):
    directory = root / folder
    directory.mkdir(exist_ok=True, parents=True)
    (directory / f"{name}.xml").write_text(
        f"<MetaDataObject><{kind}><Properties><Name>{name}</Name></Properties>"
        f"{extra}</{kind}></MetaDataObject>",
        encoding="utf-8",
    )


def _metadata(root):
    for folder, kind, names in (("Enums", "Enum", ENUMS), ("Catalogs", "Catalog", CATALOGS)):
        for name in names:
            _write_metadata(
                root, folder, kind, name,
                f'<InternalInfo><GeneratedType name="{kind}Ref.{name}"><TypeId>{_type_id(kind, name)}</TypeId>'
                "</GeneratedType></InternalInfo>",
            )
    attributes = {
        "ВидДоговора": "<Type>cfg:EnumRef.ВидыДоговоровКонтрагентов</Type>",
        "ТипЦен": (
            "<Type>cfg:CatalogRef.ТипыЦенНоменклатуры</Type>"
            "<Type>cfg:CatalogRef.ТипыЦенНоменклатурыКонтрагентов</Type>"
        ),
        "ПроцентПредоплаты": (
            "<Type>xs:decimal</Type><NumberQualifiers><Digits>5</Digits><FractionDigits>2</FractionDigits>"
            "<AllowedSign>Nonnegative</AllowedSign></NumberQualifiers>"
        ),
        "РеализацияНаЭкспорт": "<Type>xs:boolean</Type>",
    }
    child_objects = "".join(
        f"<Attribute><Properties><Name>{name}</Name><Type>{pattern}</Type></Properties></Attribute>"
        for name, pattern in attributes.items()
    )
    _write_metadata(
        root, "Catalogs", "Catalog", "ДоговорыКонтрагентов",
        '<InternalInfo><GeneratedType name="CatalogRef.ДоговорыКонтрагентов">'
        f'<TypeId>{_type_id("Catalog", "ДоговорыКонтрагентов")}</TypeId>'
        '</GeneratedType></InternalInfo>'
        f"<ChildObjects>{child_objects}</ChildObjects>",
    )
    _write_metadata(root, "Documents", "Document", "ПоступлениеТоваровУслуг")


def _build(profile, tmp_path):
    metadata = tmp_path / "synthetic-metadata"
    _metadata(metadata)
    output = tmp_path / "generated"
    assert generate(PROFILES / f"{profile}.json", output, metadata).is_file()
    form = output / "repeat" / "Form" / "MainForm"
    elements = json.loads((form / "Form.elem.json").read_text(encoding="utf-8-sig"))
    attributes = {prop["name"]: prop["raw"][5] for prop in elements["props"]}
    return elements["data"], attributes, (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")


def test_contract_epf_preserves_compound_price_binding_and_events(tmp_path):
    controls, attributes, module = _build("record_contract", tmp_path)
    assert attributes["Price"] == [
        '"Pattern"',
        ['"#"', _type_id("Catalog", "ТипыЦенНоменклатуры")],
        ['"#"', _type_id("Catalog", "ТипыЦенНоменклатурыКонтрагентов")],
    ]
    assert attributes["Advance"] == ['"Pattern"', ['"N"', "5", "2", "1"]]
    price = controls["Card/CardTabs/Additional/PriceField"]
    assert price["prop"] == "Price"
    assert price["raw"][2][1] == attributes["Price"]
    assert [action[2][1] for action in price["raw"][2][4][1:]] == ['"BeginPriceChoice"', '"ClearPrice"']
    assert controls["Card/KindField"]["prop"] == "ContractKind"
    assert "Процедура SaveDraft(" in module
    assert "Процедура CancelDraft(" in module


def test_counterparty_epf_preserves_head_labels_and_contact_types(tmp_path):
    controls, attributes, module = _build("counterparty", tmp_path)
    assert controls["Card/HeadField"]["prop"] == "Head"
    assert attributes["Head"] == ['"Pattern"', ['"#"', _type_id("Catalog", "Контрагенты")]]
    for attribute in ("Reliability", "Stage", "Category", "Origin"):
        assert controls[f"Card/{attribute}Value"]["prop"] == attribute
        assert attributes[attribute][1][0] == '"S"'
        assert attributes[attribute][2][0] == '"#"'
    assert controls["Card/Events"]["prop"] == "Contacts"
    assert controls["Card/EventOwnerField"]["prop"] == "EventOwner"
    assert attributes["EventOwner"] == attributes["Head"]
    owner_events = controls["Card/EventOwnerField"]["raw"][2][4]
    assert owner_events[1][2][1] == '"RefreshRelationships"'
    assert "Процедура RefreshAfterOpen()" in module
    assert 'УстановитьПараметр("Контрагент", EventOwner)' in module
    for register in ("СтадииВзаимоотношенийСПокупателями", "ABCКлассификацияПокупателей",
                     "ИсточникИнформацииПриОбращении", "НадежностьПоставщиков"):
        assert f"РегистрСведений.{register}.СрезПоследних(" in module
    assert 'Новый ОписаниеТипов("СправочникСсылка.КонтактныеЛицаКонтрагентов")' in module
    assert 'УстановитьДействие("НачалоВыбора", Новый Действие("BeginContactChoice"))' in module
    assert 'УстановитьДействие("ОкончаниеВводаТекста", Новый Действие("ResolveContactInput"))' in module


def test_receipt_epf_preserves_table_binding_and_recalculation(tmp_path):
    controls, attributes, module = _build("record_receipt", tmp_path)
    assert attributes["ReceiptDate"] == ['"Pattern"', ['"D"']]
    for attribute, catalog in {
        "Organization": "Организации", "Supplier": "Контрагенты", "Agreement": "ДоговорыКонтрагентов",
        "Warehouse": "Склады", "Currency": "Валюты",
    }.items():
        assert attributes[attribute] == ['"Pattern"', ['"#"', _type_id("Catalog", catalog)]]
        assert controls[f"Card/{attribute}Field"]["prop"] == attribute
    assert controls["Card/Items"]["prop"] == "Rows"
    assert 'Новый ОписаниеТипов("СправочникСсылка.Номенклатура")' in module
    assert 'Новый ОписаниеТипов("СправочникСсылка.ЕдиницыИзмерения")' in module
    assert 'УстановитьДействие("НачалоВыбора", Новый Действие("BeginUnitChoice"))' in module
    assert "Документ.ВалютаДокумента = Currency;" in module
    assert "НоваяСтрока.ЕдиницаИзмерения = СтрокаЧерновика.Unit;" in module
    assert "НоваяСтрока.Коэффициент = СтрокаЧерновика.Unit.Коэффициент;" in module
    assert "КвалификаторыЧисла(15, 3, ДопустимыйЗнак.Неотрицательный)" in module
    for column in ("Quantity", "Price"):
        assert f'Колонки.{column}.ЭлементУправления.УстановитьДействие("ПриИзменении",' in module
    assert "Колонки.Amount.ТолькоПросмотр = Истина;" in module
    assert "РежимЗаписиДокумента.Запись" in module


def test_receipt_post_command_can_be_invoked_from_the_epf(tmp_path):
    controls, _, module = _build("record_receipt", tmp_path)
    panel_commands = controls["Card/Actions"]["raw"][2][1][7]
    action_count = int(panel_commands[4])
    handlers = {action[4][1] for action in panel_commands[5:5 + action_count]}
    assert {'"SaveReceipt"', '"PostReceipt"'} <= handlers
    load_receipt = module.split("Процедура LoadSavedReceipt(Ссылка) Экспорт", 1)[1]
    load_receipt = load_receipt.split("КонецПроцедуры", 1)[0]
    assert "ReceiptDate = Документ.Дата;" in load_receipt
    assert "Organization = Документ.Организация;" in load_receipt
    assert "Запись.Unit = Товар.ЕдиницаИзмерения;" in load_receipt
    assert "Документ.Записать(РежимЗаписиДокумента.Проведение, РежимПроведенияДокумента.Неоперативный)" in module
