"""Generate an empty ordinary-form grid bound to a ValueTable form attribute."""

from examples.ordinary_form_hello.contract_containers import position


def add_grid(elements, form, name, prop_name, rectangle):
    fields = elements["data"]
    element_id = 1 + max(
        int(v["id"]) for v in fields.values() if isinstance(v, dict) and "id" in v
    )
    prop_id = next(x["id"] for x in elements["props"] if x["name"] == prop_name)
    layout = form["form"][0][0]
    bindings = layout[2][3]
    bindings.append([str(element_id), ["1", [str(prop_id)]]])
    bindings[0] = str(len(bindings) - 1)
    layout[2][1] = str(max(element_id, int(layout[2][1])))
    color = [3, 4, [0]]

    def system(n):
        return [3, 3, [n]]

    base_font = [6, 3, 0, 1]
    title_font = [6, 2, 0, [-20], 1]
    table_view = [
        10,
        1,
        color,
        color,
        base_font,
        0,
        system(-22),
        color,
        color,
        system(-7),
        system(-21),
        [3, 1, [-18], 0, 0, 0],
        [1, 0],
    ]
    column_view = [
        15,
        117643277,
        color,
        color,
        color,
        color,
        system(-14),
        system(-15),
        system(-13),
        2,
        2,
        0,
        0,
        0,
        0,
        0,
        1,
        1,
        title_font,
        title_font,
        0,
        0,
        1,
        [0],
        0,
        0,
        0,
        0,
    ]
    value_type = ['"Pattern"', ['"#"', "acf6192e-81ca-46ef-93a6-5a6968b78663"]]
    properties = [
        5,
        value_type,
        [table_view, column_view],
        ["342cf854-134c-42bb-8af9-a2103d5d9723", [5, 0, 0, 1]],
        [0],
    ]
    raw = [
        "ea83fe3a-ac3c-4cce-8045-3dddf35b28b1",
        element_id,
        properties,
        position(*rectangle),
        [14, '"' + name + '"', 4294967295, 0, 0, 0],
        [0],
    ]
    (page,) = fields["-pages-"]
    elements["tree"].append({"name": name, "type": "Table", "page": page})
    fields[page + "/" + name] = {
        "id": str(element_id),
        "ver": 27,
        "page": page,
        "prop": prop_name,
        "raw": raw,
    }
