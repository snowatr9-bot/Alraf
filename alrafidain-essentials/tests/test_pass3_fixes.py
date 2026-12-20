"""Regression tests for the pass-3 bug fixes."""
import asyncio

from PIL import Image

from snowfx.api.app import BodyLimitMiddleware
from snowfx.engines.compare import CompareEngine
from tests.helpers import run_engine


def test_compare_threshold_does_not_claim_identical(tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    Image.new("RGB", (32, 32), (100, 100, 100)).save(a)
    Image.new("RGB", (32, 32), (103, 100, 100)).save(b)
    res = run_engine(CompareEngine(), str(a), {"other_path": str(b), "diff_threshold": 10})
    assert "pixel-identical" not in res.findings[0].observation


def test_body_limit_applies_without_content_length():
    async def app(scope, receive, send):
        while (await receive())["type"] == "http.request":
            pass
        raise RuntimeError("client disconnected")

    sent = []

    async def receive():
        return {"type": "http.request", "body": b"x" * 600, "more_body": True}

    async def send(m):
        sent.append(m)

    mw = BodyLimitMiddleware(app, upload_limit=1000, json_limit=1000)
    asyncio.run(mw({"type": "http", "path": "/api/evidence/upload"}, receive, send))
    assert sent[0]["status"] == 413


def test_orphan_evidence_dir_does_not_block_ingest(store, user, png_path):
    iid = store.create_investigation(user, "C-1", "t")
    first = store.ingest(user, iid, png_path, "a.png")
    prefix = first["evidence_no"][:-5]
    (store.evidence_dir / f"{prefix}{first['id'] + 1:05d}").mkdir()
    second = store.ingest(user, iid, png_path, "b.png")
    assert second["evidence_no"] != first["evidence_no"]
