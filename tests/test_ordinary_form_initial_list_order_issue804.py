"""An external ordinary form restores the native metadata list's first order."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_KINDS = {
    "CatalogList": ("Catalog", "Catalogs", "Наименование"),
    "ExchangePlanList": ("ExchangePlan", "ExchangePlans", "Наименование"),
    "DocumentList": ("Document", "Documents", "Дата"),
    "TaskList": ("Task", "Tasks", "Дата"),
    "BusinessProcessList": ("BusinessProcess", "BusinessProcesses", "Дата"),
    "DocumentJournalList": ("DocumentJournal", "DocumentJournals", "Дата"),
    "AccumulationRegisterList": ("AccumulationRegister", "AccumulationRegisters", "Период"),
    "InformationRegisterList": ("InformationRegister", "InformationRegisters", None),
    "ChartOfCharacteristicTypesList": (
        "ChartOfCharacteristicTypes", "ChartsOfCharacteristicTypes", "ЭтоГруппа, Наименование",
    ),
}


def _source(tmp_path, family, *, order="absent", before_open=True, presentation="AsDescription",
            hierarchical=True, folders_on_top=True):
    owner, directory, _ = _KINDS[family]
    metadata = tmp_path / directory / "Sample.xml"
    metadata.parent.mkdir(exist_ok=True)
    metadata.write_text(f"""<MetaDataObject><{owner}>
      <InternalInfo><GeneratedType name="{family}.Sample">
        <TypeId>d5269a84-46c1-450c-bc43-0ead82bbfb88</TypeId>
      </GeneratedType></InternalInfo>
      <Properties><Name>Sample</Name><DefaultPresentation>{presentation}</DefaultPresentation>
        <Hierarchical>{str(hierarchical).lower()}</Hierarchical>
        <FoldersOnTop>{str(folders_on_top).lower()}</FoldersOnTop></Properties>
    </{owner}></MetaDataObject>""", encoding="utf-8")
    description = {
        "version": 1, "title": "List", "size": [180, 130], "module": "module.bsl",
        "mainAttribute": "Rows",
        "attributes": [{"name": "Rows", "type": {"kind": "reference", "name": f"{family}.Sample"}}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [10, 10, 150, 100]},
        ]}],
    }
    if order != "absent":
        description["initialListOrder"] = order
    if before_open:
        description["events"] = {"onBeforeOpen": "Original"}
    source = tmp_path / "form.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "Процедура Original(Отказ, СтандартнаяОбработка)\nКонецПроцедуры\n" if before_open else "",
        encoding="utf-8",
    )
    return source


def _module(artifact):
    return (artifact.parent / "repeat/Form/MainForm/Form.obj.bsl").read_text(encoding="utf-8-sig")


@pytest.mark.parametrize("family", list(_KINDS))
def test_native_default_list_order_and_original_before_open(tmp_path, family):
    source = _source(tmp_path, family)
    module = _module(generate(source, tmp_path / "out", tmp_path))
    field = _KINDS[family][2]
    if field is None:
        assert "Порядок.Установить" not in module
        return
    assert f'Rows.Порядок.Установить("{field}")' in module
    assert "Если Rows.Порядок.Количество() = 0 Тогда" in module
    assert module.index("Original(Отказ, СтандартнаяОбработка);") < module.index("Rows.Порядок.Установить")


def test_explicit_order_overrides_inference_and_null_disables_it(tmp_path):
    source = _source(tmp_path, "CatalogList", order={"field": "Код", "direction": "descending"})
    module = _module(generate(source, tmp_path / "explicit", tmp_path))
    assert 'Rows.Порядок.Установить("Код Убыв")' in module
    assert 'Rows.Порядок.Установить("Наименование")' not in module
    source = _source(tmp_path, "CatalogList", order=None)
    module = _module(generate(source, tmp_path / "disabled", tmp_path))
    assert "Порядок.Установить" not in module


@pytest.mark.parametrize("metadata_flags", [
    {"hierarchical": False},
    {"folders_on_top": False},
    {"presentation": "AsCode"},
])
def test_chart_list_order_requires_verified_metadata(tmp_path, metadata_flags):
    source = _source(tmp_path, "ChartOfCharacteristicTypesList", **metadata_flags)
    module = _module(generate(source, tmp_path / "out", tmp_path))
    assert "Порядок.Установить" not in module


def test_chart_list_explicit_order_is_preserved(tmp_path):
    source = _source(tmp_path, "ChartOfCharacteristicTypesList",
                     order={"field": "Код", "direction": "descending"})
    module = _module(generate(source, tmp_path / "out", tmp_path))
    assert 'Rows.Порядок.Установить("Код Убыв")' in module
    assert 'Rows.Порядок.Установить("ЭтоГруппа, Наименование")' not in module


@pytest.mark.parametrize("order", [
    {"field": 'Code"); Выполнить("x'},
    {"field": "Код", "direction": "sideways"},
    {"field": "Код", "extra": True},
])
def test_bad_initial_order_is_rejected_before_build(tmp_path, order):
    source = _source(tmp_path, "CatalogList", order=order)
    with pytest.raises(ValueError, match="initialListOrder"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
