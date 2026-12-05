"""Compare observations from the isolated UT 10.3 reference run and generated EPFs."""

import argparse
from pathlib import Path


def _rows(root: Path, path: str, prefix: str) -> list[list[str]]:
    return [
        line.removeprefix(prefix).split("|")
        for line in (root / path).read_text(encoding="utf-8-sig").splitlines()
        if line.startswith(prefix)
    ]


def _row(root: Path, path: str, prefix: str) -> list[str]:
    rows = _rows(root, path, prefix)
    if len(rows) != 1:
        raise ValueError(f"{path}: expected one {prefix.strip()} row, found {len(rows)}")
    return rows[0]


def compare(root: Path) -> list[tuple[str, bool]]:
    native_switch = _row(root, "contract-native-switch.log", "PRICE ")[:3]
    generated_switch = _row(root, "contract-epf-switch.log", "CHANGE KIND ")
    native_price = _row(root, "contract-native-reopen.log", "SAVED PRICE ")[:3]
    contract_buyer = _row(root, "contract-epf-save.log", "LOADED ")
    contract_saved = _row(root, "contract-epf-save.log", "SAVED ")
    contract_saved_native = _row(root, "contract-epf-save.log", "NATIVE ")
    generated_price = _row(root, "contract-epf-save.log", "SUMMARY KIND ")
    contract_open = _row(root, "contract-epf-record.log", "LOADED ")
    contract_cancel = _row(root, "contract-epf-record.log", "AFTER CANCEL ")
    contract_reopen = _row(root, "contract-epf-record.log", "NATIVE ")
    generated_party = "counterparty-epf.log"
    native_party = _row(root, "counterparty-native.log", "HEAD ")
    party_labels = _rows(root, generated_party, "LABELS ")
    party_reliability = _row(root, "counterparty-native.log", "LABEL Надежность|")
    generated_contact = _rows(root, generated_party, "CONTACT ")
    native_text = _row(root, "contact-native-text.log", "CONTACT ")
    native_reference = _row(root, "contact-native-reference.log", "CONTACT ")
    generated_receipt = "receipt-epf-record.log"
    native_written = _row(root, "receipt-native-written.log", "DOC ")
    native_reopen = _row(root, "receipt-native-reopen.log", "DOC ")
    generated_written = _row(root, generated_receipt, "SAVED RECEIPT ")
    generated_reopen = _row(root, generated_receipt, "NATIVE RECEIPT ")
    generated_lines = _rows(root, "receipt-epf-edits.log", "LINE ")
    native_lines = [
        _row(root, "receipt-native-two.log", "ITEM "),
        _row(root, "receipt-native-three.log", "ITEM "),
    ]
    return [
        (
            "Договор: при смене вида сразу пустая ссылка поставщика",
            generated_switch == ["СПоставщиком", f"PRICE {native_switch[0]}", *native_switch[1:]]
            and native_switch[1:] == ["", "00000000-0000-0000-0000-000000000000"],
        ),
        (
            "Договор: тип и UUID цены после записи, отмена сохраняет тот же договор",
            contract_open == contract_cancel == contract_reopen == contract_saved_native == contract_saved
            and contract_buyer[:5] == contract_saved[:5]
            and contract_buyer[5:8] == ["СПокупателем", "Справочник.ТипыЦенНоменклатуры", "UT591 Price"]
            and contract_saved[-4:] == [
                "СПоставщиком", generated_price[1].removeprefix("PRICE "), *generated_price[2:]
            ]
            and contract_saved[-4:] == ["СПоставщиком", *native_price]
            and native_price[1] == "UT591 Price2",
        ),
        (
            "Контрагент: головной контрагент и надпись надёжности",
            _rows(root, generated_party, "HEAD ") == [native_party, native_party]
            and bool(party_labels)
            and all(row[0] == party_reliability[0] for row in party_labels)
            and party_reliability == ["Высокая", "String"],
        ),
        (
            "Контактное лицо: одинаковые имя и UUID при выборе ссылки",
            generated_contact[-1] == ["Reference", *native_reference[1:]]
            and native_reference[1] == "UT591 Contact",
        ),
        (
            "Контактное лицо: ожидаемое различие для свободного текста",
            generated_contact[0] == ["String", "Demo"]
            and native_text[1:] == ["", "00000000-0000-0000-0000-000000000000"],
        ),
        (
            "Поступление: та же номенклатура, пересчёт 200 → 300",
            native_lines == generated_lines
            and [line[-3:] for line in generated_lines] == [["2", "100", "200"], ["3", "100", "300"]],
        ),
        (
            "Поступление: сохранены шапка, строка и сумма, документ не проведён",
            native_written == native_reopen
            and generated_written == generated_reopen
            and native_reopen[1:] == generated_reopen[1:]
            and native_reopen[1:4] == ["1", "300", "No"]
            and _row(root, "receipt-native-reopen.log", "ITEM ")
            == _row(root, generated_receipt, "NATIVE ITEM ")
            == native_lines[-1],
        ),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, help="directory with the observation logs listed in the README")
    args = parser.parse_args()
    try:
        results = compare(args.logs)
    except (OSError, ValueError, IndexError) as error:
        parser.exit(2, f"{error}\n")
    for title, matched in results:
        print(f"{'OK' if matched else 'FAIL'} {title}")
    if not all(matched for _, matched in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
