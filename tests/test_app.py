"""The Streamlit app runs every tab without errors."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_app_runs_without_errors():
    at = AppTest.from_file(str(APP)).run(timeout=60)
    assert not at.exception
    assert len(at.tabs) == 5


def test_moving_a_slider_reruns_cleanly():
    at = AppTest.from_file(str(APP)).run(timeout=60)
    at.slider(key="w_reply").set_value(2.5).run(timeout=60)
    assert not at.exception
