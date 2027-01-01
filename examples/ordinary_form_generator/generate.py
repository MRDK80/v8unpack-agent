"""Build and re-extract a synthetic ordinary form from its JSON description."""

import json
import re
from argparse import ArgumentParser
from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from v8unpack.MetaDataObject.Form.FormElements27.FormElements27 import (  # type: ignore[import-untyped]
    FormElements27,
)
from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from examples.ordinary_form_hello.contract_containers import (
    STANDARD_ACTION_ID,
    command_bar_record,
    localized,
    position,
)
from examples.ordinary_form_hello.contract_field import (
    LABEL_ID,
    field_record,
    label_record,
)
from examples.ordinary_form_hello.create_from_scratch import (
    quoted,
    wire,
    write,
    write_source,
)
from v8unpack_agent.bsl_facts import module_initialization_offset

from .availability import set_enabled
from .bindings import Binding
from .business_process_context import with_business_process_context
from .characteristic_plan_context import with_characteristic_plan_context
from .description import (
    Control,
    Description,
    Page,
    PreservedPanelSource,
    load_description,
    walk_controls,
)
from .events import set_events, set_form_events
from .explicit_menu import (
    FORM_CLOSE_NUMBER,
    has_zero_trailer,
    static_control_target_kinds,
)
from .generated_types import MetadataExport
from .layout_records import (
    attach_edges,
    check_box_record,
    group_record,
    select_field_record,
    table_record,
)
from .list_order import with_list_order
from .main_object_context import factory_object_module, with_main_object_context
from .owner_filters import module_with_owner_filters
from .page_keys import control_key, page_key, recover_element_keys
from .report_builder import AVAILABLE_FIELDS_SETTINGS
from .static_table_columns import set_static_columns
from .table_columns import module_with_tables
from .table_providers import (
    column_provider,
    extend_catalog_list_provider,
    set_catalog_hierarchical_view,
    set_catalog_tree,
    set_chart_list_with_tree,
    set_chart_standalone_list,
    set_chart_tree,
    set_dialog_edit_command,
    set_list_edit_mode,
    set_reorder_rows,
    set_value_list_editor_type,
    table_provider_family,
)
from .type_patterns import MetadataRoot, wire_pattern
from .view_mode import set_read_only
from .widgets import WIDGETS, widget_record

# The root panel keeps the initial control ID before the fixed nine-item tail.
_INITIAL_FOCUS_SLOT = -10


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _caption_record(title: str | dict[str, str]) -> list:
    return localized(title) if title else [1, 0]


def _populate(form: dict, elements: dict, description: Description) -> list:
    layout = form["form"][0][0]
    if description.allow_docking:
        layout[6] = 2
    if description.events:
        set_form_events(layout, description.events)
    root_panel = layout[1][2]
    width, height = description.width, description.height
    layout[1][1][0] = _caption_record(description.title)
    layout[1][3:5] = [width, height]
    layout[1][11:13] = [width, height]
    layout[9] = description.window_location  # WindowLocationVariant.
    layout[10] = int(not description.resizable)  # WindowSizeChange: 0 = Change, 1 = DontChange.

    page_record = elements["data"]["MainPage"]
    button_style = elements["data"]["MainPage/HelloButton"]["raw"][2][1][0]
    data: dict = {}
    service = elements["props"][0]
    service["name"] = description.service_attribute
    service["raw"][-2] = quoted(description.service_attribute)
    attributes = {name: str(index) for index, name in enumerate(description.attributes, start=2)}
    for name, prop_id in attributes.items():
        pattern = wire_pattern(description.attributes[name])
        elements["props"].append(
            {"name": name, "id": prop_id, "raw": [[prop_id], 0, 0, 1, quoted(name), pattern]}
        )

    controls = list(walk_controls(control for page in description.pages for control in page.controls))
    identifiers = description.native_control_ids.copy()
    native_order = {element_id: index for index, element_id in enumerate(identifiers.values())}
    reserved = set(identifiers.values())
    for control in controls:
        if control.explicit_menu is not None:
            reserved.update(control.explicit_menu.form_target_numbers)
            if control.explicit_menu.has_form_close:
                reserved.add(FORM_CLOSE_NUMBER)
    for control in controls:
        source = control.action_source
        if isinstance(source, PreservedPanelSource) and source.missing_id is not None:
            missing_id = str(source.missing_id)
            if missing_id in native_order:
                raise ValueError(f"{control.identifier}.actionSource: missing source ID {missing_id} is assigned")
            reserved.add(missing_id)
    ids = (str(index) for index in range(2, 2 + len(controls) + len(reserved)) if str(index) not in reserved)
    for control in controls:
        key = control.identifier.casefold()
        if key not in identifiers:
            identifiers[key] = next(ids)
    control_kinds = {identifiers[control.identifier.casefold()]: control.kind for control in controls}
    bindings: list[tuple[str, Binding]] = []
    tables: dict[str, str] = {}

    def make_control(control: Control, element_id: str, placement: list, page: str,
                     page_path: str, key: str, records: dict) -> dict:
        node: dict = {"name": control.name, "page": page}
        entry: dict = {"id": element_id, "ver": 27, "page": page_path}

        if control.binding is not None:
            binding = control.binding
            if binding.root is not None:
                entry["prop"] = binding.root
            bindings.append((element_id, binding))
        if control.kind in WIDGETS:
            node["type"] = control.kind[0].upper() + control.kind[1:]
            raw = widget_record(control, element_id, placement, _caption_record(control.title))
            if control.document is not None:
                raw[2][11] = control.document
            if control.sheet_controls:
                children = []
                for item in control.sheet_controls:
                    child = item.control
                    child_records: dict = {}
                    child_id = identifiers[child.identifier.casefold()]
                    child_node = make_control(child, child_id, item.placement(), "", "", child.name, child_records)
                    child_data = child_records[child.name]
                    if child.kind == "panel":
                        # Saby stores TableField children inline, even when the child is a panel.
                        # Use its panel encoder to pack the child's own pages and ordinary controls.
                        form_context = SimpleNamespace(props=elements["props"], elements_data=child_records,
                                                       options={"auto_include": False})
                        encoder = FormElements27(form_context)
                        encoder.create_prop_index_by_name()
                        encoder.Panel.encode(encoder, "", child_node, child_data)
                    children.append(child_data["raw"])
                raw[-1] = [len(children), *children]
        elif control.kind == "selectField":
            node["type"] = "SelectField"
            raw = select_field_record(button_style, placement, control.name, element_id,
                                      control.choices, open_button=control.open_button)
        elif control.kind == "table":
            node["type"] = "Table"
            tables[control.identifier.casefold()] = element_id
            domain = control.table_provider_domain
            assert domain is not None
            raw = table_record(
                placement, control.name, element_id, domain, control.events,
                change_row_composition=control.change_row_composition is not False,
                pattern_domain=control.table_pattern_domain,
                value_table_provider_flag=control.value_table_provider_flag,
                composer_provider_flag=control.composer_provider_flag,
                standalone=control.binding is None,
                initial_list_display=control.initial_list_display,
                show_header=control.show_header,
                report_filter=(control.binding is not None and control.binding.report_filter
                               and domain == control.binding.domain),
            )
            if control.catalog_list_provider_format == 12:
                extend_catalog_list_provider(raw)
            if control.editor_type is not None:
                set_value_list_editor_type(raw, control.editor_type)
            if control.hierarchical_view is not None:
                set_catalog_hierarchical_view(raw, control.hierarchical_view)
            if control.reorder_rows is not None:
                set_reorder_rows(raw, control.reorder_rows)
            if control.available_fields is not None:
                raw[2][3][1] = list(AVAILABLE_FIELDS_SETTINGS[control.available_fields])
            family = table_provider_family(domain)
            if control.edit_mode is not None:
                set_list_edit_mode(raw, family, control.edit_mode)
            if control.dialog_edit_command is not None:
                set_dialog_edit_command(raw, family, control.dialog_edit_command)
            if control.chart_list_provider == "standalone":
                set_chart_standalone_list(raw)
            if control.tree_links:
                if family == "ChartOfCharacteristicTypesList":
                    link = control.tree_links[0]
                    assert link.control is not None and link.selector is not None
                    set_chart_list_with_tree(raw, int(identifiers[link.control.casefold()]), link.selector)
                else:
                    links = [link.wire(identifiers) for link in control.tree_links]
                    raw[2][3][1][9] = [1, len(links), *links]
            if control.catalog_tree is not None:
                if family == "ChartOfCharacteristicTypesList":
                    set_chart_tree(raw)
                else:
                    set_catalog_tree(raw, control.catalog_tree)
            if control.initial_tree_root_expanded is not None:
                raw[2][2][1][21] = int(control.initial_tree_root_expanded)
            if control.static_columns is not None:
                set_static_columns(raw, control.static_columns, column_provider(domain), button_style,
                                   initial_column=control.initial_column)
        elif control.binding is not None:
            binding = control.binding
            if control.kind == "label":
                node["type"] = "Label"
                raw = label_record(
                    button_style, placement, control.name, element_id, _caption_record(control.title),
                    image=control.picture, picture_position=control.picture_position,
                )
            elif control.kind == "checkBox":
                node["type"] = "CheckBox"
                raw = check_box_record(
                    button_style, placement, control.name, element_id, control.title
                )
            else:
                node["type"] = "Field"
                domain = control.editor_type
                if domain is None:
                    domain = binding.domain
                assert domain is not None
                raw = field_record(
                    button_style, placement, control.name, element_id, wire_pattern(domain),
                    open_button=control.open_button, choice_button=control.choice_button,
                    clear_button=control.clear_button,
                    choice_from_list=control.choice_from_list, mask=control.mask, multiline=control.multiline,
                )
        elif control.kind == "field":
            node["type"] = "Field"
            raw = field_record(
                button_style, placement, control.name, element_id, wire_pattern(control.editor_type or ()),
                open_button=control.open_button, choice_button=control.choice_button,
                clear_button=control.clear_button,
                choice_from_list=control.choice_from_list, mask=control.mask, multiline=control.multiline,
            )
        elif control.kind == "checkBox":
            node["type"] = "CheckBox"
            raw = check_box_record(button_style, placement, control.name, element_id, control.title)
        elif control.kind == "group":
            node["type"] = "Group"
            raw = group_record(
                button_style, placement, control.name, element_id, control.title
            )
        elif control.kind == "label":
            node["type"] = "Label"
            raw = label_record(
                button_style, placement, control.name, element_id, _caption_record(control.title),
                image=control.picture, picture_position=control.picture_position,
            )
        elif control.kind == "commandPanel":
            node["type"] = "CommandPanel"
            source = control.action_source
            if isinstance(source, str):
                source = int(identifiers[source.casefold()])
            elif isinstance(source, PreservedPanelSource):
                source = int(element_id) if source.missing_id is None else source.missing_id
            raw = command_bar_record(
                root_panel[1][1][0], placement, control.name, element_id, control.commands,
                auto_fill=control.auto_fill, leading_commands=control.leading_commands,
                action_source=source, button_alignment=control.button_alignment,
                button_frame_flags=control.button_frame_flags, secondary=control.secondary,
            )
            menu = control.explicit_menu
            if menu is not None:
                section = deepcopy(menu.section)
                raw[2][1][7] = section
                raw[2][1][8:10] = list(menu.root_key)
                if menu.auto_mode is not None:
                    raw[2][1][10:12] = list(menu.auto_mode)
                else:
                    if menu.static_mode is not None:
                        raw[2][1][10:12] = list(menu.static_mode)
                    for action in section[5:5 + int(section[4])]:
                        if (action[3].casefold() != "fbe38877-b914-4fd5-8540-07dde06ba2e1"
                                or action[1].casefold() in menu.form_target_actions):
                            continue
                        payload = action[4]
                        allowed_kinds = static_control_target_kinds(payload, zero_trailer=has_zero_trailer(action))
                        if allowed_kinds and control_kinds.get(payload[1]) not in allowed_kinds:
                            raise ValueError(f"{control.name}.explicitMenu: invalid standard-action target {payload[1]}")
                if menu.target_links:
                    by_uuid = {action[1].casefold(): action for action in section[5:5 + int(section[4])]}
                    for action_uuid, target_name in menu.target_links:
                        by_uuid[action_uuid][4][1] = identifiers[target_name.casefold()]
        else:
            node["type"] = "Panel"
            panel = deepcopy(root_panel[1])
            raw = [
                root_panel[0],
                element_id,
                panel,
                placement,
                [14, quoted(control.name), 4294967295, 0, 0, 0],
                ["Дочерние элементы отдельно"],
            ]
            if control.page_size is not None:
                panel_width, panel_height = control.page_size
            else:
                assert control.rect is not None
                left, top, right, bottom = control.rect
                panel_width, panel_height = right - left, bottom - top
            node["child"] = make_pages(
                f"{key}/", control.pages, panel_width, panel_height, panel[1], raw[-1], records,
                tab_display=control.tab_display, auto_tab_order=control.auto_tab_order,
            )
            if control.picture is not None or control.background_picture_size_mode is not None:
                # The background record precedes the pages by three slots, after the variable anchor lists.
                style = panel[1]
                background = style[FormElements27.Panel.pages_offset(style) - 3]
                if control.background_picture_size_mode is not None:
                    background[1] = control.background_picture_size_mode
                if control.picture is not None:
                    background[2] = control.picture
            if control.background_color is not None:
                panel[1][0][2] = control.background_color
        if control.kind == "label":
            raw[2][1][5] = int(bool(control.events) if control.hyperlink is None else control.hyperlink)
            if control.tooltip is not None:
                raw[2][1][0][12] = _caption_record(control.tooltip)
        if control.events and control.kind != "table":
            set_events(raw, control.kind, control.events)
        if control.standard_action is not None:
            raw[2][2] = [1, [0, STANDARD_ACTION_ID, control.standard_action]]
        if control.read_only is not None:
            set_read_only(raw, control.kind, control.read_only)
        if control.enabled is not None:
            set_enabled(raw, control.kind, control.enabled)
        if control.font is not None:
            appearance = raw[2][2][0][0] if control.kind == "field" else raw[2][1][0]
            appearance[4] = control.font.wire()
        entry["raw"] = raw
        records[key] = entry
        return node

    def make_pages(
        parent: str,
        pages: tuple[Page, ...],
        panel_width: int,
        panel_height: int,
        panel_style: list,
        child_record: list,
        records: dict,
        *, tab_display: int | None, auto_tab_order: bool | None,
    ) -> list[dict]:
        records[parent + "-pages-"] = [page_key(page.name, i) for i, page in enumerate(pages)]
        nodes: list[tuple[str, dict]] = []
        children: list[tuple[Control, str, list]] = []
        for index, page in enumerate(pages):
            key_name = page_key(page.name, index)
            path = parent + key_name
            record = deepcopy(page_record)
            record["raw"][1] = _caption_record(page.title)
            record["raw"][4] = int(page.visible)
            record["raw"][5] = int(page.enabled)
            record["raw"][6] = quoted(page.name)
            record["info"] = [
                [2, 0, 1, 1, 1, 0, 0, 0, 0],
                [2, 0, 0, 1, 2, 0, 0, 0, 0],
                [2, panel_width, 1, 1, 3, 0, 0, 0, 0],
                [2, panel_height, 0, 1, 4, 0, 0, 0, 0],
            ]
            records[path] = record
            names = Counter(control.name.casefold() for control in page.controls)
            for control in page.controls:
                element_id = identifiers[control.identifier.casefold()]
                storage_name = control_key(control.name, element_id, repeated=names[control.name.casefold()] > 1)
                key = f"{path}/{storage_name}"
                assert control.rect is not None
                placement = position(*control.rect)
                placement[5] = int(control.visible)
                placement[-5] = index
                if control.tab_order is not None:
                    # Use the fixed tail of v8 placement, after the variable-length anchors.
                    placement[-3] = control.tab_order
                children.append((control, element_id, placement))
                node = make_control(control, element_id, placement, key_name, path, key, records)
                node["name"] = storage_name
                nodes.append((element_id, node))
        if len(pages) > 1:
            panel_style[9] = 1
            panel_style[8][1] = 0
            panel_style[17:17] = [4294967295] * (len(pages) - 1)
        if tab_display is not None:
            panel_style[9] = tab_display
        if not nodes:
            child_record[:] = [0]
        attach_edges(panel_style, children)
        if auto_tab_order is not None:
            pages_offset = FormElements27.Panel.pages_offset(panel_style)
            panel_style[pages_offset + 2] = int(auto_tab_order)
        if native_order:
            nodes.sort(key=lambda item: native_order.get(item[0], len(native_order)))
        return [node for _, node in nodes]

    elements["tree"] = make_pages(
        "", description.pages, width, height, root_panel[1][1], root_panel[2], data,
        tab_display=description.tab_display, auto_tab_order=description.auto_tab_order,
    )
    if description.initial_focus is not None:
        root_panel[1][1][_INITIAL_FOCUS_SLOT] = identifiers[description.initial_focus.casefold()]
    elements["data"] = data
    if description.main_attribute is None:
        layout[2][0] = [-1]
    elif description.main_attribute in attributes:
        layout[2][0] = [attributes[description.main_attribute]]
    layout[2][1] = len(elements["props"]) + 1
    layout[2][3] = [len(bindings), *([ident, binding.wire(attributes, tables)] for ident, binding in bindings)]
    # The EPF loader resolves each segment against its parent TypeId using
    # copyinfo. Keeping only the expression leaves the control unbound in 1C.
    mappings = dict.fromkeys(
        (segment, uid) for _, binding in bindings
        for segment, parent_ids in zip(binding.segments, binding.parents) for uid in parent_ids
    )
    return [[list(segment), uid, list(segment)] for segment, uid in mappings]


def _module_with_choice_modes(description: Description, module: str) -> str:
    settings = []
    if description.choice_mode is not None:
        value = "Истина" if description.choice_mode else "Ложь"
        settings.append(f"РежимВыбора = {value};")
    for control in walk_controls(control for page in description.pages for control in page.controls):
        if control.choice_mode is not None:
            value = "Истина" if control.choice_mode else "Ложь"
            settings.append(f"ЭлементыФормы[{quoted(control.name)}].РежимВыбора = {value};")
    if not settings:
        return module
    return module.rstrip("\n") + "\n\n" + "\n".join(settings) + "\n"


def _module_with_auto_numbering(description: Description, module: str) -> str:
    if description.auto_numbering is None:
        return module
    mode = {"auto": "Авто", "disabled": "НеИспользовать"}[description.auto_numbering]
    return module.rstrip("\n") + f"\n\nЭтаФорма.Автонумерация = АвтонумерацияВФорме.{mode};\n"


def _element_wire_with_label_newlines(elements: dict) -> dict:
    """Compare equivalent CRLF and LF representations in label captions and tooltips."""
    normalized = wire(elements)

    def visit(raw) -> None:
        if not isinstance(raw, list) or not raw:
            return
        if raw[0] == LABEL_ID:
            for path in ((2, 1, 2), (2, 1, 0, 12)):
                translations = raw
                try:
                    for offset in path:
                        translations = translations[offset]
                except (TypeError, IndexError):
                    continue
                if isinstance(translations, list):
                    for entry in translations[2:]:
                        if isinstance(entry, list) and len(entry) == 2 and isinstance(entry[1], str):
                            entry[1] = entry[1].replace("\r\n", "\n")
        if isinstance(raw[-1], list):
            for child in raw[-1][1:]:
                visit(child)

    for element in normalized["data"].values():
        if isinstance(element, dict):
            visit(element.get("raw"))
    return normalized


def _module_with_primary_string_default(description: Description, module: str) -> str:
    name = description.main_attribute
    if name is None:
        return module
    domain = description.attributes.get(name, ())
    if len(domain) != 1 or domain[0].kind != "string":
        return module

    # GetForm passes the processing as the main value, converting it to
    # the declared string. Replace it before application initialization.
    attribute = name
    processing_name = f"Строка({description.service_attribute})"
    qualifiers = domain[0].qualifiers
    if qualifiers and qualifiers[0]:
        length, mode = qualifiers
        processing_name = f"Лев({processing_name}, {length})"
        if mode == 0:
            attribute = f"СокрП({attribute})"
    reset = f'Если {attribute} = {processing_name} Тогда\n    {name} = "";\nКонецЕсли;\n'
    offset = module_initialization_offset(module)
    if offset is None:
        # Keep a conditional or unsupported module with its own references
        # intact when we cannot place the reset before its initialization.
        if re.search(rf"\b{re.escape(name)}\b", module, re.IGNORECASE):
            return module
        offset = len(module)
    return module[:offset].rstrip("\n") + "\n\n" + reset + module[offset:]


def generate(
    source: Path, output: Path, metadata_root: MetadataRoot = None, *, native_controls: Mapping[int, str] | None = None,
) -> Path:
    """Generate an EPF and verify the ordinary form after re-extraction."""
    export = MetadataExport(metadata_root) if isinstance(metadata_root, Path) else metadata_root
    description = load_description(source, export, native_controls=native_controls)
    module = module_with_tables(description)
    module = _module_with_primary_string_default(description, module)
    module = _module_with_choice_modes(description, module)
    module = _module_with_auto_numbering(description, module)
    description, module = with_business_process_context(description, module)
    module = module_with_owner_filters(description, module)
    description, module = with_main_object_context(description, module)
    description, module, object_module = with_characteristic_plan_context(description, module)
    description, module = with_list_order(description, module, export)
    root = write_source(output, form_name=description.form_name)
    if object_module is None:
        object_module = factory_object_module(description)
    if object_module is not None:
        (root / "ExternalDataProcessor.obj.bsl").write_text(object_module, encoding="utf-8")
        processor = _read(root / "ExternalDataProcessor.json")
        processor["code_info_obj"] = "file"
        processor["code_encoding_obj"] = "utf-8"
        write(root / "ExternalDataProcessor.json", processor)
    form_path = Path("Form") / description.form_name
    folder = root / form_path
    form = _read(folder / "Form.json")
    elements = _read(folder / "Form.elem.json")
    mappings = _populate(form, elements, description)
    write(folder / "Form.json", form)
    write(folder / "Form.elem.json", elements)
    (folder / "Form.obj.bsl").write_text(module, encoding="utf-8")

    header_path = root / "ExternalDataProcessor.json"
    header = _read(header_path)
    if mappings:
        properties = header["copyinfo"][0][3]
        properties.extend(mappings)
        properties[0] = len(properties) - 1
        write(header_path, header)

    artifact = output / "form.epf"
    repeat = output / "repeat"
    options = {"auto_include": False}
    build(str(root), str(artifact), processes=1, options=options)
    recovered = repeat / form_path
    if any("@" in key for key in elements["data"]):
        with TemporaryDirectory() as work:
            extract(str(artifact), str(repeat), processes=1, options=options, temp_dir=work)
            form_id = _read(recovered / "Form.id.json")["uuid"]
            raw_folder = Path(work) / "decode_stage_1" / "0" / f"{form_id}.0"
            actual = _read(recovered / "Form.elem.json")
            recover_element_keys(raw_folder, actual)
            write(recovered / "Form.elem.json", actual)
    else:
        extract(str(artifact), str(repeat), processes=1, options=options)
    recovered_processor = _read(repeat / "ExternalDataProcessor.json")
    if recovered_processor["header"] != wire(header["header"]):
        raise ValueError("Re-extracted processing metadata differs from the generated metadata")
    if recovered_processor["copyinfo"] != wire(header["copyinfo"]):
        raise ValueError("Re-extracted metadata property mappings differ from the generated form")
    recovered_form = _read(recovered / "Form.json")
    if recovered_form["name"] != description.form_name:
        raise ValueError("Re-extracted form name differs from the generated form")
    actual_elements = _element_wire_with_label_newlines(_read(recovered / "Form.elem.json"))
    if actual_elements != _element_wire_with_label_newlines(elements):
        raise ValueError("Re-extracted Form.elem.json differs from the generated form")
    if wire(recovered_form["form"]) != wire(form["form"]):
        raise ValueError("Re-extracted layout and bindings differ from the generated form")
    if _read(recovered / "Form.id.json") != _read(folder / "Form.id.json"):
        raise ValueError("Re-extracted form identity differs from the generated form")
    if (recovered / "Form.obj.bsl").read_text(encoding="utf-8-sig") != module:
        raise ValueError("Re-extracted BSL module differs from the input module")
    if object_module is not None and (
        (repeat / "ExternalDataProcessor.obj.bsl").read_text(encoding="utf-8-sig") != object_module
    ):
        raise ValueError("Re-extracted object module differs from the generated factory")
    return artifact


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("description", type=Path, help="input JSON description")
    parser.add_argument("output", type=Path, help="new output directory")
    parser.add_argument("--metadata-root", type=Path, help="local Designer XML export")
    args = parser.parse_args()
    try:
        artifact = generate(args.description, args.output, args.metadata_root)
    except (OSError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Verified EPF: {artifact}")
