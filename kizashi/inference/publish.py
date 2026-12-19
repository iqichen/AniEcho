"""Publish the inference result without reloading the model or recalculating probabilities."""
from kizashi.version import MODEL_NAME, model_info
from anidb.access import CATALOG, ECHO, uri
from contextlib import closing, contextmanager
from pathlib import Path
import json
import sqlite3
import zlib

_CURVE_FIELDS = (
    "p_total", "p_remain", "p_next_30", "p_next_90", "window_start",
    "window_end", "window_prob", "announced", "announce_date", "status",
)


@contextmanager
def writer(catalog):
    split = Path(catalog).resolve() == CATALOG
    with closing(sqlite3.connect(uri(ECHO if split else catalog, "rw"), uri=True, timeout=15)) as con:
        con.execute("PRAGMA foreign_keys=ON")
        if split:
            con.execute("ATTACH ? AS catalog", (uri(catalog),))
        with con:
            yield con


def publish(catalog, result, generation_id, details):
    as_of, model_version = result["today"], MODEL_NAME
    encoded = [(bid, zlib.compress(json.dumps(body, ensure_ascii=False, allow_nan=False,
                separators=(",", ":")).encode(), level=2)) for bid, body in details]
    if not encoded or len(encoded) != len(result["items"]):
        raise ValueError("曲线详情缺失或外部 ID 重复")
    rows = []
    for it in result["items"]:
        status = "announced" if it["announced"] else "completed" if it["completed"] else "pending"
        row = dict(bgm_id=it["bgm_id"], status=status, announced=int(it["announced"]),
                   announce_date=it["announce_date"], p_total=it["p_total"],
                   prediction_source=it["prediction_source"], generation_id=generation_id)
        if status == "pending":
            row.update(it["forecast"])
        rows.append(row)
    columns = ("ip_id", *_CURVE_FIELDS, "prediction_source", "generation_id")
    names = ", ".join(columns)
    placeholders = ", ".join("?" for _ in columns)
    with writer(catalog) as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("CREATE TABLE IF NOT EXISTS curve_detail(bgm_id INTEGER PRIMARY KEY,payload BLOB NOT NULL)")
        con.execute("DELETE FROM curve_detail")
        con.executemany("INSERT INTO curve_detail VALUES (?,?)", encoded)
        con.executemany("INSERT OR REPLACE INTO echo_meta VALUES (?,?)", [
            ("active_day", as_of), ("curve_active_version", MODEL_NAME),
            ("generation", generation_id), ("model", json.dumps(model_info()))])
        con.execute("DELETE FROM curve_snapshot WHERE as_of=? AND model_version=?", (as_of, model_version))
        ids = {bid: (aid, ip) for bid, aid, ip in con.execute("SELECT bgm_id, anime_id, ip_id FROM anime")}

        def values(row):
            aid, ip = ids[row["bgm_id"]]
            row["ip_id"] = ip
            return (as_of, model_version, aid, *(row.get(name) for name in columns))

        con.executemany(f"INSERT INTO curve_snapshot (as_of, model_version, anime_id, {names}) "
                        f"VALUES (?, ?, ?, {placeholders})", map(values, rows))
    return dict(as_of=as_of, model_version=MODEL_NAME, generation_id=generation_id, count=len(rows))
