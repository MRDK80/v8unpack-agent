"""Prepare private UT declaration copies with source-confirmed tab traversal flags."""

import argparse
import json
import shutil
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from v8unpack.container_reader import detect_format
from v8unpack.json_container_decoder import JsonContainerDecoder
from v8unpack.MetaDataObject.Form.FormElements27.FormElement import FormItemTypes
from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel

from examples.ordinary_form_generator.native_locales import serialized_text

PANEL = FormItemTypes.Panel.value
SHEET = FormItemTypes.TableField.value


def designer_root(path):
    with path.open('rb') as stream:
        container = detect_format(stream, 0)
        container.read(stream)
        form_text = b''.join(container.files['form'].data).decode('utf-8-sig')
    layout, = JsonContainerDecoder(src_dir=str(path.parent), file_name='form').decode_file(
        StringIO(form_text, newline=''),
    )
    return layout[1][2]


def native_panels(raw, route=()):
    kind = raw[0].lower()
    if kind == PANEL:
        style = raw[2 if route else 1][1]
        offset = Panel.pages_offset(style)
        page_records = style[offset]
        pages = [serialized_text(page[6]) for page in page_records[2:2 + int(page_records[1])]]
        yield route, pages, style[offset + 2]
    elif kind != SHEET:
        return

    # Sheet fields own inline controls directly. Panel children carry a page index.
    children = raw[-1]
    for child in children[1:1 + int(children[0])]:
        if child[0].lower() not in (PANEL, SHEET):
            continue
        name = serialized_text(child[-2][1])
        if kind == PANEL:
            index = int(child[-3][-5])
            if not 0 <= index < len(pages):
                raise ValueError(f'{route}: invalid child page index {index}')
            yield from native_panels(child, (*route, pages[index], name))
        else:
            yield from native_panels(child, (*route, name))


def declared_panels(document, route=()):
    if not route or document.get('kind') == 'panel':
        yield route, document
    for page in document.get('pages', []):
        for child in page['controls']:
            yield from declared_panels(child, (*route, page['name'], child['name']))
    for child in document.get('controls', []):
        yield from declared_panels(child, (*route, child['name']))


def affected_panels(details):
    for name, page, native, _, generated, *_ in details:
        if native == 'Нет' and any(line.split('|')[3] == 'Да' for line in generated):
            yield name, page


def transfer(designer, document, affected):
    native = list(native_panels(designer))
    declared = list(declared_panels(document))
    paths = []
    for name, page in affected:
        candidates = [
            (route, flag) for route, pages, flag in native
            if (route[-1] if route else '<root>') == name and (not page or page in pages)
        ]
        if len(candidates) != 1:
            raise ValueError(f'{name} / {page}: expected one native panel, found {len(candidates)}')
        route, flag = candidates[0]
        targets = [target for path, target in declared if path == route]
        if flag != '0' or len(targets) != 1:
            raise ValueError(f'{route}: expected native flag 0 and one declaration panel')
        target = targets[0]
        if target.get('autoTabOrder', False) is not False:
            raise ValueError(f'{route}: the declaration already specifies a conflicting value')
        target['autoTabOrder'] = False
        paths.append(route)
    return paths


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def prepare(args, staging):
    inputs = json.loads(args.inputs.read_bytes())
    observations = json.loads(args.properties.read_bytes())['PANEL']
    forms = {}
    changes = {}
    for row in observations:
        affected = list(affected_panels(row['details']))
        if not affected:
            continue
        uid = str(UUID(row['uid']))
        form = inputs['forms'][uid]
        if form['form'] != row['form']:
            raise ValueError(f'{uid}: inconsistent form paths')
        source = Path(form['source'])
        document = json.loads(source.read_bytes())
        binary = args.export / Path(form['form']).with_suffix('') / 'Ext/Form.bin'
        changes[uid] = transfer(designer_root(binary), document, affected)
        folder = staging / uid
        folder.mkdir()
        for item in source.parent.iterdir():
            if item.is_file() and item != source:
                shutil.copyfile(item, folder / item.name)
        output = folder / source.name
        write_json(output, document)
        forms[uid] = {**form, 'source': str(args.output.resolve() / uid / source.name)}
    write_json(staging / 'inputs.json', {**inputs, 'forms': forms})
    write_json(staging / 'changes.json', changes)
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path, help='UT corpus input manifest')
    parser.add_argument('properties', type=Path, help='client comparison PANEL report')
    parser.add_argument('export', type=Path, help='Designer binary export folder')
    parser.add_argument('output', type=Path, help='new private output folder')
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error(f'output folder already exists: {args.output}')
    with TemporaryDirectory(dir=args.output.parent) as temp:
        staging = Path(temp) / 'declarations'
        staging.mkdir(mode=0o700)
        changes = prepare(args, staging)
        staging.rename(args.output)
    print(f'{len(changes)} forms, {sum(map(len, changes.values()))} panels')


if __name__ == '__main__':
    main()
