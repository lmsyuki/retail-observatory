from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_initial_render_and_filters():
    at = AppTest.from_file(str(APP)).run(timeout=60)
    assert not at.exception
    assert len(at.metric) == 4
    assert len(at.tabs) == 5
    full_orders = at.metric[2].value
    at.multiselect[0].set_value(["华东"]).run(timeout=30)
    assert not at.exception
    assert at.metric[2].value != full_orders
    at.multiselect[1].set_value([]).run(timeout=30)
    assert not at.exception
    assert any("没有数据" in x.value for x in at.info)


def test_upload_prompt_and_time_controls():
    at = AppTest.from_file(str(APP)).run(timeout=60)
    at.selectbox[0].set_value("按月").run(timeout=30)
    at.selectbox[1].set_value("订单量").run(timeout=30)
    assert not at.exception
    at.radio[0].set_value("上传 CSV").run(timeout=30)
    assert not at.exception
    assert any("上传 CSV" in x.value for x in at.info)


def test_single_day_and_single_category():
    at = AppTest.from_file(str(APP)).run(timeout=60)
    at.date_input[0].set_value(("2025-01-01", "2025-01-01")).run(timeout=30)
    at.multiselect[0].set_value(["华东"]).run(timeout=30)
    at.multiselect[1].set_value(["数码家电"]).run(timeout=30)
    assert not at.exception
    assert any("至少需要两个" in x.value for x in at.info)
