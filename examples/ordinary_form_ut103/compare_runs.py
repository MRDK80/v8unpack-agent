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
    event_owners = _rows(root, generated_party, "EVENT OWNER ")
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
    if event_owners:
        native_owner = _row(root, "counterparty-native.log", "EVENT OWNER ")
        names = ("Надежность", "СтадияВзаимоотношений", "ABCКлассПокупателя", "ИсточникИнформации")
        native_labels = [_row(root, "counterparty-native.log", f"LABEL {name}|")[0] for name in names]
        party_title = "Головной контрагент, владелец события и показатели карточки"
        party_matches = bool(party_labels) and all(row == native_labels for row in party_labels)
        party_matches = party_matches and event_owners == [native_owner, native_owner]
        contact_title = "Отказ от создания контакта сохраняет пустую типизированную ссылку"
        expected_contact = ["Reference", *native_text[1:]]
    else:
        party_title = "Контрагент: головной контрагент и надпись надёжности"
        party_matches = (
            bool(party_labels) and all(row[0] == party_reliability[0] for row in party_labels)
            and party_reliability == ["Высокая", "String"]
        )
        contact_title = "Контактное лицо: ожидаемое различие для свободного текста"
        expected_contact = ["String", "Demo"]

    terms_written = _rows(root, generated_receipt, "SAVED TERMS ")
    units_written = _rows(root, generated_receipt, "SAVED UNIT ")
    receipt_extra_matches = True
    if terms_written or units_written:
        receipt_extra_matches = (
            bool(terms_written) and terms_written == _rows(root, generated_receipt, "NATIVE TERMS ")
            == _rows(root, "receipt-native-written.log", "TERMS ") == _rows(root, "receipt-native-reopen.log", "TERMS ")
            and bool(units_written) and units_written == _rows(root, generated_receipt, "NATIVE UNIT ")
            == _rows(root, "receipt-native-written.log", "UNIT ") == _rows(root, "receipt-native-reopen.log", "UNIT ")
        )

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
            party_title,
            _rows(root, generated_party, "HEAD ") == [native_party, native_party] and party_matches,
        ),
        (
            "Контактное лицо: одинаковые имя и UUID при выборе ссылки",
            generated_contact[-1] == ["Reference", *native_reference[1:]]
            and native_reference[1] == "UT591 Contact",
        ),
        (
            contact_title,
            generated_contact[0] == expected_contact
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
            and receipt_extra_matches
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
