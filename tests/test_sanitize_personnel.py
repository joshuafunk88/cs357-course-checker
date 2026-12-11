import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from sanitize import safe_title, PLACEHOLDER


def test_personnel_word_in_main_title_is_withheld():
    text, changed = safe_title("Marine Biology on sabbatical")
    assert text == PLACEHOLDER and changed


def test_ordinary_title_passes_unchanged():
    text, changed = safe_title("Marine Biology")
    assert text == "Marine Biology" and not changed
