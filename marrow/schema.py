"""The shape of a digest. The model fills this in; the code checks and draws it."""


from .sketch import DOODLES


def _text(about: str) -> dict:
    return {"type": "string", "description": about}


def _obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _list(item: dict, about: str, low: int, high: int) -> dict:
    return {"type": "array", "items": item, "description": about, "minItems": low, "maxItems": high}


VERDICTS = {
    "skip": "Skip it",
    "enough": "This digest is enough",
    "read": "Read the original",
}
# A paper told as a five-panel strip: (key, heading, what to write)
PANELS = (
    ("puzzle", "The puzzle", "What nobody could do or didn't know, through one concrete situation"),
    ("idea", "The idea", "The one new idea, as something you could picture"),
    ("test", "The test", "How they checked it, and against what"),
    ("result", "What happened", "The main result, with its number if there is one"),
    ("catch", "The catch", "The biggest thing they didn't show or that could go wrong"),
)
PICTURES = ("steps", "loop", "timeline", "bars", "versus", "layers")

DIGEST = _obj(
    headline=_text("The finding in plain words, under 80 characters. Not the article's own title."),
    gist=_text("Two sentences a smart friend outside the field would follow."),
    gist_mark=_text("The 3 to 8 words of the gist to highlight, copied exactly from it"),
    claim=_text("What the author wants you to believe or do after reading. One or two sentences."),
    stake=_text("Who the author is and what they gain if you agree. Say 'Not clear from the text' if unknown."),
    verdict=_obj(
        call={"type": "string", "enum": list(VERDICTS)},
        why=_text("One sentence. Name who should still read it, if anyone."),
        sections=_list(_text("Name of a section worth reading in full"), "Only for 'read' or a research paper; else empty", 0, 4),
    ),
    points=_list(
        _obj(
            point=_text("One idea as a full plain sentence, under 110 characters"),
            mark=_text("The 2 to 7 words of 'point' to highlight, copied exactly from it"),
            detail=_text("One or two sentences: the evidence, number or example behind it"),
            quote=_text("A passage copied character for character from the article that backs this point, 8 to 40 words"),
            strength={
                "type": "string",
                "enum": ["shown", "argued", "asserted"],
                "description": "shown = data or a demonstration; argued = reasoning only; asserted = no support given",
            },
        ),
        "The ideas that matter, most important first",
        2,
        6,
    ),
    picture=_obj(
        kind={"type": "string", "enum": list(PICTURES)},
        title=_text("What the picture shows, as a statement, under 80 characters"),
        items=_list(
            _obj(
                label=_text("One to five words"),
                note=_text("Under 90 characters"),
                value={"type": ["number", "null"], "description": "bars only: a number stated in the article"},
                key={"type": "boolean", "description": "True for the one or two items that matter most, else false"},
                doodle={
                    "type": "string",
                    "enum": [*DOODLES, ""],
                    "description": "Small drawing that fits this item. Vary them. Empty if none fits",
                },
                side={"type": "string", "enum": ["a", "b", ""], "description": "versus only: which column"},
            ),
            "Items in order",
            2,
            8,
        ),
        unit=_text("bars only: the unit, such as % or $ billion; else empty"),
        sides=_list(_text("Column name"), "versus only: names of column a and b; else empty", 0, 2),
    ),
    doubts=_list(_text("A weak spot, missing evidence or a fair counter-argument"), "What to be careful about", 1, 4),
    use=_list(_text("A concrete thing the reader can do or watch for"), "Empty if the article gives nothing usable", 0, 3),
    jargon=_list(
        _obj(term=_text("Term as the article writes it"), plain=_text("Everyday meaning, under 160 characters")),
        "Terms a newcomer would trip on",
        0,
        8,
    ),
    recall=_list(
        _obj(question=_text("Tests understanding, not trivia"), answer=_text("One or two sentences")),
        "Questions to answer from memory later",
        2,
        3,
    ),
    connections=_list(
        _obj(
            id=_text("Id copied from the earlier digests list"),
            relation={"type": "string", "enum": ["agrees", "disagrees", "builds on"]},
            note=_text("What is the same, different or new, in one sentence"),
        ),
        "Only real links to the reader's earlier digests; usually empty",
        0,
        3,
    ),
    topic=_text("One or two words, such as AI agents, Markets, Health"),
)

_PANEL = {
    "doodle": {"type": "string", "enum": list(DOODLES), "description": "Drawing for this panel. Use a different one in each"},
}
PAPER = _obj(
    **DIGEST["properties"],
    paper=_obj(
        story=_obj(**{key: _obj(text=_text(f"{about}. Under 130 characters"), **_PANEL) for key, _, about in PANELS}),
        like=_text("'Like ...': an everyday comparison for the idea, from home, school, food, sport or travel. One or two sentences"),
        unlike=_text("Where that comparison stops being true, in one sentence"),
        guess=_obj(
            question=_text("A question about a surprising result, that a newcomer can guess at. The headline and gist must not give it away"),
            options=_list(_text("A short, believable answer"), "Three different answers, only one right", 3, 3),
            answer={"type": "integer", "enum": [0, 1, 2], "description": "Position of the right option, from 0. Vary it"},
            why=_text("Why that is the answer, in one or two sentences. Do not repeat the answer itself"),
        ),
    ),
)
