from marrow import render, schema, sketch


def test_model_can_only_pick_doodles_that_exist():
    items = schema.DIGEST["properties"]["picture"]["properties"]["items"]["items"]
    assert set(items["properties"]["doodle"]["enum"]) == {*sketch.DOODLES, ""}


def test_old_digests_without_doodles_still_draw(draft):
    assert 'class="ink doodle"' not in render.picture(draft["picture"])


def test_made_up_doodle_is_skipped(draft):
    draft["picture"]["items"][0]["doodle"] = "<img src=x>"
    assert "<img" not in render.picture(draft["picture"])


def test_doodle_is_drawn(draft):
    draft["picture"]["items"][0]["doodle"] = "clock"
    assert 'class="ink doodle"' in render.picture(draft["picture"])
