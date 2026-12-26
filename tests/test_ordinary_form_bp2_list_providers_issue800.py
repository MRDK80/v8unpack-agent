"""BP 2.0 ordinary tables retain their named list providers and binding."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize(("owner", "family", "provider_id", "provider_data"), [
    ("ChartOfAccounts", "ChartOfAccountsList", "29740085-e60d-473b-9547-7cce00f1a9be",
     ["2", "0", "1", "0", "1", "1", "0", ["0"], ["3", "1"]]),
    ("ChartOfCalculationTypes", "ChartOfCalculationTypesList", "c6f12194-16b7-44bd-b89f-b20cbf809622",
     ["2", "1", "0", ["0"], ["1", "0"], ["3", "1"]]),
    ("AccountingRegister", "AccountingRegisterList", "3d98de7a-e9b4-4676-b7b0-78bf54cea449",
     ["1", ["1", "0"], ["3", "1", ["0", "1"]]]),
    ("Enum", "EnumList", "700565fa-6005-499e-864c-7fd1cbfb38db",
     ["4", ["1", "0"], "0", ["0", "0"], ["0", "1"]]),
])
def test_bp2_named_list_provider_roundtrips(tmp_path, owner, family, provider_id, provider_data):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    type_id = "00000000-0000-4000-8000-000000000800"
    (metadata / "Demo.xml").write_text(
        f'<MetaDataObject><{owner}><Properties><Name>Demo</Name></Properties>'
        f'<InternalInfo><GeneratedType name="{family}.Demo"><TypeId>{type_id}</TypeId>'
        f'</GeneratedType></InternalInfo></{owner}></MetaDataObject>', encoding="utf-8",
    )
    spec = {
        "version": 1, "title": "BP list", "size": [180, 90], "module": "form.bsl",
        "attributes": [{"name": "Items", "type": {"kind": "reference", "name": f"{family}.Demo"}}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Items", "rect": [2, 2, 175, 85]},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// BP list\n", encoding="utf-8")
    artifact = generate(source, tmp_path / "out", metadata)
    for stage in ("source", "repeat"):
        form = artifact.parent / stage / "Form" / "MainForm"
        result = json.loads((form / "Form.elem.json").read_bytes())
        table = result["data"]["Main/List"]
        attribute, = (prop for prop in result["props"] if prop["name"] == "Items")
        assert table["prop"] == "Items"
        assert table["raw"][2][1] == attribute["raw"][-1] == ['"Pattern"', ['"#"', type_id]]
        assert table["raw"][2][3] == [provider_id, provider_data]
        layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
        assert layout[2][3] == ["1", [table["id"], ["1", [attribute["id"]]]]]


def test_chart_of_accounts_parent_change_handler_uses_provider_event_slot(tmp_path):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><ChartOfAccounts><Properties><Name>Demo</Name></Properties>'
        '<InternalInfo><GeneratedType name="ChartOfAccountsList.Demo">'
        '<TypeId>00000000-0000-4000-8000-000000000801</TypeId>'
        '</GeneratedType></InternalInfo></ChartOfAccounts></MetaDataObject>', encoding="utf-8",
    )
    spec = {
        "version": 1, "title": "Accounts", "size": [180, 90], "module": "form.bsl",
        "attributes": [{"name": "Accounts", "type": {
            "kind": "reference", "name": "ChartOfAccountsList.Demo",
        }}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Accounts", "rect": [2, 2, 175, 85],
             "events": {"onBeforeChangeParent": "BeforeChangeParent"}},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "form.bsl").write_text(
        "Процедура BeforeChangeParent()\nКонецПроцедуры\n", encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out", metadata)
    for stage in ("source", "repeat"):
        result = json.loads((artifact.parent / stage / "Form/MainForm/Form.elem.json").read_text())
        provider_events = result["data"]["Main/List"]["raw"][2][3][1][7]
        assert provider_events[0] == "1"
        assert provider_events[1][0] == "10000"
        assert '"BeforeChangeParent"' in str(provider_events)


def test_accounting_register_columns_preserve_debit_and_credit_members(tmp_path):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    member_id = "00000000-0000-4000-8000-000000000802"
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><AccountingRegister><Properties><Name>Demo</Name>'
        '<Correspondence>true</Correspondence><ChartOfAccounts>ChartOfAccounts.Chart</ChartOfAccounts>'
        '</Properties><InternalInfo>'
        '<GeneratedType name="AccountingRegisterList.Demo">'
        '<TypeId>00000000-0000-4000-8000-000000000800</TypeId></GeneratedType>'
        '</InternalInfo><ChildObjects>'
        f'<Resource uuid="{member_id}"><Properties><Name>Quantity</Name>'
        '<Balance>false</Balance></Properties></Resource>'
        '</ChildObjects></AccountingRegister></MetaDataObject>', encoding="utf-8",
    )
    (metadata / "Chart.xml").write_text(
        '<MetaDataObject><ChartOfAccounts><Properties><Name>Chart</Name>'
        '<ExtDimensionTypes>ChartOfCharacteristicTypes.Analytics</ExtDimensionTypes>'
        '<MaxExtDimensionCount>2</MaxExtDimensionCount></Properties>'
        '</ChartOfAccounts></MetaDataObject>', encoding="utf-8",
    )
    columns = [
        {"name": side, "title": side, "width": 10, "data": {"member": "Quantity", "side": side}}
        for side in ("debit", "credit")
    ]
    columns.append({"name": "analytics", "title": "", "width": 10,
                    "data": {"subconto": 2, "side": "credit"}})
    spec = {
        "version": 1, "title": "BP register", "size": [180, 90], "module": "form.bsl",
        "attributes": [{"name": "Items", "type": {"kind": "reference", "name": "AccountingRegisterList.Demo"}}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Items", "rect": [2, 2, 175, 85],
             "staticColumns": columns},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("", encoding="utf-8")
    artifact = generate(source, tmp_path / "out", metadata)
    repeat = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    records = repeat["data"]["Main/List"]["raw"][2][2][1][23]
    assert [record[1][1][2] for record in records[1:]] == [
        ["2", member_id], ["3", member_id], ["1", "f77758c9-9fcd-490f-9bbd-1e446541f536"],
    ]

    columns[2]["data"]["subconto"] = 3
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="the chart does not declare this position"):
        generate(source, tmp_path / "rejected-subconto", metadata)
    columns[2]["data"]["subconto"] = 2

    columns[0]["data"]["member"] = "Missing"
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown or ambiguous metadata member"):
        generate(source, tmp_path / "rejected", metadata)
