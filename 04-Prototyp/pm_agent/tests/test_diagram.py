from xml.etree import ElementTree

from test_lifecycle import design

from pm_agent.diagram import sequence_mermaid, sequence_svg

NS = {"s": "http://www.w3.org/2000/svg"}


def svg_of(d):
    return ElementTree.fromstring(sequence_svg(d.flows[0], d))


def test_the_svg_has_a_column_per_part_and_an_arrow_per_step():
    root = svg_of(design())
    names = [t.text for t in root.findall(".//s:g[@class='participant']/s:text", NS)]
    assert names == ["Studierende", "Web", "Server"]  # in the order they first appear
    arrows = [g[0] for g in root.findall(".//s:g[@class='step']", NS)]
    assert [a.get("class") for a in arrows] == ["call", "call", "reply"]
    labels = [t.text for t in root.findall(".//s:g[@class='step']/s:text", NS)]
    assert labels == ["wählt Raum und Datum", "S1 Buchung anlegen(raum, datum)", "buchung_id"]
    assert root.get("aria-label") == "Sequenzdiagramm A1: Raum buchen"


def test_long_labels_wrap_inside_the_last_column_and_leave_room_for_the_next_step():
    flows = design().model_dump()["flows"]
    steps = flows[0]["steps"]
    label = "Zugangsdaten prüfen und anschließend die gespeicherte Anmeldung bestätigen"
    steps.insert(2, {"sender": "B3", "receiver": "B3", "text": label})
    root = svg_of(design(flows=flows))
    groups = root.findall(".//s:g[@class='step']", NS)
    lines = groups[2].findall("s:text", NS)
    assert len(lines) > 1
    assert " ".join(line.text for line in lines) == label
    for line in lines:
        assert int(line.get("x")) + len(line.text) * 4 <= int(root.get("width"))
    assert int(groups[3][1].get("y")) - int(lines[-1].get("y")) >= 32


def test_a_step_to_itself_is_a_loop():
    flows = design().model_dump()["flows"]
    flows[0]["steps"].append({"sender": "B3", "receiver": "B3", "text": "prüft Belegung"})
    root = svg_of(design(flows=flows))
    assert root.findall(".//s:g[@class='step']", NS)[-1][0].get("class") == "self"


def test_diagram_uses_dark_ink_on_the_white_panel_even_in_dark_mode():
    root = svg_of(design())
    assert root.get("fill") == root.get("stroke") == "#18352d"


def test_long_participant_names_fit_inside_their_boxes():
    components = design().model_dump()["components"]
    components[1]["name"] = "E-Mail-Versand der Hochschule"
    root = svg_of(design(components=components))
    header = root.findall(".//s:g[@class='participant']", NS)[1]
    lines = header.findall("s:text", NS)
    assert len(lines) > 1
    assert " ".join(line.text for line in lines) == components[1]["name"]
    assert int(lines[-1].get("y")) < int(header.find("s:line", NS).get("y1"))


def test_names_with_markup_characters_stay_well_formed():
    components = design().model_dump()["components"]
    components[1]["name"] = 'A<B & "C"'
    root = svg_of(design(components=components))
    assert 'A<B & "C"' in [t.text for t in root.iter("{http://www.w3.org/2000/svg}text")]


def test_the_mermaid_text_uses_safe_aliases_and_the_contract():
    lines = sequence_mermaid(design().flows[0], design()).splitlines()
    assert lines == [
        "sequenceDiagram",
        "  actor p1 as Studierende",
        "  participant p2 as Web",
        "  participant p3 as Server",
        "  p1->>p2: wählt Raum und Datum",
        "  p2->>p3: S1 Buchung anlegen(raum, datum)",
        "  p3-->>p2: buchung_id",
    ]


def test_mermaid_special_characters_are_entities():
    flows = design().model_dump()["flows"]
    flows[0]["steps"][0]["text"] = "Raum #3; dann\nweiter"
    text = sequence_mermaid(design(flows=flows).flows[0], design(flows=flows))
    assert "  p1->>p2: Raum #35;3#59; dann weiter" in text.splitlines()


def test_a_blank_line_in_a_text_cannot_end_the_html_block():
    # The page shows the SVG through st.markdown: a blank line would end the HTML block and
    # the rest would be read as Markdown (links, emphasis) inside the picture.
    flows = design().model_dump()["flows"]
    flows[0]["title"] = "Raum\n\nbuchen"
    flows[0]["steps"][0]["text"] = "erst\n\n[klick](https://x)"
    svg = sequence_svg(design(flows=flows).flows[0], design(flows=flows))
    assert "\n" not in svg
    assert "erst [klick](https://x)" in svg


def test_angle_brackets_are_entities_in_mermaid():
    components = design().model_dump()["components"]
    components[0]["name"] = "Nutzer <b>x</b>"
    text = sequence_mermaid(design().flows[0], design(components=components))
    assert "  actor p1 as Nutzer #60;b#62;x#60;/b#62;" in text.splitlines()
