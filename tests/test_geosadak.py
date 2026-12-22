"""GeoSadak Open Data items: the form token, file names and queue items (no network)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import family  # noqa: E402
import release  # noqa: E402


def test_form_token_is_read_and_unescaped():
    page = '<form><input name="__RequestVerificationToken" type="hidden" value="CfDJ8a&amp;b" /></form>'
    assert release.form_token(page) == "CfDJ8a&b"
    assert release.form_token("<form></form>") is None
    # the GeoSadak page has the name in a commented-out script line before the form
    js = "//var token = $('input[name=\"__RequestVerificationToken\"]', form).val();\n var x = 'value=\"1\"';"
    assert release.form_token(js + page) == "CfDJ8a&b"


def test_file_names_match_the_server():
    assert family.geosadak_file("Road(DRRP)", "Bihar") == "Road_DRRP_Bihar.zip"
    assert family.geosadak_file("Proposal PM-JANMAN", "Assam") == "Proposal_PM-JANMAN_Assam.zip"


def test_one_item_per_state_and_layer_plus_the_master_files():
    p = next(x for x in family.PROJECTS if x["name"] == "road-maps-geosadak")
    keys = [i["key"] for i in p["items"]]
    assert len(keys) == len(set(keys)) == 29 * 8 + 3
    form = [i["payload"] for i in p["items"] if i["payload"].get("form")]
    assert len(form) == 232 and all(f["magic"] == "PK" and f["url"].endswith("/OpenData/DownloadShapefile") for f in form)
    assert {"states": "Bihar", "layers": "Road(DRRP)"} in [f["form"] for f in form]
    assert p["proxy"] == "IN" and p["probe"] in [x["name"] for x in family.PROBES]
