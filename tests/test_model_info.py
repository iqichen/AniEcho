from kizashi.version import MODEL_NAME, model_info


def test_model_info_exposes_verified_metrics_and_highlights():
    info = model_info(MODEL_NAME)
    assert info["name"] == "Kizashi"
    assert info["version"] == "2.4"
    assert info["features"] == 15
    assert info["auc"] >= 0.90

    m = info["metrics"]
    assert m["auc"] == info["auc"]
    assert m["brier"] < 0.12
    assert m["logloss"] < 0.36
    assert m["ece10"] < 0.05
    assert m["time23_auc"] > 0.85

    h = info["highlights"]
    assert h["top50_precision"] >= 0.95
    assert h["top100_precision"] >= 0.90
    assert h["high_conf_hit_rate"] >= 0.90
    assert h["low_conf_reject_rate"] >= 0.95

    s = info["survival"]
    assert s["kind"] == "conditional"
    assert 0.05 < s["late_share"] < 0.40
    assert s["late_mean_days"] > 300
    assert info["ensemble"] == ["HistGradientBoosting", "ExtraTrees", "CatBoost"]


def test_model_info_fallback_for_unknown_model_name():
    info = model_info("2.5sequelle_f12_880_860_45.2d")
    assert info["name"] == "Sequelle"
    assert info["auc"] == 0.88
    assert "highlights" not in info
