import pytest
from anidb.db_v2 import kizashi_queries
from anidb.db_v2.v2_schema import init_v2_db, open_v2
from anidb.lib import db
from kizashi.inference import build, service

@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "anime.db"
    init_v2_db(path)
    with open_v2(path) as con:
        con.executescript("""
            INSERT INTO ip(ip_id,name_cn,source_type) VALUES ('ip:z','星海','漫画');
            INSERT INTO anime(anime_id,bgm_id,mal_id,ip_id,name_cn,name_jp,season,start_date,
                              end_date,studio,tags,cover_url)
            VALUES (7,701,99,'ip:z','星海','星海JP','2026-07','2026-07-01T00:00:00',
                    '2026-09-30','A、B','["科幻"]',' cover ');
            INSERT INTO anime(anime_id,mal_id,name_cn,start_date,end_date)
            VALUES (8,100,'未绑定','2026-07-01','2026-09-30');
            INSERT INTO sequel_label(anime_id,status) VALUES (7,'unannounced');
            INSERT INTO anime_metric_snapshot(anime_id,captured_at,source,mal_score,mal_members,quality)
            VALUES (7,'2026-09-01','mal',8.5,100,'measured');
            INSERT INTO anime_metric_snapshot(anime_id,captured_at,source,bgm_votes,quality)
            VALUES (7,'2026-09-02','bgm',0,'measured');
            INSERT INTO character(char_id,name_cn,gender,cover_url) VALUES (4,'小星','F','https://s4.anilist.co/c4.jpg');
            INSERT INTO appearance(anime_id,char_id,bgm_relation) VALUES (7,4,'主角');
        """)
        con.execute("INSERT INTO ip_metric_snapshot(ip_id,captured_at,source,bili_heat,quality) VALUES ('ip:z','2026-09-01','bili',321,'measured')")
    return path


def test_kizashi_single_db(catalog, monkeypatch):
    with db.read_only(catalog) as con:
        assert db.is_v2(con)
        assert [r[1] for r in con.execute("PRAGMA database_list")] == ["main"]
        assert not con.execute("SELECT 1 FROM sqlite_temp_master WHERE type='view'").fetchone()
        assert {r["anime_id"] for r in kizashi_queries.load_kizashi_inference_rows(con)} == {7, 8}
        assert [r["anime_id"] for r in kizashi_queries.load_kizashi_training_rows(con)] == [7]
    base = dict(bgm_id=701, mal_id=99, name_cn="星海", name_jp="星海JP",
                start_date="2026-07-01", end_date="2026-09-30",
                s2_announce_date=None, status="unannounced")
    assert build.load_rows(catalog) == [base]
    assert build.load_train_rows(catalog) == [dict(
        base, anime_drive="C", mal_member=100, mal_score=8.5, source="漫画",
        studio=["A", "B"], streaming=[], tags=["科幻"], pixiv_illusts=0, bili_heat=321.0)]
    monkeypatch.setattr(service, "_ANIME_DB", catalog)
    monkeypatch.setattr(service, "_BY_BGM", None)
    monkeypatch.setattr(service, "_BY_BGM_MTIME", None)
    extra = service._load_by_bgm()[701]
    assert extra.keys() == service._EXTRA_EMPTY.keys()
    assert (extra["mal_score"], extra["bgm_votes"], extra["tags"]) == (8.5, 0, ["科幻"])
