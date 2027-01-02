"""Input schema for the synthetic ordinary-form generator."""

import json
import re
import warnings
from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from decimal import Decimal
from math import isfinite
from pathlib import Path
from uuid import UUID

from examples.ordinary_form_hello.contract_containers import (
    AUTO_ACTIONS_MENU_ID,
    AUTO_GOTO_MENU_ID,
    AUTO_GOTO_MENU_NAMESPACE,
    DEFAULT_MENU_NAMESPACE,
    ROOT_MENU_ID,
    Command,
)
from examples.ordinary_form_hello.create_from_scratch import DEFAULT_FORM_NAME

from .action_source_transfer import resolve_action_sources
from .availability import ENABLED_KINDS
from .bindings import Binding, BindingResolver, resolve_column_member
from .control_font import ControlFont
from .events import (
    EDITOR_SUPPORTED_EVENTS,
    FORM_EVENT_CODES,
    SUPPORTED_EVENTS,
    table_event_keys,
)
from .explicit_menu import ExplicitMenu, parse_explicit_menu
from .generated_types import MetadataExport
from .pictures import read_picture
from .platform_actions import standard_action
from .report_builder import (
    AVAILABLE_FIELDS_SETTINGS,
    AVAILABLE_FIELDS_UUID,
    REPORT_BUILDER_FILTER_UUID,
)
from .selection_choices import Choice, ChoiceList
from .settings_composer import SETTINGS_COMPOSER_FILTER_UUID
from .spreadsheet import read_document
from .static_table_columns import (
    COLUMN_EDITOR_ALIGNMENTS,
    COLUMN_POSITIONS,
    ColumnInputFormat,
    ScreenColumn,
)
from .table_providers import (
    DIALOG_EDIT_COMMAND_SLOTS,
    EDIT_MODE_SLOTS,
    EDIT_MODES,
    CatalogTreeLink,
    ColumnProvider,
    catalog_list,
    column_provider,
    supports_reorder_rows,
    table_provider,
    table_provider_family,
)
from .type_patterns import (
    SETTINGS_COMPOSER_STRUCTURE_UUID,
    Domain,
    MetadataRoot,
    ValueType,
    owner_domain,
    parse_domain,
)
from .view_mode import READ_ONLY_KINDS
from .widgets import (
    DATA_WIDGETS,
    IMAGE_SIZE_MODES,
    SEPARATOR_ORIENTATION,
    WIDGETS,
    option_value,
)

_HTML_FRAME_TYPES = {"none": 0, "single": 1, "topLine": 7}


@dataclass(frozen=True)
class Anchor:
    edge: str
    target_edge: str
    offset: int
    control: str | None
    slot: int


@dataclass(frozen=True)
class Column:
    name: str
    title: str
    type: Domain
    read_only: bool
    on_change: str


@dataclass(frozen=True)
class PreservedPanelSource:
    """An explicit source reference retained from a native record."""

    missing_id: int | None = None


@dataclass(frozen=True)
class Control:
    name: str
    kind: str
    rect: tuple[int, int, int, int] | None
    attribute: str = ""
    title: str = ""
    commands: tuple[Command, ...] = ()
    explicit_menu: ExplicitMenu | None = None
    pages: tuple["Page", ...] = ()
    anchors: tuple[Anchor, ...] = ()
    editor_type: Domain | None = None
    open_button: bool | None = None
    choice_button: bool | None = None
    clear_button: bool | None = None
    choice_from_list: bool = False
    mask: str = ""
    multiline: bool = False
    font: ControlFont | None = None
    columns: tuple[Column, ...] = ()
    static_columns: tuple[ScreenColumn, ...] | None = None
    initial_list_display: int = 0
    initial_tree_root_expanded: bool | None = None
    initial_column: str | None = None
    available_fields: str | None = None
    table_provider_domain: Domain | None = None
    table_pattern_domain: Domain | None = None
    value_table_provider_flag: int | None = None
    composer_provider_flag: int | None = None
    events: tuple[tuple[str, str], ...] = ()
    binding: Binding | None = None
    option: list | None = None
    group_start: bool = False
    minimum: int = 0
    maximum: int = 100
    step: int = 1
    page_step: int = 10
    orientation: str = "auto"
    page_size: tuple[int, int] | None = None
    document: list | None = None
    sheet_controls: tuple["SheetControl", ...] = ()
    standard_action: list | None = None
    auto_fill: bool = False
    leading_commands: int = 0
    button_alignment: int = 2
    button_frame_flags: int = 7
    secondary: bool = False
    action_source: int | str | PreservedPanelSource = 0
    tab_order: int | None = None
    tab_display: int | None = None
    catalog_tree: bool | None = None
    catalog_list_provider_format: int = 10
    read_only: bool | None = None
    enabled: bool | None = None
    choices: ChoiceList | None = None
    hierarchical_view: bool | None = None
    choice_mode: bool | None = None
    reorder_rows: bool | None = None
    picture: list | None = None
    picture_position: int = 1
    border_color: list | None = None
    visible: bool = True
    hyperlink: bool | None = None
    edit_mode: int | None = None
    dialog_edit_command: bool | None = None
    tree_links: tuple[CatalogTreeLink, ...] = ()
    chart_list_provider: str | None = None
    change_row_composition: bool | None = None
    show_header: bool | None = None
    image_size_mode: int = 0
    image_tab_stop: bool = True
    tooltip: str | dict[str, str] | None = None
    owner_filter: str = ""
    key: str | None = None
    html_frame: list | None = None
    html_view: bool = False
    html_tail_token: str = "0"
    auto_tab_order: bool | None = None
    background_color: list | None = None
    background_picture_size_mode: int | None = None
    transparent_background: bool = False

    @property
    def identifier(self) -> str:
        return self.key or self.name


def walk_controls(controls: Iterable[Control]) -> Iterator[Control]:
    for control in controls:
        yield control
        for page in control.pages:
            yield from walk_controls(page.controls)
        yield from walk_controls(child.control for child in control.sheet_controls)


@dataclass(frozen=True)
class SheetControl:
    control: Control
    start: tuple[int, ...]
    end: tuple[int, ...]
    embedded: bool
    visible: bool
    parameters: tuple[int, ...]

    def placement(self) -> list:
        return [3, *self.start, *self.end, int(self.embedded), int(self.visible), *self.parameters]


@dataclass(frozen=True)
class Page:
    name: str
    title: str | dict[str, str]
    controls: tuple[Control, ...]
    visible: bool = True
    enabled: bool = True


_SERVICE_ATTRIBUTE = "ОбработкаОбъект"
_WINDOW_LOCATIONS = {"auto": 0, "center": 1}
_AUTO_NUMBERING_OBJECTS = {
    "DocumentObject", "CatalogObject", "ChartOfCharacteristicTypesObject", "BusinessProcessObject", "TaskObject",
}


@dataclass(frozen=True)
class Description:
    title: str
    width: int
    height: int
    attributes: dict[str, Domain]
    pages: tuple[Page, ...]
    module: str
    main_attribute: str | None = _SERVICE_ATTRIBUTE
    service_attribute: str = _SERVICE_ATTRIBUTE
    events: tuple[tuple[str, str], ...] = ()
    tab_display: int | None = None
    choice_mode: bool | None = None
    auto_numbering: str | None = None
    initial_focus: str | None = None
    main_object_creation: str | None = None
    allow_docking: bool = False
    resizable: bool = True
    window_location: int = 0
    form_name: str = DEFAULT_FORM_NAME
    auto_tab_order: bool | None = None
    initial_list_order: tuple[str, str] | None = None
    initial_list_order_explicit: bool = False
    main_object_creation_on_context_error: bool = False
    native_control_ids: dict[str, str] = field(default_factory=dict)


def _object(
    value, required: set[str], path: str, *, optional: frozenset[str] = frozenset()
) -> dict:
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected an object")
    missing = required - value.keys()
    unexpected = value.keys() - required - optional
    if missing:
        raise ValueError(f"{path}: missing keys: {', '.join(sorted(missing))}")
    if unexpected:
        raise ValueError(f"{path}: unsupported keys: {', '.join(sorted(unexpected))}")
    return value


def _html_frame(value, path: str) -> list | None:
    frame = _object(value, {"type"}, path, optional=frozenset({"thickness"}))
    kind = frame["type"]
    if kind == "standard":
        if "thickness" in frame:
            raise ValueError(f"{path}.thickness: standard frame uses the platform thickness")
        return None
    if not isinstance(kind, str) or kind not in _HTML_FRAME_TYPES:
        raise ValueError(f"{path}.type: expected standard, none, single or topLine")
    thickness = frame.get("thickness")
    if type(thickness) is not int or not 1 <= thickness < 2**31:
        raise ValueError(f"{path}.thickness: expected a positive 32-bit integer")
    return [3, 0, [0], _HTML_FRAME_TYPES[kind], thickness, 0, "48312c09-257f-4b29-b280-284dd89efc1e"]


def _array(value, path: str) -> list:
    if not isinstance(value, list):
        raise TypeError(f"{path}: expected an array")
    return value


def _optional_boolean(item: dict, key: str, path: str) -> bool | None:
    if key not in item:
        return None
    value = item[key]
    if type(value) is not bool:
        raise ValueError(f"{path}.{key}: expected true or false")
    return value


def _text(value, path: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{path}: expected a non-empty string")
    return value


def _caption(value, path: str) -> str:
    return "" if value == "" else _text(value, path)


def _tooltip(value, path: str) -> str | dict[str, str]:
    if isinstance(value, str):
        if "\0" in value:
            raise ValueError(f"{path}: expected a string without NUL")
        return value
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected a string or localized object")
    translations = {}
    for language, text in value.items():
        language = _text(language, path + ".language")
        if not isinstance(text, str) or "\0" in text:
            raise ValueError(f"{path}.{language}: expected a string without NUL")
        translations[language] = text
    return translations


def _blank_control_caption(value, path: str) -> str:
    if not isinstance(value, str) or "\0" in value:
        raise ValueError(f"{path}: expected a string without NUL")
    return value


def _command_caption(value, path: str) -> str | dict[str, str]:
    if not isinstance(value, dict):
        return _caption(value, path)
    captions = {}
    for language, text in value.items():
        language = _text(language, path + ".language")
        if not isinstance(text, str) or "\0" in text:
            raise ValueError(f"{path}.{language}: expected a string without NUL")
        captions[language] = text
    return captions


def _select_choices(value, export, path: str) -> ChoiceList:
    source = _object(value, {"items"}, path, optional=frozenset({"lastId"}))
    choices = []
    ids = set()
    for index, row in enumerate(_array(source["items"], path + ".items")):
        location = f"{path}.items[{index}]"
        item = _object(row, {"value", "presentation"}, location, optional=frozenset({"id"}))
        ident = item.get("id", index)
        if type(ident) is not int or not 0 <= ident < 2**31 or ident in ids:
            raise ValueError(f"{location}.id: expected a unique nonnegative signed 32-bit integer")
        ids.add(ident)
        atom = item["value"]
        if isinstance(atom, str) and "\0" in atom:
            raise ValueError(f"{location}.value: expected a string without NUL")
        choices.append(Choice(ident, option_value(atom, export, location + ".value"),
                              _command_caption(item["presentation"], location + ".presentation")))
    maximum = max(ids, default=-1)
    last_id = source.get("lastId", maximum)
    if type(last_id) is not int or not maximum <= last_id < 2**31:
        raise ValueError(f"{path}.lastId: expected a signed 32-bit integer at least {maximum}")
    return ChoiceList(tuple(choices), last_id)


def _control_font(value, path: str) -> ControlFont:
    switches = ("bold", "italic", "underline", "strikeout")
    item = _object(value, set(), path, optional=frozenset({"name", "size", "styleItem", *switches}))
    overrides = {name: item[name] for name in switches if name in item}
    for name, enabled in overrides.items():
        if type(enabled) is not bool:
            raise ValueError(f"{path}.{name}: expected a boolean")
    family = _text(item["name"], path + ".name") if "name" in item else None
    size_tenths = None
    if "size" in item:
        size = item["size"]
        scaled = Decimal(str(size)) * 10 if type(size) in (float, int) else Decimal("NaN")
        if not scaled.is_finite() or not 0 < scaled < 2**31 or scaled != scaled.to_integral_value():
            raise ValueError(f"{path}.size: expected a positive size in tenths of a point")
        size_tenths = int(scaled)
    style_item: int | str | None = None
    if "styleItem" in item:
        reference = item["styleItem"]
        if type(reference) is int and -(2**31) <= reference < 0:
            style_item = reference
        elif isinstance(reference, str):
            try:
                style_item = str(UUID(reference))
            except ValueError:
                raise ValueError(f"{path}.styleItem: expected a negative built-in identifier or UUID") from None
        else:
            raise ValueError(f"{path}.styleItem: expected a negative built-in identifier or UUID")
    return ControlFont(name=family, size_tenths=size_tenths, style_item=style_item, **overrides)


def _name(value, path: str, seen: set[str] | None = None) -> str:
    if not isinstance(value, str) or not value.isidentifier():
        raise ValueError(f"{path}: expected an identifier")
    if seen is not None:
        key = value.casefold()
        if key in seen:
            raise ValueError(f"{path}: duplicate name {value!r}")
        seen.add(key)
    return value


def _catalog_tree_link(value, path: str) -> CatalogTreeLink:
    item = _object(value, set(), path, optional=frozenset({"control", "selector", "path"}))
    control = _name(item["control"], path + ".control") if "control" in item else None
    if ("selector" in item) == ("path" in item):
        raise ValueError(f"{path}: specify exactly one of selector and path")
    if "selector" in item:
        if control is None:
            raise ValueError(f"{path}: missing keys: control")
        selector = item["selector"]
        if type(selector) is not int or selector not in (34, 35):
            raise ValueError(f"{path}.selector: expected 34 or 35")
        return CatalogTreeLink(control, selector=selector)
    segments = _array(item["path"], path + ".path")
    if not segments:
        raise ValueError(f"{path}.path: expected a nonempty selection path")
    parts = []
    for index, entry in enumerate(segments):
        segment = _array(entry, f"{path}.path[{index}]")
        if not segment or any(type(part) is not int or not -(2**31) <= part < 2**31 for part in segment):
            raise ValueError(f"{path}.path[{index}]: expected a nonempty array of signed 32-bit integers")
        parts.append(tuple(segment))
    return CatalogTreeLink(control, path=tuple(parts))


def _attribute_name(value, names: Collection[str], path: str, *, missing: str) -> str:
    name = _name(value, path)
    if name in names:
        return name
    for declared in names:
        if declared.casefold() == name.casefold():
            return declared
    raise ValueError(f"{path}: {missing} attribute {name!r}")


def _coordinates(value, count: int, path: str) -> list[int]:
    array = _array(value, path)
    if len(array) != count or any(type(n) is not int or n < 0 for n in array):
        raise ValueError(f"{path}: expected {count} nonnegative integers")
    return array


def _color(value, path: str) -> list:
    if value == "auto":
        return [3, 4, [0]]
    if isinstance(value, dict) and value.keys() == {"rgb"}:
        red, green, blue = _coordinates(value["rgb"], 3, path + ".rgb")
        if max(red, green, blue) > 255:
            raise ValueError(f"{path}.rgb: expected three integers from 0 to 255")
        return [3, 0, [red | (green << 8) | (blue << 16)]]
    if isinstance(value, dict) and value.keys() == {"styleItem"}:
        style = value["styleItem"]
        if type(style) is not int or not -(2**31) <= style < 0:
            raise ValueError(f"{path}.styleItem: expected a negative built-in style identifier")
        return [3, 3, [style]]
    raise ValueError(f"{path}: expected auto, rgb or styleItem")


def _image_size_mode(item: dict, key: str, path: str) -> int:
    mode = item.get(key, "actual")
    if not isinstance(mode, str) or mode not in IMAGE_SIZE_MODES:
        raise ValueError(f"{path}.{key}: expected one of {', '.join(IMAGE_SIZE_MODES)}")
    return IMAGE_SIZE_MODES[mode]


_EDGES = {"left": "x", "right": "x", "top": "y", "bottom": "y"}
# Opposite side and the coordinate indices used to keep the original extent.
_OPPOSITE_EDGE = {
    "left": ("right", 0, 2), "right": ("left", 2, 0),
    "top": ("bottom", 1, 3), "bottom": ("top", 3, 1),
}
_BOUND_KINDS = {"field", "table", "checkBox", "selectField"}

_CONTROL_KEYS = {
    **{kind: set() for kind in WIDGETS},
    "field": set(),
    "label": {"title"},
    "group": {"title"},
    "table": set(),
    "checkBox": {"title"},
    "selectField": set(),
    "panel": {"pages"},
    "commandPanel": {"commands"},
}
_PROCEDURE = re.compile(
    r"^\s*(?:Процедура|Procedure)\s+(\w+)\s*\(", re.MULTILINE | re.IGNORECASE
)


_COMMAND_DISPLAY = {"auto": 0, "text": 1, "image": 2, "textAndImage": 3}
_BUTTON_ALIGNMENT = {"left": 0, "center": 1, "right": 2}
_LABEL_PICTURE_POSITIONS = {"left": 1, "top": 2, "right": 3}


def _handler(value, handlers: set[str] | None, path: str, *, allow_unresolved: bool = False) -> str:
    if allow_unresolved and isinstance(value, dict):
        retained = _object(value, {"unresolved"}, path)
        return _name(retained["unresolved"], path + ".unresolved")
    name = _name(value, path)
    if handlers is not None and name.casefold() not in handlers:
        raise ValueError(f"{path}: procedure {name!r} missing from BSL module")
    return name


def _commands(
    value, handlers: set[str], path: str, source_dir: Path, metadata_root: MetadataExport | None, *, auto_fill: bool = False,
    allow_platform_fill: bool = False,
    menu_definitions: dict[tuple[str, int], tuple[str, tuple[Command, ...]] | None] | None = None,
) -> tuple[Command, ...]:
    if menu_definitions is None:
        menu_definitions = {(DEFAULT_MENU_NAMESPACE, ROOT_MENU_ID): None}
        if auto_fill:
            menu_definitions[DEFAULT_MENU_NAMESPACE, AUTO_ACTIONS_MENU_ID] = None
    seen: set[str] = set()
    commands = []
    for index, item in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        kind = item.get("kind", "action") if isinstance(item, dict) else "action"
        common = {"kind", "display"}
        if kind == "submenu":
            item = _object(item, {"name", "title", "commands"}, location,
                           optional=frozenset(common | {
                               "menuId", "menuNamespace", "overrideTitle", "autoMenu", "goToItemType", "platformFill",
                           }))
        elif kind == "separator":
            item = _object(item, {"name"}, location, optional=frozenset(common | {"title"}))
        elif kind == "action":
            item = _object(item, {"name", "title"}, location,
                           optional=frozenset(common | {"handler", "standardAction", "overrideTitle",
                                                       "tooltip", "key", "actionTitle", "picture",
                                                       "bslActionExtension"}))
        else:
            raise ValueError(f"{location}.kind: expected action, submenu or separator")
        name = _name(item["name"], location + ".name", None if kind == "separator" or "key" in item else seen)
        if "key" in item:
            _name(item["key"], location + ".key", seen)
        title = _command_caption(item.get("title", ""), location + ".title")
        presentation = item.get("display", "auto")
        if not isinstance(presentation, str) or presentation not in _COMMAND_DISPLAY:
            raise ValueError(f"{location}.display: expected auto, text, image or textAndImage")
        display = _COMMAND_DISPLAY[presentation]
        if kind == "separator":
            commands.append(Command(name, title, display=display, kind=kind))
            continue
        if kind == "submenu":
            auto_menu = item.get("autoMenu")
            if "autoMenu" in item:
                if not auto_fill:
                    raise ValueError(f"{location}.autoMenu: requires an automatically filled command panel")
                if auto_menu not in ("actions", "goTo"):
                    raise ValueError(f"{location}.autoMenu: expected actions or goTo")
                if "menuId" in item or "menuNamespace" in item:
                    raise ValueError(f"{location}.autoMenu: cannot specify a separate menu ID")
            go_to_item_type = item.get("goToItemType", 7)
            if "goToItemType" in item and auto_menu != "goTo":
                raise ValueError(f"{location}.goToItemType: requires autoMenu=goTo")
            if type(go_to_item_type) is not int or go_to_item_type not in (7, 8):
                raise ValueError(f"{location}.goToItemType: expected 7 or 8")
            override_title = item.get("overrideTitle", True)
            if type(override_title) is not bool:
                raise ValueError(f"{location}.overrideTitle: expected true or false")
            if auto_menu == "goTo" and (override_title or display != 0):
                raise ValueError(f"{location}.autoMenu: goTo requires overrideTitle=false and display=auto")
            menu_id = item.get("menuId")
            namespace = AUTO_GOTO_MENU_NAMESPACE if auto_menu == "goTo" else DEFAULT_MENU_NAMESPACE
            if auto_menu == "goTo":
                menu_id = AUTO_GOTO_MENU_ID
            if "menuNamespace" in item:
                if "menuId" not in item:
                    raise ValueError(f"{location}.menuNamespace: requires an explicit menuId")
                declared = item["menuNamespace"]
                if not isinstance(declared, str):
                    raise ValueError(f"{location}.menuNamespace: expected a UUID")
                try:
                    namespace = str(UUID(declared))
                except ValueError as exc:
                    raise ValueError(f"{location}.menuNamespace: expected a UUID") from exc
            fill_after = None
            place_go_to = False
            if "platformFill" in item:
                fill_path = location + ".platformFill"
                fill = _object(item["platformFill"], {"after"}, fill_path, optional=frozenset({"placeGoTo"}))
                if not allow_platform_fill or (namespace, menu_id) not in (
                    (DEFAULT_MENU_NAMESPACE, AUTO_ACTIONS_MENU_ID), (AUTO_GOTO_MENU_NAMESPACE, AUTO_GOTO_MENU_ID),
                ):
                    raise ValueError(f"{fill_path}: requires a static Actions or GoTo menu")
                fill_after = fill["after"]
                if type(fill_after) is not int or fill_after < 0:
                    raise ValueError(f"{fill_path}.after: expected a nonnegative command count")
                place_go_to = fill.get("placeGoTo", False)
                if type(place_go_to) is not bool:
                    raise ValueError(f"{fill_path}.placeGoTo: expected true or false")
            child_path = location + ".commands"
            if "menuId" in item or auto_menu == "goTo":
                if type(menu_id) is not int or not 1 <= menu_id <= 2**31 - 1:
                    raise ValueError(f"{location}.menuId: expected a positive 32-bit menu number")
                key = namespace, menu_id
                declaration = json.dumps([item["commands"], fill_after, place_go_to], ensure_ascii=False, sort_keys=True)
                if key in menu_definitions:
                    previous = menu_definitions[key]
                    if previous is None:
                        raise ValueError(f"{location}.menuId: expected a free number for an explicit submenu")
                    if declaration != previous[0]:
                        raise ValueError(f"{location}.commands: conflicting contents for the same submenu")
                    children = previous[1]
                else:
                    menu_definitions[key] = None
                    children = _commands(item["commands"], handlers, child_path, source_dir, metadata_root,
                                         allow_platform_fill=allow_platform_fill, menu_definitions=menu_definitions)
                    menu_definitions[key] = declaration, children
            else:
                children = _commands(item["commands"], handlers, child_path, source_dir, metadata_root,
                                     allow_platform_fill=allow_platform_fill, menu_definitions=menu_definitions)
            if fill_after is not None and fill_after > len(children):
                raise ValueError(f"{location}.platformFill.after: exceeds the number of explicit commands")
            if place_go_to and (
                (namespace, menu_id) != (DEFAULT_MENU_NAMESPACE, AUTO_ACTIONS_MENU_ID)
                or sum((child.menu_namespace, child.menu_id) == (AUTO_GOTO_MENU_NAMESPACE, AUTO_GOTO_MENU_ID)
                       for child in children) != 1
            ):
                raise ValueError(f"{location}.platformFill.placeGoTo: requires one explicit GoTo child of Actions")
            commands.append(Command(name, title, display=display, kind=kind, commands=children,
                                    override_title=override_title, menu_id=menu_id, menu_namespace=namespace,
                                    auto_menu=auto_menu, go_to_item_type=go_to_item_type, platform_fill_after=fill_after,
                                    platform_go_to_placement=place_go_to))
            continue
        if ("handler" in item) == ("standardAction" in item):
            raise ValueError(f"{location}: specify exactly one of handler and standardAction")
        action: str | list
        if "handler" in item:
            action = _handler(item["handler"], handlers, location + ".handler", allow_unresolved=True)
        else:
            action = standard_action(item["standardAction"], location + ".standardAction")
        override_title = item.get("overrideTitle", True)
        if type(override_title) is not bool:
            raise ValueError(f"{location}.overrideTitle: expected true or false")
        action_title = None
        if "actionTitle" in item:
            if not isinstance(action, str):
                raise ValueError(f"{location}.actionTitle: requires a BSL handler")
            action_title = _command_caption(item["actionTitle"], location + ".actionTitle")
        tooltip = None
        if "tooltip" in item:
            if not isinstance(action, str):
                raise ValueError(f"{location}.tooltip: requires a BSL handler")
            tooltip = _command_caption(item["tooltip"], location + ".tooltip")
        picture = None
        if "picture" in item:
            if not isinstance(action, str):
                raise ValueError(f"{location}.picture: requires a BSL handler")
            picture = read_picture(item["picture"], source_dir, metadata_root, location + ".picture")
        caption_records = None
        auxiliary = None
        trailer = 0
        if "bslActionExtension" in item:
            extension_path = location + ".bslActionExtension"
            if not isinstance(action, str):
                raise ValueError(f"{extension_path}: requires a BSL handler")
            extension = _object(item["bslActionExtension"], {"auxiliary", "trailer"}, extension_path,
                                optional=frozenset({"captionRecords"}))
            values = _array(extension["auxiliary"], extension_path + ".auxiliary")
            if (len(values) != 3 or type(values[0]) is not int or values[0] != 0
                    or any(type(value) is not int or not 0 <= value <= 4294967295 for value in values[1:])):
                raise ValueError(f"{extension_path}.auxiliary: expected [0, uint32, uint32]")
            auxiliary = values[0], values[1], values[2]
            trailer = extension["trailer"]
            if type(trailer) is not int or trailer not in (1, 2):
                raise ValueError(f"{extension_path}.trailer: expected 1 or 2")
            if "captionRecords" in extension:
                if "tooltip" in item:
                    raise ValueError(f"{extension_path}.captionRecords: conflicts with tooltip")
                captions = _array(extension["captionRecords"], extension_path + ".captionRecords")
                if len(captions) != 2:
                    raise ValueError(f"{extension_path}.captionRecords: expected two localized captions")
                caption_records = (_command_caption(captions[0], extension_path + ".captionRecords[0]"),
                                   _command_caption(captions[1], extension_path + ".captionRecords[1]"))
        commands.append(Command(name, title, action, display, override_title=override_title,
                                action_title=action_title, tooltip=tooltip, picture=picture,
                                bsl_caption_records=caption_records, bsl_auxiliary=auxiliary,
                                bsl_trailer=trailer))
    return tuple(commands)


_TAB_DISPLAY = {
    "hidden": 0,
    "top": 1,
    "bottom": 2,
    "leftVertical": 3,
    "rightVertical": 4,
    "leftHorizontal": 5,
    "rightHorizontal": 6,
    "topScrollable": 7,
    "topMultiline": 8,
}


def _tab_display(item: dict, path: str) -> int | None:
    if "tabDisplay" not in item:
        return None
    setting = item["tabDisplay"]
    if not isinstance(setting, str) or setting not in _TAB_DISPLAY:
        raise ValueError(f"{path}.tabDisplay: expected one of {', '.join(_TAB_DISPLAY)}")
    return _TAB_DISPLAY[setting]


def _action_source(value, path: str) -> int | str | PreservedPanelSource:
    if value == "form":
        return 0
    if value is None:
        return 4294967295
    if isinstance(value, dict):
        if set(value) == {"missingId"}:
            missing_id = value["missingId"]
            if type(missing_id) is not int or not 2 <= missing_id < 4294967295:
                raise ValueError(f"{path}.missingId: expected an element ID from 2 to 4294967294")
            return PreservedPanelSource(missing_id)
        if set(value) == {"self"}:
            if value["self"] is not True:
                raise ValueError(f"{path}.self: expected true")
            return PreservedPanelSource()
    source = _object(value, {"control"}, path)
    return _name(source["control"], path + ".control")


def _pages(
    value,
    resolver: BindingResolver,
    handlers: set[str],
    control_names: set[str],
    path: str,
    metadata_root: MetadataExport | None,
    source_dir: Path,
    *, in_sheet: bool = False, container_size: tuple[int, int] | None = None, native_transfer: bool = False,
) -> tuple[Page, ...]:
    seen: set[str] = set()
    pages = []
    for index, page in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        page = _object(page, {"name", "title", "controls"}, location, optional=frozenset({"visible", "enabled"}))
        name = "" if page["name"] == "" else _name(page["name"], location + ".name", seen)
        title = _command_caption(page["title"], location + ".title")
        visible = _optional_boolean(page, "visible", location)
        enabled = _optional_boolean(page, "enabled", location)
        controls = tuple(
            _control(
                item, resolver, handlers, control_names, f"{location}.controls[{i}]", metadata_root, source_dir,
                in_sheet=in_sheet, container_size=container_size, native_transfer=native_transfer,
            )
            for i, item in enumerate(_array(page["controls"], location + ".controls"))
        )
        pages.append(Page(
            name, title, controls, visible=True if visible is None else visible,
            enabled=True if enabled is None else enabled,
        ))
    if not pages:
        raise ValueError(f"{path}: at least one page is required")
    sibling_keys = {control.identifier.casefold() for page in pages for control in page.controls}
    for page_index, page in enumerate(pages):
        runtime_names: set[str] = set()
        unkeyed_names = {control.name.casefold() for control in page.controls if control.key is None}
        for index, control in enumerate(page.controls):
            location = f"{path}[{page_index}].controls[{index}]"
            if control.name and (not native_transfer or control.name.casefold() in unkeyed_names):
                _name(control.name, location + ".name", runtime_names)
            for anchor in control.anchors:
                if anchor.control and anchor.control.casefold() not in sibling_keys:
                    raise ValueError(f"{location}.anchors.{anchor.edge}: unknown control {anchor.control!r} in this panel")
    return tuple(pages)


def _native_control_ids(value, controls: Mapping[str, Control]) -> dict[str, str]:
    path = "description.nativeControlIds"
    keys: set[str] = set()
    ids: set[int] = set()
    result = {}
    for index, row in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        row = _object(row, {"key", "id"}, location)
        key = _name(row["key"], location + ".key", keys).casefold()
        if key not in controls:
            raise ValueError(f"{location}.key: unknown control key {row['key']!r}")
        element_id = row["id"]
        if type(element_id) is not int or not 0 < element_id < 2**32 - 1:
            raise ValueError(f"{location}.id: expected a positive element ID below 4294967295")
        if element_id in ids:
            raise ValueError(f"{location}.id: duplicate native control ID {element_id}")
        ids.add(element_id)
        result[key] = str(element_id)
    if result.keys() != controls.keys():
        raise ValueError(f"{path}: expected an ID for every declared control")
    return result


def _anchors(
    value, path: str, name: str, rect: tuple[int, int, int, int]
) -> tuple[Anchor, ...]:
    anchors = []
    declarations = _object(value, set(), path, optional=frozenset(_EDGES))
    for edge, declaration in declarations.items():
        location = f"{path}.{edge}"
        if isinstance(declaration, list) and len(declaration) != 2:
            raise ValueError(f"{location}: expected two link slots")
        links = declaration if isinstance(declaration, list) else [declaration]
        for slot, link in enumerate(links, start=1):
            if link is None and isinstance(declaration, list):
                continue
            link = _object(link, {"edge", "offset"}, location, optional=frozenset({"control"}))
            target_edge = link["edge"]
            if not isinstance(target_edge, str) or _EDGES.get(target_edge) != _EDGES[edge]:
                target = "control" if "control" in link else "page"
                raise ValueError(f"{location}.edge: expected a {target} edge on the same axis")
            offset = link["offset"]
            if type(offset) is not int or not -32768 <= offset <= 32767:
                raise ValueError(f"{location}.offset: expected a signed 16-bit integer")
            control = _name(link["control"], location + ".control") if "control" in link else None
            anchors.append(Anchor(edge, target_edge, offset, control, slot))
            if isinstance(declaration, dict) and control and control.casefold() != name.casefold():
                # With the opposite edge free, 1C may leave even the linked edge
                # stationary. Keep the declared size when moving one edge.
                opposite, start, end = _OPPOSITE_EDGE[edge]
                if opposite not in declarations:
                    anchors.append(Anchor(opposite, edge, rect[end] - rect[start], name, 1))
    return tuple(anchors)


def _columns(value, handlers: set[str], path: str, root: MetadataRoot) -> tuple[Column, ...]:
    seen: set[str] = set()
    result = []
    for index, col in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        col = _object(
            col, {"name", "title", "type"}, location, optional=frozenset({"readOnly", "onChange"})
        )
        name = _name(col["name"], location + ".name", seen)
        title = _text(col["title"], location + ".title")
        if any(ord(symbol) < 32 for symbol in title):
            raise ValueError(f"{location}.title: expected a single-line caption")
        domain = parse_domain(col["type"], root, location + ".type")
        if not domain or domain[0].kind == "valueTable":
            raise ValueError(f"{location}.type: expected a scalar column type")
        read_only = col.get("readOnly", False)
        if type(read_only) is not bool:
            raise ValueError(f"{location}.readOnly: expected true or false")
        on_change = _name(col["onChange"], location + ".onChange") if "onChange" in col else ""
        if on_change and (read_only or on_change.casefold() not in handlers):
            raise ValueError(f"{location}.onChange: expected an editable column and a BSL procedure")
        result.append(Column(name, title, domain, read_only, on_change))
    if not result:
        raise ValueError(f"{path}: at least one column is required")
    return tuple(result)


_VALUE_LIST_SELECTORS = {"значение": 0, "представление": 1, "пометка": 2, "картинка": 3}
_SCREEN_FLAGS = {"readOnly": False, "visible": True, "enabled": True, "systemColumn": False, "showHierarchy": False}
_SCREEN_SELECTOR_KEYS = ("data", "checkData", "pictureData")


def _screen_selector(value, provider: ColumnProvider, domain: Domain,
                     root: MetadataExport | None, path: str) -> tuple[str | tuple[str, ...], Domain | None]:
    if provider == "named":
        return "" if value is None else _name(value, path), None
    if value is None:
        return ("-1",), None
    if provider == "valueList":
        if isinstance(value, str):
            value = _VALUE_LIST_SELECTORS.get(value.casefold())
        if type(value) is not int or value not in {-1, 0, 1, 2, 3}:
            raise ValueError(f"{path}: expected a value-list member or selector")
        return (str(value),), None
    return resolve_column_member(value, domain, root, path)


def _screen_width(item: dict, path: str) -> tuple[int, str]:
    width = item["width"]
    if type(width) is not int or width < -1 or (width == -1 and "pixelWidth" not in item):
        raise ValueError(f"{path}.width: expected a nonnegative integer, or -1 with pixelWidth")
    pixels = item.get("pixelWidth", 7 * width)
    if type(pixels) not in {int, float} or pixels < 0 or (type(pixels) is float and not isfinite(pixels)):
        raise ValueError(f"{path}.pixelWidth: expected a finite nonnegative number")
    return width, str(pixels)


def _static_columns(value, domain: Domain, columns: tuple[Column, ...], handlers: set[str],
                    root: MetadataExport | None, path: str, source_dir: Path) -> tuple[ScreenColumn, ...]:
    provider = column_provider(domain)
    provider_family = table_provider_family(domain)
    data_types = {column.name.casefold(): column.type for column in columns}
    seen: set[str] = set()
    result = []
    for index, col in enumerate(_array(value, path)):
        loc = f"{path}[{index}]"
        item = _object(
            col, {"name", "title", "width"}, loc,
            optional=frozenset({"pixelWidth", "valueType", "editorType", "editorKind", "editorChoices", "editorMask",
                                "editorButtons", "editorInputFormat", "editorAppearance", "editorAutoWrap", "editorAlignment",
                                "editorAppearancePosition22", "editorAppearancePosition32",
                                "events", "rowPictures", "checkMarkStyle", "position",
                                *_SCREEN_SELECTOR_KEYS, *_SCREEN_FLAGS}),
        )
        name = _text(item["name"], loc + ".name")
        if any(ord(symbol) < 32 for symbol in name) or name.casefold() in seen:
            raise ValueError(f"{loc}.name: expected a unique single-line column name")
        seen.add(name.casefold())
        title = item["title"]
        if not isinstance(title, str) or "\0" in title:
            raise ValueError(f"{loc}.title: expected a string without NUL")
        width, pixels = _screen_width(item, loc)
        position = item.get("position", "newColumn")
        if not isinstance(position, str) or position not in COLUMN_POSITIONS:
            raise ValueError(f"{loc}.position: expected newColumn, nextRow or sameColumn")
        check_mark_style = item.get("checkMarkStyle", 1)
        if type(check_mark_style) is not int or check_mark_style not in (0, 1, 2):
            raise ValueError(f"{loc}.checkMarkStyle: expected 0, 1 or 2")
        flags = {key: item.get(key, default) for key, default in _SCREEN_FLAGS.items()}
        for key, flag in flags.items():
            if type(flag) is not bool:
                raise ValueError(f"{loc}.{key}: expected a boolean")
        if flags["systemColumn"] and provider != "list":
            raise ValueError(f"{loc}.systemColumn: requires a metadata list")

        data, inferred = _screen_selector(item.get("data"), provider, domain, root, loc + ".data")
        if isinstance(data, str):
            inferred = data_types.get(data.casefold())
        # The accumulation-register list binds Recorder through its standard selector.
        recorder = provider_family == "AccumulationRegisterList" and data == ("-3",)
        bound_metadata_column = root is not None and (recorder or (provider in {"list", "section"} and bool(inferred)))
        selectors = (data, *(
            _screen_selector(item.get(key), provider, domain, root, loc + "." + key)[0]
            for key in _SCREEN_SELECTOR_KEYS[1:]
        ))
        value_type = inferred
        if "valueType" in item:
            value_type = parse_domain(
                item["valueType"], root, loc + ".valueType",
                screen_column=True, bound_metadata_column=bound_metadata_column,
            )
        editor_kind = item.get("editorKind", "field")
        if editor_kind not in ("field", "checkBox", "selectField"):
            raise ValueError(f"{loc}.editorKind: expected field, checkBox or selectField")
        editor_choices = None
        if "editorChoices" in item:
            if editor_kind != "selectField":
                raise ValueError(f"{loc}.editorChoices: requires a selectField editor")
            editor_choices = _select_choices(item["editorChoices"], root, loc + ".editorChoices")
        editor_type = value_type
        if editor_kind != "field":
            if "editorType" in item and item["editorType"] != []:
                raise ValueError(f"{loc}.editorType: use valueType for a checkBox or selectField editor")
            editor_type = ()
        elif "editorType" in item:
            setting = item["editorType"]
            editor_type = (
                parse_domain(
                    setting, root, loc + ".editorType",
                    screen_column=True, bound_metadata_column=bound_metadata_column,
                )
                if setting is not None else None
            )
        elif editor_type is None and not flags["systemColumn"]:
            editor_type = (ValueType("string"),)
        if value_type is None:
            value_type = editor_type or ()
        editor_mask = item.get("editorMask", "")
        if "editorMask" in item:
            if editor_kind != "field" or editor_type is None:
                raise ValueError(f"{loc}.editorMask: requires a field editor")
            if not isinstance(editor_mask, str) or "\0" in editor_mask:
                raise ValueError(f"{loc}.editorMask: expected a string without NUL")
        editor_input_format = None
        if "editorInputFormat" in item:
            format_path = loc + ".editorInputFormat"
            if editor_kind != "field" or editor_type is None:
                raise ValueError(f"{format_path}: requires a field editor")
            if editor_mask:
                raise ValueError(f"{format_path}: conflicts with editorMask")
            if not any(item_type.kind == "reference" for item_type in editor_type):
                raise ValueError(f"{format_path}: requires a metadata reference in the editor type")
            input_format = _object(item["editorInputFormat"], {"kind"}, format_path,
                                   optional=frozenset({"groupSelection"}))
            format_kind = _text(input_format["kind"], format_path + ".kind")
            if format_kind not in {"reference", "accountingAccount", "recorder", "subconto"}:
                raise ValueError(f"{format_path}.kind: unsupported input format")
            group_selection = input_format.get("groupSelection")
            if format_kind == "reference":
                if group_selection not in ("items", "groupsAndItems"):
                    raise ValueError(f"{format_path}.groupSelection: expected items or groupsAndItems")
            elif "groupSelection" in input_format:
                raise ValueError(f"{format_path}.groupSelection: requires the reference format")
            editor_input_format = ColumnInputFormat(format_kind, group_selection)
        editor_buttons = {}
        if "editorButtons" in item:
            button_path = loc + ".editorButtons"
            if editor_kind != "field" or editor_type is None:
                raise ValueError(f"{button_path}: requires a field editor")
            editor_buttons = _object(
                item["editorButtons"], set(), button_path,
                optional=frozenset({"choiceButton", "clearButton", "openButton"}),
            )
            for button, setting in editor_buttons.items():
                if type(setting) is not bool:
                    raise ValueError(f"{button_path}.{button}: expected a boolean")
        row_pictures = (
            read_picture(item["rowPictures"], source_dir, root, loc + ".rowPictures")
            if "rowPictures" in item else None
        )
        compact_editor_appearance = "editorAppearance" in item
        if compact_editor_appearance:
            if item["editorAppearance"] != "compact":
                raise ValueError(f"{loc}.editorAppearance: expected compact")
            if editor_kind not in {"field", "checkBox"} or editor_type is None:
                raise ValueError(f"{loc}.editorAppearance: requires a field or checkBox editor")
        editor_auto_wrap = item.get("editorAutoWrap")
        editor_alignment = item.get("editorAlignment")
        if "editorAutoWrap" in item or "editorAlignment" in item:
            if editor_kind != "field" or editor_type is None or not compact_editor_appearance:
                raise ValueError(f"{loc}: editorAutoWrap and editorAlignment require a compact field editor")
            if "editorAutoWrap" in item and type(editor_auto_wrap) is not bool:
                raise ValueError(f"{loc}.editorAutoWrap: expected a boolean")
            if "editorAlignment" in item and (
                not isinstance(editor_alignment, str) or editor_alignment not in COLUMN_EDITOR_ALIGNMENTS
            ):
                raise ValueError(f"{loc}.editorAlignment: expected left or auto")
        editor_appearance_position_22 = item.get("editorAppearancePosition22")
        if "editorAppearancePosition22" in item:
            position_path = f"{loc}.editorAppearancePosition22"
            if (not compact_editor_appearance or editor_kind != "field" or editor_type is None
                    or len(editor_type) != 1 or editor_type[0].kind not in {"number", "date"}):
                raise ValueError(f"{position_path}: requires a compact field editor with a single number or date type")
            default_position_22 = 1 if editor_type[0].kind == "number" else 2
            if type(editor_appearance_position_22) is not int or editor_appearance_position_22 not in (0, default_position_22):
                raise ValueError(f"{position_path}: expected 0 or {default_position_22}")
        editor_appearance_position_32 = item.get("editorAppearancePosition32")
        if "editorAppearancePosition32" in item:
            position_path = f"{loc}.editorAppearancePosition32"
            if not compact_editor_appearance or editor_kind != "field" or editor_type is None:
                raise ValueError(f"{position_path}: requires a compact field editor")
            kinds = {atom.kind for atom in editor_type}
            if kinds != {"reference"} and not (kinds == {"string"} and len(editor_type) == 1):
                raise ValueError(f"{position_path}: requires a single string or a reference-only type")
            if type(editor_appearance_position_32) is not int or editor_appearance_position_32 not in (0, 40):
                raise ValueError(f"{position_path}: expected 0 or 40")
        editor_events: tuple[tuple[str, str], ...] = ()
        if "events" in item:
            if editor_type is None:
                raise ValueError(f"{loc}.events: requires an editor")
            editor_events = _events(item["events"], EDITOR_SUPPORTED_EVENTS[editor_kind], loc + ".events", handlers)
        result.append(ScreenColumn(
            name, title, width, pixels, selectors, value_type, editor_type,
            flags["readOnly"], flags["visible"], flags["enabled"], flags["systemColumn"],
            editor_kind=editor_kind, editor_choices=editor_choices, editor_events=editor_events,
            show_hierarchy=flags["showHierarchy"], row_pictures=row_pictures,
            check_mark_style=check_mark_style, position=COLUMN_POSITIONS[position], editor_mask=editor_mask,
            editor_choice_button=editor_buttons.get("choiceButton"),
            editor_clear_button=editor_buttons.get("clearButton"),
            editor_open_button=editor_buttons.get("openButton"),
            editor_input_format=editor_input_format,
            compact_editor_appearance=compact_editor_appearance,
            editor_auto_wrap=editor_auto_wrap, editor_alignment=editor_alignment,
            editor_appearance_position_22=editor_appearance_position_22,
            editor_appearance_position_32=editor_appearance_position_32,
        ))
    return tuple(result)


def _events(
    value, supported: frozenset[str], path: str, handlers: set[str] | None = None,
    *, allow_unresolved: bool = False,
) -> tuple[tuple[str, str], ...]:
    events = _object(value, set(), path, optional=supported)
    return tuple(
        (event, _handler(target, handlers, f"{path}.{event}", allow_unresolved=allow_unresolved))
        for event, target in events.items()
    )


def _sheet_control(value, resolver, handlers, names, path, metadata_root, source_dir, index) -> SheetControl:
    if not isinstance(value, dict) or "placement" not in value:
        raise ValueError(f"{path}: expected a control with a spreadsheet placement")
    item = value.copy()
    if "rect" in item or "anchors" in item:
        raise ValueError(f"{path}: document controls use placement instead of rect and anchors")
    place = _object(item.pop("placement"), {"start", "end"}, path + ".placement",
                    optional=frozenset({"embeddedInCell", "visible", "parameters"}))

    def integers(key, default=None):
        numbers = place.get(key, default)
        if not isinstance(numbers, list) or len(numbers) != 4 or any(type(n) is not int for n in numbers):
            raise ValueError(f"{path}.placement.{key}: expected four integers")
        return tuple(numbers)

    start, end = integers("start"), integers("end")
    if min(*start[:2], *end[:2]) < 0:
        raise ValueError(f"{path}.placement: cell row and column must be nonnegative")
    embedded, visible = place.get("embeddedInCell", False), place.get("visible", True)
    if type(embedded) is not bool or type(visible) is not bool:
        raise ValueError(f"{path}.placement: expected boolean embeddedInCell and visible")
    params = integers("parameters", [1, 0, 0, index + 1])
    size = None
    if item.get("kind") == "panel" or (item.get("kind") == "tableField" and "pageSize" in item):
        width, height = _coordinates(item.pop("pageSize", None), 2, path + ".pageSize")
        size = (width, height)
    control = _control(item, resolver, handlers, names, path, metadata_root, source_dir,
                       in_sheet=True, cell_placement=True)
    if size is not None:
        control = replace(control, page_size=size)
    return SheetControl(control, start, end, embedded, visible, params)


def _control(
    value,
    resolver: BindingResolver,
    handlers: set[str],
    names: set[str],
    path: str,
    metadata_root: MetadataExport | None,
    source_dir: Path,
    *, in_sheet: bool = False, cell_placement: bool = False,
    container_size: tuple[int, int] | None = None, native_transfer: bool = False,
) -> Control:
    kind = value.get("kind") if isinstance(value, dict) else None
    if not isinstance(kind, str) or kind not in _CONTROL_KEYS:
        raise ValueError(f"{path}.kind: unsupported control kind {kind!r}")
    optional = {"key"} if cell_placement else {"key", "anchors", "tabOrder", "visible"}
    if kind in {"field", "group", "label"}:
        optional.add("font")
    if kind in READ_ONLY_KINDS:
        optional.add("readOnly")
    if kind in ENABLED_KINDS:
        optional.add("enabled")
    if kind in SUPPORTED_EVENTS:
        optional.add("events")
    if kind == "selectField":
        optional.add("choices")
    if kind == "panel":
        optional.update({"tabDisplay", "autoTabOrder", "backgroundPicture",
                         "backgroundPictureSizeMode", "backgroundColor"})
    if kind == "tableField":
        optional.update({"document", "controls"})
    if kind == "field":
        optional.update({"attribute", "choiceButton", "choiceFromList", "clearButton", "editorType", "mask", "multiline", "openButton", "stretch"})
    if kind == "checkBox":
        optional.add("attribute")
    if kind == "selectField":
        optional.update({"attribute", "openButton"})
    if kind == "table":
        optional.update({
            "attribute", "provider", "availableFields", "catalogListProviderFormat",
            "changeRowComposition", "choiceMode", "columns",
            "dialogEditCommand", "editMode", "editorType", "events",
            "hierarchicalView", "initialListDisplay", "initialTreeRootExpanded", "initialColumn",
            "elementType", "ownerFilter", "providerType", "reorderRows", "staticColumns", "tree", "treeLink",
            "valueTableProviderFlag", "composerProviderFlag",
            "stretch", "showHeader", "chartListProvider",
        })
    if kind == "label" or kind in DATA_WIDGETS:
        optional.add("attribute")
    if kind == "label":
        optional.update({"picturePosition", "hyperlink", "tooltip"})
    if kind in {"indicator", "trackBar"}:
        optional.update({"minimum", "maximum"})
    if kind == "separator":
        optional.add("orientation")
    if kind == "image":
        optional.update({"imageSizeMode", "tabStop", "hyperlink", "transparentBackground"})
    if kind == "trackBar":
        optional.update({"step", "pageStep"})
    if kind in {"button", "radioBtn"}:
        optional.add("title")
    if kind in {"button", "image", "label"}:
        optional.add("picture")
    if kind in {"button", "image"}:
        optional.add("borderColor")
    if kind == "button":
        optional.update({"standardAction", "commands"})
    if kind == "fieldHtml":
        optional.update({"frame", "htmlMode", "htmlTailToken"})
    if kind == "commandPanel":
        optional.update({"autoFill", "actionSource", "buttonAlignment", "buttonFrameFlags", "secondary",
                         "leadingCommands", "explicitMenu"})
    if kind == "radioBtn":
        optional.update({"attribute", "value", "groupStart"})
    required = {"kind", "name"} | _CONTROL_KEYS[kind]
    if kind == "commandPanel" and isinstance(value, dict) and "explicitMenu" in value:
        required.remove("commands")
        optional.add("commands")
    if kind == "label" and "attribute" in value:
        required.remove("title")
        optional.add("title")
    if not cell_placement:
        required.add("rect")
    item = _object(value, required, path, optional=frozenset(optional))
    if kind == "commandPanel" and item["name"] == "":
        name = ""
    else:
        name = _name(item["name"], path + ".name", None if "key" in item else names)
    key = _name(item["key"], path + ".key", names) if "key" in item else None
    if not name and key is None:
        # A declaration path is unique and cannot collide with a user identifier.
        key = path
    picture_position = item.get("picturePosition", "left")
    if not isinstance(picture_position, str) or picture_position not in _LABEL_PICTURE_POSITIONS:
        raise ValueError(f"{path}.picturePosition: expected left, top or right")
    position_code = _LABEL_PICTURE_POSITIONS[picture_position]
    tooltip = _tooltip(item["tooltip"], path + ".tooltip") if "tooltip" in item else None
    tab_order = item.get("tabOrder")
    if "tabOrder" in item and (type(tab_order) is not int or tab_order == 0 or not -(2**31) <= tab_order < 2**31):
        raise ValueError(f"{path}.tabOrder: expected a nonzero signed 32-bit integer")
    font = _control_font(item["font"], path + ".font") if "font" in item else None
    read_only = item.get("readOnly")
    if "readOnly" in item and type(read_only) is not bool:
        raise ValueError(f"{path}.readOnly: expected true or false")
    picture = read_picture(item["picture"], source_dir, metadata_root, path + ".picture") if "picture" in item else None
    enabled = item.get("enabled")
    if "enabled" in item and type(enabled) is not bool:
        raise ValueError(f"{path}.enabled: expected true or false")
    visible = item.get("visible", True)
    if type(visible) is not bool:
        raise ValueError(f"{path}.visible: expected true or false")
    hyperlink = item.get("hyperlink")
    if "hyperlink" in item and type(hyperlink) is not bool:
        raise ValueError(f"{path}.hyperlink: expected true or false")
    rect = None
    anchors: tuple[Anchor, ...] = ()
    if not cell_placement:
        left, top, right, bottom = _coordinates(item["rect"], 4, path + ".rect")
        rect = (left, top, right, bottom)
        anchors = _anchors(item.get("anchors", {}), path + ".anchors", key or name, rect)
        if "stretch" in item:
            stretch = item["stretch"]
            if stretch not in ("horizontal", "vertical", "both") or type(stretch) is not str:
                raise ValueError(f"{path}.stretch: expected horizontal, vertical or both")
            if item.get("anchors"):
                raise ValueError(f"{path}.stretch: cannot be combined with anchors")
            if container_size is None:
                raise ValueError(f"{path}.stretch: requires an ordinary page")
            extra = []
            if stretch in ("horizontal", "both"):
                extra.append(Anchor("right", "right", right - container_size[0], None, 1))
            if stretch in ("vertical", "both"):
                extra.append(Anchor("bottom", "bottom", bottom - container_size[1], None, 1))
            anchors = tuple(extra)
    if kind in {"indicator", "trackBar"}:
        minimum, maximum = item.get("minimum", 0), item.get("maximum", 100)
        step, page_step = item.get("step", 1), item.get("pageStep", 10)
        if any(type(n) is not int for n in (minimum, maximum, step, page_step)) or maximum < minimum:
            raise ValueError(f"{path}: expected an integer range with minimum <= maximum")
        if step <= 0 or page_step <= 0:
            raise ValueError(f"{path}: step and pageStep must be positive")
        binding = resolver.resolve(item["attribute"], path + ".attribute") if "attribute" in item else None
        if binding and (not binding.domain or len(binding.domain) != 1 or binding.domain[0].kind != "number"):
            raise ValueError(f"{path}.attribute: {kind} requires number")
        return Control(name, kind, rect, key=key, anchors=anchors, tab_order=tab_order, enabled=enabled, binding=binding, minimum=minimum,
                       maximum=maximum, step=step, page_step=page_step, visible=visible)
    if kind == "radioBtn":
        binding = resolver.resolve(item["attribute"], path + ".attribute") if "attribute" in item else None
        group_start = item.get("groupStart", binding is not None)
        if not isinstance(group_start, bool):
            raise ValueError(f"{path}.groupStart: expected a boolean")
        radio_events = _events(item["events"], SUPPORTED_EVENTS[kind], path + ".events", handlers) if "events" in item else ()
        return Control(name, kind, rect, key=key, title=_caption(item.get("title", ""), path + ".title"),
                       anchors=anchors, tab_order=tab_order, enabled=enabled, binding=binding,
                       option=option_value(item.get("value"), metadata_root, path + ".value"),
                       group_start=group_start, events=radio_events, visible=visible)
    if kind == "selectField" and "attribute" not in item:
        open_button = item.get("openButton")
        if "openButton" in item and type(open_button) is not bool:
            raise ValueError(f"{path}.openButton: expected a boolean")
        select_events = _events(item["events"], SUPPORTED_EVENTS[kind], path + ".events", handlers) if "events" in item else ()
        return Control(name, kind, rect, key=key, anchors=anchors, tab_order=tab_order, enabled=enabled,
                       read_only=read_only, events=select_events, open_button=open_button, visible=visible,
                       choices=_select_choices(item["choices"], metadata_root, path + ".choices")
                       if "choices" in item else None)
    if kind == "table" and ("attribute" in item) == ("provider" in item):
        raise ValueError(f"{path}: expected exactly one of attribute and provider")
    if kind == "table" and "provider" in item and "providerType" in item:
        raise ValueError(f"{path}.providerType: requires a bound table attribute")
    if kind in _BOUND_KINDS or "attribute" in item:
        binding = None
        if kind == "table" and "provider" in item:
            domain = resolver.standalone_provider(item["provider"], path + ".provider")
        elif "attribute" in item:
            binding = resolver.resolve(item["attribute"], path + ".attribute")
            if binding.domain is None and kind not in {"label", "selectField"} and not (kind == "field" and "editorType" in item):
                raise ValueError(f"{path}.attribute.type: specify the terminal domain")
            domain = binding.domain or ()
        else:
            domain = ()
        provider_domain = (
            parse_domain(item["providerType"], metadata_root, path + ".providerType")
            if kind == "table" and "providerType" in item else domain
        )
        if "columns" in item and (binding is None or binding.segments):
            raise ValueError(f"{path}.columns: initialization requires a direct valueTable attribute")
        is_value_table = len(domain) == 1 and domain[0].kind == "valueTable"
        if kind == "table" and table_provider(provider_domain) is None:
            provider_source = "providerType" if "providerType" in item else "attribute"
            raise ValueError(f"{path}.{provider_source}: no ordinary table provider for this type")
        provider_is_value_table = len(provider_domain) == 1 and provider_domain[0].kind == "valueTable"
        table_pattern_domain = binding.domain if kind == "table" and binding is not None else None
        if "elementType" in item:
            if item["elementType"] != "valueTable":
                raise ValueError(f"{path}.elementType: expected valueTable")
            if not provider_is_value_table:
                raise ValueError(f"{path}.elementType: requires a valueTable provider")
            table_pattern_domain = provider_domain
        composer_flag = item.get("composerProviderFlag")
        if "composerProviderFlag" in item:
            if type(composer_flag) is not int or composer_flag not in (0, 1):
                raise ValueError(f"{path}.composerProviderFlag: expected 0 or 1")
            if table_provider_family(provider_domain) not in {SETTINGS_COMPOSER_STRUCTURE_UUID, SETTINGS_COMPOSER_FILTER_UUID}:
                raise ValueError(f"{path}.composerProviderFlag: requires a settings composer structure or filter")
        provider_flag = item.get("valueTableProviderFlag")
        if "valueTableProviderFlag" in item:
            if type(provider_flag) is not int or provider_flag not in (0, 1):
                raise ValueError(f"{path}.valueTableProviderFlag: expected 0 or 1")
            if not provider_is_value_table:
                raise ValueError(f"{path}.valueTableProviderFlag: requires a valueTable provider")
        show_header = _optional_boolean(item, "showHeader", path)
        if show_header is not None and table_provider_family(provider_domain) not in {"FilterCriterionList", "valueTree"}:
            raise ValueError(f"{path}.showHeader: requires a FilterCriterionList or valueTree provider")
        catalog_list_provider_format = item.get("catalogListProviderFormat", 10)
        if "catalogListProviderFormat" in item:
            if type(catalog_list_provider_format) is not int or catalog_list_provider_format not in (10, 12):
                raise ValueError(f"{path}.catalogListProviderFormat: expected 10 or 12")
            if not catalog_list(provider_domain):
                raise ValueError(f"{path}.catalogListProviderFormat: requires a CatalogList provider")
        hierarchical_view = _optional_boolean(item, "hierarchicalView", path)
        choice_mode = _optional_boolean(item, "choiceMode", path)
        if (hierarchical_view is not None or choice_mode is not None) and not catalog_list(provider_domain):
            raise ValueError(f"{path}: hierarchicalView and choiceMode require a CatalogList provider")
        reorder_rows = _optional_boolean(item, "reorderRows", path)
        if reorder_rows is not None and not supports_reorder_rows(provider_domain):
            raise ValueError(f"{path}.reorderRows: requires a valueList or valueTree provider")
        available_fields = item.get("availableFields")
        if "availableFields" in item:
            if not isinstance(available_fields, str) or available_fields not in AVAILABLE_FIELDS_SETTINGS:
                raise ValueError(f"{path}.availableFields: expected order or select")
            if provider_domain != (ValueType("platform", (AVAILABLE_FIELDS_UUID,)),):
                raise ValueError(f"{path}.availableFields: requires the report builder's available fields")
        if "chartListProvider" in item and ("tree" in item or "treeLink" in item):
            raise ValueError(f"{path}.chartListProvider: cannot be combined with tree or treeLink")
        tree_links: tuple[CatalogTreeLink, ...] = ()
        if "treeLink" in item:
            provider_family = table_provider_family(provider_domain)
            if provider_family not in {"CatalogList", "ChartOfCharacteristicTypesList"}:
                raise ValueError(f"{path}.treeLink: requires a CatalogList provider")
            links = item["treeLink"]
            if isinstance(links, list):
                tree_links = tuple(_catalog_tree_link(link, f"{path}.treeLink[{index}]")
                                   for index, link in enumerate(links))
            else:
                tree_links = (_catalog_tree_link(links, path + ".treeLink"),)
            if provider_family == "ChartOfCharacteristicTypesList" and (
                len(tree_links) != 1 or tree_links[0].selector is None
            ):
                raise ValueError(f"{path}.treeLink: characteristic-plan list requires one control with selector 34 or 35")
        catalog_tree = item.get("tree")
        if "tree" in item:
            if type(catalog_tree) is not bool:
                raise ValueError(f"{path}.tree: expected true or false")
            provider_family = table_provider_family(provider_domain)
            if provider_family == "ChartOfCharacteristicTypesList":
                if catalog_tree is not True:
                    raise ValueError(f"{path}.tree: characteristic-plan tree requires true")
            elif provider_family != "CatalogList":
                raise ValueError(f"{path}.tree: requires a CatalogList provider")
        chart_list_provider = item.get("chartListProvider")
        if "chartListProvider" in item:
            if chart_list_provider != "standalone" or type(chart_list_provider) is not str:
                raise ValueError(f"{path}.chartListProvider: expected standalone")
            if binding is None or binding.segments or "providerType" in item:
                raise ValueError(f"{path}.chartListProvider: requires a directly bound table attribute")
            if table_provider_family(provider_domain) != "ChartOfCharacteristicTypesList":
                raise ValueError(f"{path}.chartListProvider: requires a characteristic-plan list")
            if metadata_root is None:
                raise ValueError(f"{path}.chartListProvider: requires metadata-root")
            owner_name = provider_domain[0].reference.partition(".")[2]
            owner = metadata_root.owner_object(
                f"ChartOfCharacteristicTypes.{owner_name}", path + ".chartListProvider",
            )
            properties = owner.find("./{*}Properties")
            if properties is None or (
                properties.findtext("./{*}Hierarchical") != "true"
                or properties.findtext("./{*}FoldersOnTop") != "true"
                or properties.findtext("./{*}DefaultPresentation") != "AsDescription"
            ):
                raise ValueError(f"{path}.chartListProvider: requires a verified hierarchical plan")
        initial_tree_root_expanded = _optional_boolean(item, "initialTreeRootExpanded", path)
        if "columns" in item and (not is_value_table or not provider_is_value_table):
            raise ValueError(f"{path}.columns: declared value-table columns require valueTable")
        if kind != "table" and is_value_table:
            raise ValueError(f"{path}.attribute: valueTable requires a table control")
        if kind in DATA_WIDGETS and (len(domain) != 1 or domain[0].kind != DATA_WIDGETS[kind]):
            raise ValueError(f"{path}.attribute: {kind} requires {DATA_WIDGETS[kind]}")
        if kind == "checkBox" and binding is not None and (len(domain) != 1 or domain[0].kind not in {"boolean", "number"}):
            raise ValueError(f"{path}.attribute: checkBox requires a boolean attribute or a numeric attribute")
        family = table_provider_family(domain) if kind == "table" else ""
        edit_mode = None
        if "editMode" in item:
            mode = item["editMode"]
            if not isinstance(mode, str) or mode not in EDIT_MODES:
                raise ValueError(f"{path}.editMode: expected list or dialog")
            if family not in EDIT_MODE_SLOTS:
                raise ValueError(f"{path}.editMode: requires an InformationRegisterList or CatalogList provider")
            edit_mode = EDIT_MODES[mode]
        dialog_edit_command = item.get("dialogEditCommand")
        if "dialogEditCommand" in item:
            if type(dialog_edit_command) is not bool:
                raise ValueError(f"{path}.dialogEditCommand: expected a boolean")
            if family not in DIALOG_EDIT_COMMAND_SLOTS:
                raise ValueError(f"{path}.dialogEditCommand: requires an InformationRegisterList or CatalogList provider")
        editor_type: Domain | None = None
        if "editorType" in item:
            if kind == "table" and column_provider(provider_domain) != "valueList":
                raise ValueError(f"{path}.editorType: requires a valueList table provider")
            editor_type = parse_domain(item["editorType"], metadata_root, path + ".editorType")
            if editor_type and editor_type[0].kind == "valueTable":
                raise ValueError(f"{path}.editorType: expected a scalar type")
        open_button = item.get("openButton")
        if "openButton" in item and type(open_button) is not bool:
            raise ValueError(f"{path}.openButton: expected a boolean")
        choice_button = item.get("choiceButton")
        if "choiceButton" in item and type(choice_button) is not bool:
            raise ValueError(f"{path}.choiceButton: expected a boolean")
        clear_button = item.get("clearButton")
        if "clearButton" in item and type(clear_button) is not bool:
            raise ValueError(f"{path}.clearButton: expected a boolean")
        choice_from_list = item.get("choiceFromList", False)
        if type(choice_from_list) is not bool:
            raise ValueError(f"{path}.choiceFromList: expected true or false")
        mask = item.get("mask", "")
        if not isinstance(mask, str) or "\0" in mask:
            raise ValueError(f"{path}.mask: expected a string without NUL")
        multiline = item.get("multiline", False)
        if type(multiline) is not bool:
            raise ValueError(f"{path}.multiline: expected a boolean")
        title = (_blank_control_caption(item.get("title", ""), path + ".title") if kind == "label"
                 else _caption(item["title"], path + ".title") if kind == "checkBox" else "")
        columns = (
            _columns(item["columns"], handlers, path + ".columns", metadata_root)
            if "columns" in item
            else ()
        )
        static_columns = (
            _static_columns(item["staticColumns"], provider_domain, columns, handlers, metadata_root, path + ".staticColumns",
                            source_dir)
            if "staticColumns" in item else None
        )
        initial_column = None
        if "initialColumn" in item:
            column_name = _name(item["initialColumn"], path + ".initialColumn")
            provider_family = table_provider_family(provider_domain)
            supported_list = provider_family in {"CatalogList", REPORT_BUILDER_FILTER_UUID} or (
                provider_family == "ChartOfCharacteristicTypesList" and bool(tree_links)
            )
            if not supported_list or catalog_tree is True or static_columns is None:
                raise ValueError(
                    f"{path}.initialColumn: requires staticColumns on a catalog list, "
                    "a linked characteristic-plan list or a report-builder filter"
                )
            matches = [column for column in static_columns if column.name.casefold() == column_name.casefold()]
            if len(matches) != 1 or not matches[0].visible or not matches[0].enabled or matches[0].system_column:
                raise ValueError(f"{path}.initialColumn: expected one visible, enabled, non-system static column")
            initial_column = matches[0].name
        if initial_tree_root_expanded is not None and (
            table_provider_family(provider_domain) != "ChartOfCharacteristicTypesList"
            or catalog_tree is not True or static_columns is None
            or not any(column.show_hierarchy and column.visible and column.enabled for column in static_columns)
        ):
            raise ValueError(f"{path}.initialTreeRootExpanded: requires a characteristic-plan tree with a visible hierarchy column")
        change_row_composition = item.get("changeRowComposition") if kind == "table" else None
        if "changeRowComposition" in item and type(change_row_composition) is not bool:
            raise ValueError(f"{path}.changeRowComposition: expected a boolean")
        initial_list_display = item.get("initialListDisplay", 0)
        if kind == "table" and (
            type(initial_list_display) is not int or initial_list_display not in {0, 1, 2, 4294967295}
        ):
            raise ValueError(f"{path}.initialListDisplay: expected 0, 1, 2 or 4294967295")
        events: tuple[tuple[str, str], ...] = ()
        if "events" in item:
            supported = table_event_keys(provider_domain) if kind == "table" else SUPPORTED_EVENTS[kind]
            events = _events(
                item["events"], supported, path + ".events", handlers,
                allow_unresolved=kind in {"table", "field"},
            )
        owner_filter = item.get("ownerFilter", "")
        if "ownerFilter" in item and (not isinstance(owner_filter, str) or not owner_filter.isidentifier()):
            raise ValueError(f"{path}.ownerFilter: expected a form attribute name")
        if owner_filter and kind == "table" and (
            len(domain) != 1 or domain[0].reference.partition(".")[0] != "CatalogList"
        ):
            raise ValueError(f"{path}.ownerFilter: expected a CatalogList table")
        return Control(
            name, kind, rect, key=key, attribute=(binding.root or "") if binding else "", binding=binding,
            title=title, anchors=anchors,
            editor_type=editor_type, open_button=open_button, choice_button=choice_button,
            clear_button=clear_button, mask=mask,
            choice_from_list=choice_from_list, multiline=multiline, font=font, columns=columns, events=events,
            static_columns=static_columns, initial_list_display=initial_list_display,
            initial_tree_root_expanded=initial_tree_root_expanded, initial_column=initial_column,
            table_provider_domain=provider_domain if kind == "table" else None,
            composer_provider_flag=composer_flag,
            table_pattern_domain=table_pattern_domain, value_table_provider_flag=provider_flag,
            tab_order=tab_order, enabled=enabled, read_only=read_only,
            available_fields=available_fields,
            choices=_select_choices(item["choices"], metadata_root, path + ".choices") if "choices" in item else None,
            hierarchical_view=hierarchical_view, choice_mode=choice_mode,
            reorder_rows=reorder_rows,
            picture=picture,
            picture_position=position_code,
            visible=visible,
            hyperlink=hyperlink,
            edit_mode=edit_mode, dialog_edit_command=dialog_edit_command,
            tree_links=tree_links,
            catalog_tree=catalog_tree,
            chart_list_provider=chart_list_provider, catalog_list_provider_format=catalog_list_provider_format,
            change_row_composition=change_row_composition,
            show_header=show_header,
            tooltip=tooltip,
            owner_filter=owner_filter,
        )
    if kind == "tableField":
        document = read_document(item["document"], source_dir, path + ".document") if "document" in item else None
        events = _events(item.get("events", {}), SUPPORTED_EVENTS[kind], path + ".events", handlers)
        children = tuple(_sheet_control(child, resolver, handlers, names, f"{path}.controls[{i}]",
                                        metadata_root, source_dir, i)
                         for i, child in enumerate(_array(item.get("controls", []), path + ".controls")))
        runtime_names: set[str] = set()
        for index, child in enumerate(children):
            _name(child.control.name, f"{path}.controls[{index}].name", runtime_names)
        return Control(name, kind, rect, key=key, anchors=anchors, tab_order=tab_order, enabled=enabled, read_only=read_only,
                       document=document, sheet_controls=children, events=events, visible=visible)
    if kind == "separator":
        orientation = item.get("orientation", "auto")
        if not isinstance(orientation, str) or orientation not in SEPARATOR_ORIENTATION:
            raise ValueError(f"{path}.orientation: expected auto, vertical or horizontal")
        return Control(name, kind, rect, key=key, anchors=anchors, tab_order=tab_order, enabled=enabled, orientation=orientation,
                       visible=visible)
    if kind in WIDGETS:
        title = _caption(item.get("title", ""), path + ".title")
        events = _events(item["events"], SUPPORTED_EVENTS[kind], path + ".events", handlers) if "events" in item else ()
        border_color = _color(item["borderColor"], path + ".borderColor") if "borderColor" in item else None
        html_frame = _html_frame(item["frame"], path + ".frame") if "frame" in item else None
        html_mode = item.get("htmlMode", "edit")
        if html_mode not in ("view", "edit"):
            raise ValueError(f"{path}.htmlMode: expected view or edit")
        html_tail_token = item.get("htmlTailToken", "0")
        if html_tail_token not in ("0", "1"):
            raise ValueError(f"{path}.htmlTailToken: expected the string 0 or 1")
        action = None
        if "standardAction" in item:
            if any(event == "onClick" for event, _ in events):
                raise ValueError(f"{path}: standardAction conflicts with events.onClick")
            action = standard_action(item["standardAction"], path + ".standardAction")
        button_commands: tuple[Command, ...] = ()
        if "commands" in item:
            button_path = path + ".commands"
            if events or action is not None:
                raise ValueError(f"{button_path}: conflicts with events.onClick or standardAction")
            button_commands = _commands(item["commands"], handlers, button_path, source_dir, metadata_root)
            if not button_commands or any(
                command.kind != "separator" and not isinstance(command.action, str) for command in button_commands
            ):
                raise ValueError(f"{button_path}: expected a nonempty menu of BSL actions and separators")
        return Control(name, kind, rect, key=key, title=title, anchors=anchors, tab_order=tab_order, enabled=enabled,
                       events=events, standard_action=action, commands=button_commands, read_only=read_only, picture=picture,
                       border_color=border_color, visible=visible, image_size_mode=_image_size_mode(item, "imageSizeMode", path),
                       transparent_background=_optional_boolean(item, "transparentBackground", path) is True,
                       image_tab_stop=_optional_boolean(item, "tabStop", path) is not False,
                       html_frame=html_frame, html_view=html_mode == "view",
                       html_tail_token=html_tail_token, hyperlink=hyperlink)
    if kind in {"label", "group"}:
        title = _blank_control_caption(item["title"], path + ".title")
        events = _events(item["events"], SUPPORTED_EVENTS[kind], path + ".events", handlers) if "events" in item else ()
        return Control(name, kind, rect, key=key, title=title, anchors=anchors,
                       tab_order=tab_order, enabled=enabled, font=font, picture=picture,
                       picture_position=position_code, events=events, hyperlink=hyperlink, visible=visible,
                       tooltip=tooltip)
    if kind == "panel":
        panel_size = (right - left, bottom - top) if rect is not None else None
        pages = _pages(item["pages"], resolver, handlers, names, path + ".pages", metadata_root, source_dir,
                       in_sheet=in_sheet, container_size=panel_size, native_transfer=native_transfer)
        events = _events(item["events"], SUPPORTED_EVENTS[kind], path + ".events", handlers) if "events" in item else ()
        background_picture = (
            read_picture(item["backgroundPicture"], source_dir, metadata_root, path + ".backgroundPicture")
            if "backgroundPicture" in item else None
        )
        background_color = (
            _color(item["backgroundColor"], path + ".backgroundColor") if "backgroundColor" in item else None
        )
        background_size = (
            _image_size_mode(item, "backgroundPictureSizeMode", path) if "backgroundPictureSizeMode" in item else None
        )
        return Control(name, kind, rect, key=key, pages=pages, anchors=anchors, tab_order=tab_order,
                       enabled=enabled, tab_display=_tab_display(item, path), events=events, visible=visible,
                       auto_tab_order=_optional_boolean(item, "autoTabOrder", path),
                       picture=background_picture, background_color=background_color,
                       background_picture_size_mode=background_size)
    auto_fill = item.get("autoFill", False)
    if type(auto_fill) is not bool:
        raise ValueError(f"{path}.autoFill: expected a boolean")
    explicit_menu = None
    commands: tuple[Command, ...]
    if "explicitMenu" in item:
        if "commands" in item:
            raise ValueError(f"{path}: explicitMenu conflicts with commands")
        if item.get("leadingCommands", 0):
            raise ValueError(f"{path}.explicitMenu: cannot combine with leadingCommands")
        explicit_menu = parse_explicit_menu(item["explicitMenu"], path + ".explicitMenu", auto_fill=auto_fill)
        commands = ()
    else:
        commands = _commands(item["commands"], handlers, path + ".commands", source_dir, metadata_root,
                             auto_fill=auto_fill, allow_platform_fill=not auto_fill)
    if sum(command.auto_menu is not None for command in commands) > 1:
        raise ValueError(f"{path}.commands: the automatic actions menu can only be extended once")
    leading_commands = item.get("leadingCommands", 0)
    if type(leading_commands) is not int or not 0 <= leading_commands <= len(commands):
        raise ValueError(f"{path}.leadingCommands: expected an integer from 0 to the number of commands")
    if leading_commands and not auto_fill:
        raise ValueError(f"{path}.leadingCommands: requires an automatically filled command panel")
    source = _action_source(item.get("actionSource", "form"), path + ".actionSource")
    if any(command.auto_menu == "goTo" for command in commands) and (source != 0 or leading_commands):
        raise ValueError(f"{path}.commands: goTo requires actionSource=form and leadingCommands=0")
    alignment = item.get("buttonAlignment", "right")
    if not isinstance(alignment, str) or alignment not in _BUTTON_ALIGNMENT:
        raise ValueError(f"{path}.buttonAlignment: expected left, center or right")
    frame_flags = item.get("buttonFrameFlags", 7)
    if type(frame_flags) is not int or frame_flags not in (4, 5, 6, 7):
        raise ValueError(f"{path}.buttonFrameFlags: expected 4, 5, 6 or 7")
    secondary = item.get("secondary", False)
    if type(secondary) is not bool:
        raise ValueError(f"{path}.secondary: expected true or false")
    return Control(name, kind, rect, key=key, commands=commands, explicit_menu=explicit_menu,
                   anchors=anchors, tab_order=tab_order, enabled=enabled,
                   auto_fill=auto_fill, leading_commands=leading_commands, action_source=source,
                   button_alignment=_BUTTON_ALIGNMENT[alignment],
                   button_frame_flags=frame_flags, secondary=secondary, visible=visible)


def load_description(
    source: Path, metadata_root: MetadataRoot = None, *, native_controls: Mapping[int, str] | None = None,
) -> Description:
    """Read and validate the description and its local BSL module before building."""
    raw = json.loads(source.read_text(encoding="utf-8-sig"))
    if native_controls is not None:
        raw = resolve_action_sources(raw, native_controls)
    document = _object(
        raw,
        {"version", "title", "size", "attributes", "pages", "module"},
        "description",
        optional=frozenset({"owner", "mainAttribute", "mainObjectCreation", "mainObjectCreationOnContextError",
                            "events", "tabDisplay",
                            "choiceMode", "autoNumbering", "initialFocus", "allowDocking", "resizable",
                            "windowLocation", "formName", "layoutDiagnostics", "autoTabOrder",
                            "initialListOrder", "nativeControlIds"}),
    )
    if type(document["version"]) is not int or document["version"] != 1:
        raise ValueError("description.version: expected schema version 1")
    form_name = _name(document.get("formName", DEFAULT_FORM_NAME), "description.formName")
    title = _caption(document["title"], "description.title")
    width, height = _coordinates(document["size"], 2, "description.size")
    if not width or not height:
        raise ValueError("description.size: width and height must be positive")
    resizable = document.get("resizable", True)
    if type(resizable) is not bool:
        raise ValueError("description.resizable: expected true or false")
    diagnostics = document.get("layoutDiagnostics", "off")
    if diagnostics not in ("off", "warn") or type(diagnostics) is not str:
        raise ValueError("description.layoutDiagnostics: expected off or warn")
    location = document.get("windowLocation", "auto")
    if not isinstance(location, str) or location not in _WINDOW_LOCATIONS:
        raise ValueError("description.windowLocation: expected auto or center")
    window_location = _WINDOW_LOCATIONS[location]

    export = MetadataExport(metadata_root) if isinstance(metadata_root, Path) else metadata_root
    attributes: dict[str, Domain] = {}
    owner = document.get("owner")
    seen: set[str] = set()
    for index, attr in enumerate(_array(document["attributes"], "description.attributes")):
        path = f"description.attributes[{index}]"
        attr = _object(attr, {"name", "type"}, path, optional=frozenset({"source"}))
        name = _name(attr["name"], path + ".name", seen)
        domain = parse_domain(attr["type"], export, path + ".type")
        if "source" in attr:
            if owner is None:
                raise ValueError(f"{path}.source: description.owner is required")
            expected = owner_domain(owner, attr["source"], export, path + ".source")
            if set(domain) != set(expected):
                raise ValueError(f"{path}.type: type does not match owner attribute {attr['source']!r}")
        attributes[name] = domain

    filename = _text(document["module"], "description.module")
    if "/" in filename or "\\" in filename or ":" in filename or not filename.endswith(".bsl"):
        raise ValueError("description.module: expected the name of a .bsl file alongside the JSON")
    module = source.with_name(filename).read_text(encoding="utf-8-sig")
    service_attribute = _SERVICE_ATTRIBUTE
    if service_attribute.casefold() in seen:
        # Preserve the source name for BSL and bindings. Give only the EPF
        # service property a fresh name outside the source module's vocabulary.
        occupied = seen | set(re.findall(r"\w+", module.casefold()))
        base = "СлужебныйОбъектEPF"
        service_attribute = base
        suffix = 2
        while service_attribute.casefold() in occupied:
            service_attribute = f"{base}{suffix}"
            suffix += 1
    main_attribute = document.get("mainAttribute", service_attribute)
    if main_attribute is not None:
        main_attribute = _attribute_name(
            main_attribute, (*attributes, service_attribute), "description.mainAttribute", missing="unknown"
        )
    initial_list_order = None
    if "initialListOrder" in document and document["initialListOrder"] is not None:
        order = _object(document["initialListOrder"], {"field"}, "description.initialListOrder",
                        optional=frozenset({"direction"}))
        field = _name(order["field"], "description.initialListOrder.field")
        direction = order.get("direction", "ascending")
        if direction not in {"ascending", "descending"} or type(direction) is not str:
            raise ValueError("description.initialListOrder.direction: expected ascending or descending")
        initial_list_order = (field, direction)
    auto_numbering = document.get("autoNumbering")
    if "autoNumbering" in document:
        if not isinstance(auto_numbering, str) or auto_numbering not in {"auto", "disabled"}:
            raise ValueError("description.autoNumbering: expected auto or disabled")
        main_domain = attributes.get(main_attribute, ()) if main_attribute is not None else ()
        if len(main_domain) != 1 or main_domain[0].reference.partition(".")[0] not in _AUTO_NUMBERING_OBJECTS:
            raise ValueError("description.autoNumbering: requires a supported object as the main attribute")
    main_object_creation = document.get("mainObjectCreation")
    if main_object_creation is not None:
        prefixes = {
            "document": "DocumentObject.",
            "catalogElement": "CatalogObject.",
            "catalogGroup": "CatalogObject.",
            "task": "TaskObject.",
            "exchangePlanNode": "ExchangePlanObject.",
        }
        if not isinstance(main_object_creation, str) or main_object_creation not in prefixes:
            raise ValueError(f"description.mainObjectCreation: expected one of {', '.join(prefixes)}")
        primary_domain = attributes.get(main_attribute) if main_attribute is not None else None
        prefix = prefixes[main_object_creation]
        if (primary_domain is None or len(primary_domain) != 1 or primary_domain[0].kind != "reference"
                or not primary_domain[0].reference.startswith(prefix)
                or not primary_domain[0].reference.removeprefix(prefix).isidentifier()):
            raise ValueError("description.mainObjectCreation: mainAttribute must have the matching object type")
    create_on_context_error = _optional_boolean(document, "mainObjectCreationOnContextError", "description")
    if create_on_context_error and main_object_creation != "catalogElement":
        raise ValueError("description.mainObjectCreationOnContextError: requires mainObjectCreation catalogElement")
    # A native form may retain an action whose handler is absent from its module.
    events = _events(document.get("events", {}), frozenset(FORM_EVENT_CODES), "description.events")
    handlers = {match.group(1).casefold() for match in _PROCEDURE.finditer(module)}
    resolver = BindingResolver(attributes, export, document["pages"])
    pages = _pages(document["pages"], resolver, handlers, set(), "description.pages", export, source.parent,
                   container_size=(width, height), native_transfer="nativeControlIds" in document)
    if diagnostics == "warn" and resizable:
        for page_index, page in enumerate(pages):
            for control_index, control in enumerate(page.controls):
                if control.kind in {"field", "table"} and not control.anchors:
                    warnings.warn(
                        f"description.pages[{page_index}].controls[{control_index}]: resizable form; "
                        "control keeps its rect size without stretch or anchors",
                        UserWarning, stacklevel=2,
                    )
    controls = {control.identifier.casefold(): control for control in walk_controls(
        control for page in pages for control in page.controls
    )}
    native_control_ids = (
        _native_control_ids(document["nativeControlIds"], controls) if "nativeControlIds" in document else {}
    )
    initial_focus = None
    if "initialFocus" in document:
        name = _name(document["initialFocus"], "description.initialFocus")
        target = controls.get(name.casefold())
        if target is None:
            raise ValueError("description.initialFocus: expected a declared control")
        initial_focus = target.identifier
    native_names = Counter(control.name.casefold() for control in controls.values())
    linked_chart_trees = {
        link.control.casefold()
        for control in controls.values()
        if table_provider_family(control.table_provider_domain or ()) == "ChartOfCharacteristicTypesList"
        for link in control.tree_links
        if link.control is not None
    }
    for control in controls.values():
        if control.chart_list_provider is not None and control.attribute != main_attribute:
            raise ValueError(f"{control.name}.chartListProvider: requires the main attribute")
        if (control.initial_tree_root_expanded is not None
                and control.identifier.casefold() not in linked_chart_trees):
            raise ValueError(f"{control.name}.initialTreeRootExpanded: requires a linked characteristic-plan list")
        if native_names[control.name.casefold()] > 1:
            if control.owner_filter:
                raise ValueError(f"{control.identifier}.ownerFilter: expected a unique native control name")
            if control.choice_mode is not None:
                raise ValueError(f"{control.identifier}.choiceMode: expected a unique native control name")
        if control.owner_filter:
            owner_name = _attribute_name(
                control.owner_filter, attributes, f"{control.name}.ownerFilter", missing="unknown"
            )
            domain = attributes[owner_name]
            if len(domain) != 1 or domain[0].reference.partition(".")[0] not in {
                "CatalogObject", "ChartOfCharacteristicTypesObject",
            }:
                raise ValueError(f"{control.name}.ownerFilter: expected a catalog or characteristic plan object")
        action_source = control.action_source
        if isinstance(action_source, str):
            target = controls.get(action_source.casefold())
            if target is None or target.kind not in {"table", "fieldHtml"}:
                raise ValueError(f"{control.name}.actionSource: expected a named table or HTML field")
            menu = control.explicit_menu
            if target.kind == "fieldHtml" and menu is not None and menu.auto_mode is not None and menu.section[4] != "0":
                raise ValueError(f"{control.name}.actionSource: HTML source requires an empty explicit auto menu")
        if control.explicit_menu is not None:
            for _, target_name in control.explicit_menu.target_links:
                target = controls.get(target_name.casefold())
                if target is None or target.kind != "table":
                    raise ValueError(f"{control.name}.explicitMenu: standard-action target must name a table")
        for link in control.tree_links:
            if link.control is None:
                continue
            target = controls.get(link.control.casefold())
            if target is None or target.kind != "table":
                raise ValueError(f"{control.name}.treeLink.control: expected a named table")
            if target is control and link.selector is not None:
                raise ValueError(f"{control.name}.treeLink.control: selector requires another named table")
            if table_provider_family(control.table_provider_domain or ()) == "ChartOfCharacteristicTypesList" and (
                table_provider_family(target.table_provider_domain or ()) != "ChartOfCharacteristicTypesList"
                or target.catalog_tree is not True
                or target.table_provider_domain != control.table_provider_domain
            ):
                raise ValueError(f"{control.name}.treeLink.control: expected a tree bound to the same characteristic-plan list")
    allow_docking = document.get("allowDocking", False)
    if type(allow_docking) is not bool:
        raise ValueError("description.allowDocking: expected a boolean")
    return Description(title, width, height, attributes, pages, module, main_attribute, service_attribute, events,
                       tab_display=_tab_display(document, "description"),
                       choice_mode=_optional_boolean(document, "choiceMode", "description"),
                       auto_numbering=auto_numbering, initial_focus=initial_focus,
                       main_object_creation=main_object_creation, allow_docking=allow_docking,
                       resizable=resizable, window_location=window_location, form_name=form_name,
                       auto_tab_order=_optional_boolean(document, "autoTabOrder", "description"),
                       initial_list_order=initial_list_order,
                       initial_list_order_explicit="initialListOrder" in document,
                       main_object_creation_on_context_error=create_on_context_error is True,
                       native_control_ids=native_control_ids)
