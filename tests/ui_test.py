"""Headless UI test: loads every page of the Streamlit app and fails on any exception.
Run:  python tests/ui_test.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest  # noqa: E402

at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
assert not at.exception, at.exception
pages = list(at.radio[0].options)
for p in pages:
    at.radio[0].set_value(p).run()
    assert not at.exception, (p, at.exception)
    print("PASS page:", p)
at.session_state["docs"] = {"sample.txt": dict(text=(ROOT / "sample_input/sample_notes.txt").read_text(), size=5000, type="TXT", status="Processed", chars=5000)}
at.session_state["active_doc"] = "sample.txt"
for p in pages[1:5]:
    at.radio[0].set_value(p).run()
    assert not at.exception, (p, at.exception)
    print("PASS page with document:", p)
print("UI TEST PASSED")
