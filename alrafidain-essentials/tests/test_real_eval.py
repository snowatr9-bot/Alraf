"""Harness tests. File names mimic the datasets; no real-data claim is made here."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench"))
import real_eval as R  # noqa: E402


def touch(root, *names):
    for n in names:
        p = os.path.join(str(root), n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").close()


def test_casia_sources_never_cross_split(tmp_path):
    touch(tmp_path, "Au/Au_ani_00001.jpg", "Au/Au_art_00002.jpg",
          "Tp/Tp_D_CRN_S_N_ani00001_art00002_10001.jpg", "Gt/Tp_D_CRN_S_N_ani00001_art00002_10001_gt.png")
    items = R.load_casia(str(tmp_path))
    assert [i["label"] for i in items].count(1) == 1 and len(items) == 3
    assert len(set(R.group_of(items))) == 1
    assert next(i for i in items if i["label"])["mask"].endswith("_gt.png")
    splits, _ = R.freeze_split(items, str(tmp_path), str(tmp_path / "o" / "split.json"))
    assert len(set(splits)) == 1


def test_split_is_frozen(tmp_path):
    touch(tmp_path, *[f"{n:03d}_O.png" for n in range(30)])
    f = str(tmp_path / "o" / "split.json")
    a, _ = R.freeze_split(R.load_comofod(str(tmp_path)), str(tmp_path), f)
    touch(tmp_path, "007_F.png")
    items = R.load_comofod(str(tmp_path))
    b, rel = R.freeze_split(items, str(tmp_path), f)
    by = dict(zip(rel, b))
    assert by["007_F.png"] == by["007_O.png"]
    assert [by[f"{n:03d}_O.png"] for n in range(30)] == a


def test_metrics_and_labels():
    rows = [{"label": 1, "flag": True, "undecided": False}, {"label": 1, "flag": False, "undecided": True},
            {"label": 0, "flag": False, "undecided": False}, {"label": 0, "flag": True, "undecided": False}]
    m = R.metrics(rows)
    assert (m["tp"], m["fp"], m["tn"], m["fn"], m["undecided"]) == (1, 1, 1, 1, 1)
    assert R.reliability(m).startswith("unvalidated")
    assert R.reliability(R.metrics(rows * 40)) == "experimental"


def test_no_data_evaluates_nothing(tmp_path):
    assert R.main(["--data", str(tmp_path), "--out", str(tmp_path / "o")]) == 2


def test_casia_v1_names(tmp_path):
    touch(tmp_path, "Au/Au_pla_0005.jpg", "Au/Au_pla_0023.jpg", "Sp/Sp_D_CND_A_pla0005_pla0023_0281.jpg",
          "Sp/Sp_S_CND_A_pla0016_pla0016_0196.jpg", "Gt/Sp_D_CND_A_pla0005_pla0023_0281_gt.png")
    items = R.load_casia(str(tmp_path))
    assert sorted(i["kind"] for i in items) == ["authentic", "authentic", "copy_move", "splice"]
    g = R.group_of(items)
    linked = {g[n] for n, i in enumerate(items) if "pla0005" in i["path"] or "pla_00" in i["path"]}
    assert len(linked) == 1
    assert sum(bool(i["mask"]) for i in items) == 1
