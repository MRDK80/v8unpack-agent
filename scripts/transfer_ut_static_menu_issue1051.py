"""Build the #1051 declaration overlay from an audited native menu comparison.

The input manifest identifies the existing declarations. The audit is keyed by
form UUID and records matching and missing menu items using declaration positions.
Use the resulting manifest for the local build and client checks.
"""
import json
import shutil
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

DEFAULT_NAMESPACE = 'b78f2e80-ec68-11d4-9dcf-0050bae2bc79'
DISPLAY = ('auto', 'text', 'image', 'textAndImage')


def read(path):
    return json.loads(path.read_bytes())


def decode(value):
    if not isinstance(value, str) or not value.startswith('"') or not value.endswith('"'):
        raise ValueError(f'expected a quoted native string: {value!r}')
    return value[1:-1].replace('""', '"')


def localized(wire):
    if wire[0] != '1' or len(wire) != 2 + int(wire[1]):
        raise ValueError(f'invalid native caption: {wire!r}')
    return {decode(key): decode(value) for key, value in wire[2:]} or ''


def declaration_nodes(data):
    for node in data:
        yield node
        for key in ('pages', 'controls'):
            if key in node:
                yield from declaration_nodes(node[key])


def located(command_panel, path):
    node = command_panel
    for index in path:
        node = node['commands'][index]
    return node


def numeric(value):
    if isinstance(value, list):
        return [numeric(item) for item in value]
    return int(value) if value.isdecimal() else value


def bsl_caption(native):
    payload = native['definition_source'][4]
    return localized(payload[2][2])


def match_command(command, native):
    item = native['item_source']
    if command['name'] != decode(item[1]):
        raise ValueError('native item does not match the declaration')
    if command.get('kind') == 'submenu':
        target = native['wire_target']
        if target is not None:
            namespace, number = target
            command['menuId'] = int(number)
            if namespace == DEFAULT_NAMESPACE:
                command.pop('menuNamespace', None)
            else:
                command['menuNamespace'] = namespace
            command['overrideTitle'] = item[5] == '1'
            if fill := native.get('platform_fill'):
                command['platformFill'] = fill
            if int(item[10]):
                command['display'] = DISPLAY[int(item[10])]
    elif 'handler' in command:
        if native['handler'].casefold() != command['handler'].casefold():
            raise ValueError(f"handler mismatch for {command['name']}")
        title = localized(item[4])
        if title != command['title'] and title not in ({'ru': command['title']}, {'#': command['title']}):
            command['title'] = title
        if command.get('overrideTitle', True) != (item[5] == '1'):
            command['overrideTitle'] = item[5] == '1'


def inserted_command(native):
    item = native['item_source']
    source = native['definition_source']
    command = {'name': native['name'], 'title': localized(item[4])}
    if native['role'] == '2':
        return dict(command, kind='separator')
    if native['role'] != '0':
        raise ValueError(f"unsupported missing item kind: {native['role']}")
    command['overrideTitle'] = item[5] == '1'
    if int(item[10]):
        command['display'] = DISPLAY[int(item[10])]
    if handler := native.get('handler'):
        command['handler'] = handler
        command['actionTitle'] = bsl_caption(native)
    else:
        if source[4][0] != '6':
            raise ValueError('unsupported missing native action')
        command['standardAction'] = numeric(source[4])
    return command


def transfer_panel(panel, rows):
    changes = []
    insertions = defaultdict(list)
    for row in rows:
        if row['op'] == 'match':
            command = located(panel, row['path'])
            before = {key: value for key, value in command.items() if key != 'commands'}
            if before != row['declared']:
                raise ValueError(f"declaration has changed at {row['path']}")
            match_command(command, row['native'])
            after = {key: value for key, value in command.items() if key != 'commands'}
            if after != before:
                changes.append({'op': 'update', 'path': row['path'], 'before': before, 'after': after})
            continue
        if row['op'] != 'insert':
            raise ValueError(f"unmatched declaration at {row['parent']}")
        inserted = [inserted_command(entry) for entry in row['native']]
        insertions[tuple(row['parent'])].append((row['position'], inserted))

    # Process descendants first and insert from right to left to retain source positions.
    for path in sorted(insertions, key=len, reverse=True):
        commands = located(panel, path)['commands']
        for start, inserted in sorted(insertions[path], key=lambda item: item[0], reverse=True):
            commands[start:start] = inserted
            changes.append({'op': 'insert', 'path': [*path, start], 'commands': inserted})
    return changes


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def transfer(manifest, audit, output):
    if output.exists():
        raise FileExistsError(output)
    if manifest['forms'].keys() != audit.keys():
        raise ValueError('the manifest and source audit cover different forms')
    output.parent.mkdir(parents=True, exist_ok=True)
    changes = {}
    with TemporaryDirectory(prefix='.menu-transfer-', dir=output.parent) as temp:
        staging = Path(temp) / 'result'
        for uid, case in manifest['forms'].items():
            if str(UUID(uid)) != uid or audit[uid]['form'] != case['form']:
                raise ValueError(f'invalid form identity: {uid}')
            source = Path(case['source'])
            declaration = read(source)
            panel, = [node for node in declaration_nodes(declaration['pages'])
                      if node.get('kind') == 'commandPanel' and node.get('name') == 'ДействияФормы']
            if panel.get('autoFill') is not False:
                raise ValueError(f'{uid}: expected a static command panel')
            changes[uid] = transfer_panel(panel, audit[uid]['rows'])
            destination = staging / 'inputs' / uid
            destination.mkdir(parents=True)
            for path in source.parent.iterdir():
                if path.is_file() and path != source:
                    shutil.copyfile(path, destination / path.name)
            write_json(destination / source.name, declaration)
            case['source'] = str(output / 'inputs' / uid / source.name)
        write_json(staging / 'manifest.json', manifest)
        write_json(staging / 'changes.json', changes)
        staging.rename(output)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('audit', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    transfer(read(args.manifest), read(args.audit), args.output.resolve())


if __name__ == '__main__':
    main()
