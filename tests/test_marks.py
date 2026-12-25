from marrow import check, phone, render


def test_mark_must_be_in_the_sentence(draft, text):
    draft["gist_mark"] = "saves time"
    draft["points"][0]["mark"] = "not in there"
    draft["points"][1]["mark"] = draft["points"][1]["point"]  # whole sentence: highlights nothing
    done = check.stamp(draft, text)
    assert (done["gist_mark"], [p["mark"] for p in done["points"]]) == ("saves time", ["", ""])


def test_highlight_is_escaped():
    assert render.marked("a <b> c", "<b>") == "a <mark>&lt;b&gt;</mark> c"


def test_older_digests_have_no_highlight():
    assert render.marked("plain", None) == render.marked("plain", "") == "plain"


def test_phone_uses_bold():
    assert phone.md_marked("it saves time, often", "saves time") == "it **saves time**, often"


def test_at_most_two_items_get_colour(draft, text):
    draft["picture"]["items"] = [dict(draft["picture"]["items"][0], key=True) for _ in range(4)]
    done = check.stamp(draft, text)
    assert [i["key"] for i in done["picture"]["items"]] == [True, True, False, False]
    assert render.picture(done["picture"]).count("box key") == 2
