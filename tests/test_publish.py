from datetime import date
import numpy as np
import pytest
from kizashi.inference.windows import forecast
from anidb.db_v2.v2_schema import open_v2


def read_snapshot(path, bid):
    with open_v2(path, readonly=True) as con:
        return con.execute("SELECT c.* FROM curve_snapshot c JOIN anime USING(anime_id) WHERE bgm_id=?", (bid,)).fetchone()


def test_conditional_window_includes_last_day():
    survival = np.full(366, 0.5)
    survival[30:] = 0.45
    survival[90:] = 0.4
    survival[336:] = 0.3
    survival[365] = 0.1
    today = date(2026, 1, 1)
    row = forecast(today, survival, 2 / 3)
    assert row["p_next_30"] == pytest.approx(0.05 * 0.8 / 0.6)
    assert row["p_next_90"] == pytest.approx(0.1 * 0.8 / 0.6)
    assert row["window_prob"] == pytest.approx(0.3 * 0.8 / 0.6)
    assert (date.fromisoformat(row["window_start"]) - today).days == 336
    assert (date.fromisoformat(row["window_end"]) - today).days == 365


def test_atomic_curve_publication(tmp_path, monkeypatch):
    from anidb.db_v2.v2_schema import init_v2_db, open_v2
    from kizashi.inference import service as runtime

    path = tmp_path / "anime.db"
    init_v2_db(path)
    with open_v2(path) as con:
        con.execute("INSERT INTO anime(anime_id,bgm_id) VALUES (1,101),(2,102)")
    monkeypatch.setattr(runtime, "ANIME_DB", path)
    monkeypatch.setattr(runtime, "_load_by_bgm", lambda: {})
    service = runtime.CurveService()
    item = dict(bgm_id=101, completed=False, announced=False, announce_date=None, p_total=.8,
                p_start=.8, p_remain=.6, today_day=1, start_date="2026-01-01", end_date="2026-01-02",
                prediction_source="model", forecast=dict(p_remain=.6, p_next_30=.2, p_next_90=.3,
                window_prob=.25, window_start="2026-02-01", window_end="2026-03-02"))
    done = dict(item, bgm_id=102, completed=True, p_remain=None)
    result = dict(today="2026-01-02", items=[item, done], series=[[.8, .6], [.8, .6]])
    service._publish(result, "first")
    snapshot = read_snapshot(path, 101)
    detail = service.detail_payload(101)
    for key in ("generation_id", "as_of", "model_version", "prediction_source", "p_remain"):
        assert snapshot[key] == detail[key]
    assert snapshot["p_next_30"] == .2
    finished = read_snapshot(path, 102)
    assert finished["status"] == "completed" and service.detail_payload(102)["series"]["day"] == []
    assert all(finished[k] is None for k in ("p_remain", "p_next_30", "p_next_90", "window_prob",
                                             "window_start", "window_end"))
    broken = dict(result, items=[item, dict(done, bgm_id=999)])
    with pytest.raises(KeyError):
        service._publish(broken, "failed")
    assert service.key == read_snapshot(path, 101)["generation_id"] == "first"
    service._publish(dict(result, items=[item], series=[[.8, .6]]), "second")
    assert read_snapshot(path, 102) is None and service.detail_payload(102) is None
