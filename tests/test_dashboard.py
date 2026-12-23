"""Dashboard tests using Streamlit's AppTest harness (no browser needed)."""
from pathlib import Path

import pytest

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app" / "dashboard" / "dashboard.py"


@pytest.fixture(scope="module")
def at():
    app = AppTest.from_file(str(APP), default_timeout=180)
    app.run()
    return app


def test_no_exceptions(at):
    assert len(at.exception) == 0, [e.message for e in at.exception]


def test_navigation_has_all_pages(at):
    assert [r for r in at.radio][0].options == [
        "Overview", "Storage rooms", "Sensors", "Temperature history", "Event monitoring",
        "Alerts & incidents", "Notifications", "System health", "Business KPIs", "Settings",
    ]


def test_every_page_renders_without_exception():
    app = AppTest.from_file(str(APP), default_timeout=180)
    app.run()
    assert len(app.exception) == 0
    for page in ["Storage rooms", "Sensors", "Temperature history", "Event monitoring",
                 "Alerts & incidents", "Notifications", "System health", "Business KPIs", "Settings"]:
        app.radio[0].set_value(page).run()
        assert len(app.exception) == 0, (page, [e.message for e in app.exception])


def test_data_as_of_stamp_present(at):
    html = " ".join(m.value for m in at.markdown)
    assert "DATA AS OF" in html


def test_overview_kpis_present(at):
    html = " ".join(m.value for m in at.markdown)
    assert "Storage rooms" in html
    assert "Confirmed alerts active" in html


def test_dashboard_records_observation(tmp_path):
    """A dashboard render writes latency observation + refresh rows."""
    from app.database import db
    with db.session() as conn:
        before = conn.execute("SELECT COUNT(*) FROM dashboard_refreshes").fetchone()[0]
    app = AppTest.from_file(str(APP), default_timeout=180)
    app.run()
    with db.session() as conn:
        after = conn.execute("SELECT COUNT(*) FROM dashboard_refreshes").fetchone()[0]
    assert after > before

