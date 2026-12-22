import pytest
from src.pipeline import DB, ROOT

@pytest.mark.skipif(not DB.exists(), reason="Build the demo database first")
def test_dashboard_loads():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(ROOT/"app.py",default_timeout=30).run()
    assert not app.exception
    assert len(app.metric)==4
