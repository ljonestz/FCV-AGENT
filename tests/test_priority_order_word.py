"""Word numbers priorities like the browser (High, Medium, Low) and renumbers references."""
import app as app_mod


def test_order_and_remap_matches_browser_rule():
    priorities = [
        {"title": "A", "risk_level": "High"},
        {"title": "B", "risk_level": "High"},
        {"title": "C", "risk_level": "Medium"},
        {"title": "D", "risk_level": "High"},
        {"title": "E", "risk_level": "Medium"},
    ]
    ordered, rank_map = app_mod.order_priorities_by_level(priorities)
    assert [p["title"] for p in ordered] == ["A", "B", "D", "C", "E"]
    assert rank_map == {1: 1, 2: 2, 3: 4, 4: 3, 5: 5}
    text = "Settle handover (Priority 3) and SEA/SH (Priority 4); see Priorities 3 and 4, Priorities 1, 4."
    assert app_mod.remap_priority_refs(text, rank_map) == (
        "Settle handover (Priority 4) and SEA/SH (Priority 3); see Priorities 3 and 4, Priorities 1, 3."
    )
    nested = {"rows": [{"check": "Confirm (Priority 3)"}], "n": 2}
    assert app_mod.remap_priority_refs(nested, rank_map) == {"rows": [{"check": "Confirm (Priority 4)"}], "n": 2}


def test_order_unchanged_returns_no_map():
    priorities = [{"risk_level": "High"}, {"risk_level": "Medium"}, {"risk_level": "Low"}]
    ordered, rank_map = app_mod.order_priorities_by_level(priorities)
    assert rank_map is None
    assert ordered == priorities
    assert app_mod.remap_priority_refs("Priority 2", None) == "Priority 2"
