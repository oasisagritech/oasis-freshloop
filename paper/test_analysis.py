import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis  # noqa: E402


def test_quantiles():
    m, lo, hi = analysis.q([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])
    assert m == 6 and lo == 2 and hi == 10


def test_arm_table_shape_and_baseline():
    rows = {r["arm"]: r for r in analysis.arm_table(days=7)}
    assert set(rows) == set(analysis.ARMS)
    assert rows["baseline"]["profit_change_pct"][0] == 0


def test_fill_refuses_without_single_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(analysis, "HERE", tmp_path)
    (tmp_path / "manuscript.md").write_text("no marker here", encoding="utf-8")
    try:
        analysis.main(["--fill"])
    except SystemExit as e:
        assert "exactly once" in str(e)
    else:
        raise AssertionError("fill should refuse")
