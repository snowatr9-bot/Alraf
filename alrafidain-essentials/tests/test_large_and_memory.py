"""A 12 MP image within upload limits is analysed by the main fast engines within the documented memory budget (<= 4 GB RSS)."""
import hashlib, resource, time

import numpy as np
from PIL import Image

from snowfx.core.engine import REGISTRY, RunContext
from snowfx.core.models import ExecStatus
from snowfx.engines import load_all

load_all()


def test_12mp_image_memory_and_time(tmp_path):
    rng = np.random.default_rng(7)
    base = rng.integers(0, 255, (300, 400, 3), dtype=np.uint8)
    arr = np.kron(base, np.ones((10, 10, 1), np.uint8))               # 3000 x 4000 (12 MP), cheap to build
    p = tmp_path / "big.jpg"; Image.fromarray(arr).save(p, "JPEG", quality=90)
    sha = hashlib.sha256(p.read_bytes()).hexdigest(); timings = {}
    for e in ("metadata", "file_structure", "steganography", "ela", "double_jpeg"):
        t0 = time.time(); r = REGISTRY[e].execute(RunContext(str(p), sha, str(tmp_path / e), {}))
        timings[e] = round(time.time() - t0, 1); assert r.exec_status == ExecStatus.COMPLETED, (e, r.error)
    peak_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024       # Linux: KiB
    assert peak_gb <= 4.0, (peak_gb, timings)
    assert max(timings.values()) <= 60, timings                                        # generous per-engine ceiling; the 10 s budget is for the full benchmark machine
