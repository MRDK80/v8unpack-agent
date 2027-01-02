"""Check explicit menu links reconstructed from native namespace and number pairs."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

DEFAULT = 'b78f2e80-ec68-11d4-9dcf-0050bae2bc79'
OTHER = '875faa24-ba4b-4731-9f11-7a7cea99ef16'


def _section(tmp_path, commands, *, auto_fill=False):
    source = tmp_path / 'description.json'
    source.write_text(json.dumps({
        'version': 1, 'title': 'Menus', 'size': [280, 100], 'module': 'module.bsl',
        'attributes': [], 'pages': [{'name': 'Main', 'title': '', 'controls': [
            {'kind': 'commandPanel', 'name': 'Bar', 'rect': [4, 4, 260, 34],
             'autoFill': auto_fill, 'commands': commands},
        ]}],
    }), encoding='utf-8')
    (tmp_path / 'module.bsl').write_text('Процедура Follow(Кнопка)\nКонецПроцедуры\n', encoding='utf-8')
    artifact = generate(source, tmp_path / 'out')
    form = artifact.parent / 'repeat/Form/MainForm/Form.elem.json'
    return json.loads(form.read_bytes())['data']['Main/Bar']['raw'][2][1][7]


def test_different_namespace_can_reuse_root_number_and_keep_child_links(tmp_path):
    section = _section(tmp_path, [
        {'kind': 'submenu', 'name': 'External', 'title': 'External',
         'menuNamespace': OTHER, 'menuId': 4, 'commands': [
             {'name': 'Follow', 'title': 'Follow', 'handler': 'Follow'},
             {'kind': 'submenu', 'name': 'Nested', 'title': 'Nested', 'menuId': 6,
              'commands': []},
         ]},
        {'kind': 'submenu', 'name': 'Second', 'title': 'Second',
         'menuNamespace': OTHER, 'menuId': 6, 'commands': []},
    ])
    root, external, nested, second = section[-4:]
    assert [menu[1:3] for menu in (root, external, nested, second)] == [
        [DEFAULT, '4'], [OTHER, '4'], [DEFAULT, '6'], [OTHER, '6'],
    ]
    assert section[5][4][1:4] == [OTHER, '4', ['1', '99', DEFAULT, '4', '1']]
    assert section[7][4][1:4] == [DEFAULT, '6', ['1', '99', OTHER, '4', '1']]
    assert external[6][1] == '"Follow"'


def test_two_parents_share_one_menu_definition_with_identical_children(tmp_path):
    shared = {'menuNamespace': OTHER, 'menuId': 16, 'commands': [
        {'name': 'Run', 'title': 'Run', 'handler': 'Follow'},
    ]}
    section = _section(tmp_path, [
        {'kind': 'submenu', 'name': 'Direct', 'title': 'Direct', **shared},
        {'kind': 'submenu', 'name': 'Parent', 'title': 'Parent', 'menuId': 55,
         'commands': [{'kind': 'submenu', 'name': 'Nested', 'title': 'Nested', **shared}]},
    ])
    assert section[4] == '4'
    assert [menu[1:3] for menu in section[-3:]] == [[DEFAULT, '4'], [OTHER, '16'], [DEFAULT, '55']]
    assert section[5][4][1:4] == [OTHER, '16', ['1', '99', DEFAULT, '4', '1']]
    assert section[8][4][1:4] == [OTHER, '16', ['1', '99', DEFAULT, '55', '1']]


def test_conflicting_shared_menu_contents_are_rejected(tmp_path):
    with pytest.raises(ValueError, match='conflicting contents for the same submenu'):
        _section(tmp_path, [
            {'kind': 'submenu', 'name': 'First', 'title': 'First', 'menuId': 55, 'commands': []},
            {'kind': 'submenu', 'name': 'Second', 'title': 'Second', 'menuId': 55,
             'commands': [{'name': 'Run', 'title': 'Run', 'handler': 'Follow'}]},
        ])


@pytest.mark.parametrize(('extra', 'auto_fill'), [
    ({'menuNamespace': OTHER}, False),
    ({'menuNamespace': 'invalid', 'menuId': 5}, False),
    ({'menuId': True}, False),
    ({'menuId': 4}, False),
    ({'menuId': 55}, True),
    ({'menuId': 2**31}, False),
])
def test_invalid_or_reserved_menu_reference_is_rejected(tmp_path, extra, auto_fill):
    with pytest.raises(ValueError, match=r'\.(?:menuId|menuNamespace):'):
        _section(tmp_path, [
            {'kind': 'submenu', 'name': 'Menu', 'title': 'Menu', 'commands': [], **extra},
        ], auto_fill=auto_fill)
