"""Arabic shaping + bidirectional reordering for ReportLab (which has neither).

Implemented here because `arabic_reshaper` / `python-bidi` could not be installed in the build environment (no package
network access). The joining table is derived from Python's own Unicode database (decomposition of the Arabic
Presentation Forms), so no table is hand-typed. The bidi part is a compact implementation of the Unicode
Bidirectional Algorithm's essentials (weak/neutral resolution, levels, L2 reordering, mirroring) for report text:
paragraph-level only, no explicit embeddings/isolates. It is verified by tests/test_arabic_pdf.py and by rendering.
"""
from __future__ import annotations

import unicodedata as ud

_FORMS: dict[str, dict[str, str]] = {}          # base char -> {isolated, final, initial, medial}
_LIGA: dict[tuple[str, str], dict[str, str]] = {}   # (lam, alef-type) -> {isolated, final}
for _cp in list(range(0xFB50, 0xFE00)) + list(range(0xFE70, 0xFF00)):
    _d = ud.decomposition(chr(_cp))
    if not _d.startswith("<") or _d.split()[0] not in ("<isolated>", "<final>", "<initial>", "<medial>"):
        continue
    _tag, *_rest = _d.split()
    _tag = _tag.strip("<>")
    _base = [chr(int(x, 16)) for x in _rest]
    if len(_base) == 1:
        _FORMS.setdefault(_base[0], {})[_tag] = chr(_cp)
    elif len(_base) == 2 and _base[0] == "\u0644" and _base[1] in "\u0622\u0623\u0625\u0627":   # mandatory lam-alef only
        _LIGA.setdefault((_base[0], _base[1]), {})[_tag] = chr(_cp)

TATWEEL = "\u0640"


def _is_mark(c: str) -> bool:
    return ud.category(c) == "Mn"


def _joins_next(c: str) -> bool:        # dual-joining: can connect to the following letter
    return c == TATWEEL or "initial" in _FORMS.get(c, {})


def _joins_prev(c: str) -> bool:        # can connect to the preceding letter
    return c == TATWEEL or "final" in _FORMS.get(c, {})


def shape(text: str) -> str:
    """Logical Arabic text -> logical string of contextual presentation-form glyphs (not yet reordered)."""
    chars = list(text)
    out: list[str] = []
    n = len(chars)
    i = 0
    while i < n:
        c = chars[i]
        if c not in _FORMS and c != TATWEEL:
            out.append(c); i += 1; continue

        def prev_joins():       # previous non-mark char connects forward?
            j = i - 1
            while j >= 0 and _is_mark(chars[j]):
                j -= 1
            return j >= 0 and _joins_next(chars[j]) and not (out and out[-1] in _consumed_lig)

        def next_char(k):
            j = k + 1
            while j < n and _is_mark(chars[j]):
                j += 1
            return j
        pj = prev_joins()
        # lam-alef ligature
        if c == "\u0644":
            j = next_char(i)
            if j < n and (c, chars[j]) in _LIGA:
                f = _LIGA[(c, chars[j])]
                glyph = f.get("final") if pj and "final" in f else f["isolated"]
                out.append(glyph); out.extend(chars[i + 1:j]); i = j + 1      # keep marks between
                continue
        j = next_char(i)
        nj = j < n and _joins_prev(chars[j]) and _joins_next(c)
        f = _FORMS.get(c, {})
        if c == TATWEEL:
            out.append(c)
        elif pj and nj and "medial" in f:
            out.append(f["medial"])
        elif pj and "final" in f:
            out.append(f["final"])
        elif nj and "initial" in f:
            out.append(f["initial"])
        else:
            out.append(f.get("isolated", c))
        i += 1
    return "".join(out)


_consumed_lig = set(g for f in _LIGA.values() for g in f.values())     # a lam-alef glyph never joins forward

_MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{", "<": ">", ">": "<", "\u00ab": "\u00bb", "\u00bb": "\u00ab"}


def has_rtl(text: str) -> bool:
    return any(ud.bidirectional(c) in ("R", "AL") for c in text)


def base_direction(text: str) -> int:
    """0 = LTR, 1 = RTL by the first strong character (UBA P2/P3)."""
    for c in text:
        b = ud.bidirectional(c)
        if b == "L":
            return 0
        if b in ("R", "AL"):
            return 1
    return 0


def visual_order(logical: str, base: int | None = None) -> str:
    """Reorder an (already shaped) single line from logical to visual (left-to-right drawing) order."""
    if not logical:
        return logical
    base = base_direction(logical) if base is None else base
    t = [ud.bidirectional(c) for c in logical]
    t = ["R" if x == "AL" else x for x in t]
    n = len(t)
    # NSM takes the type of the preceding char (W1)
    for i in range(n):
        if t[i] == "NSM":
            t[i] = t[i - 1] if i else ("R" if base else "L")
    # W7: EN after strong L -> L
    last = "R" if base else "L"
    for i in range(n):
        if t[i] in ("L", "R"):
            last = t[i]
        elif t[i] == "EN" and last == "L":
            t[i] = "L"
    # W4: single ES/CS between two numbers of same kind; W5: ET adjacent to EN
    for i in range(1, n - 1):
        if t[i] in ("ES", "CS") and t[i - 1] == t[i + 1] == "EN":
            t[i] = "EN"
        elif t[i] == "CS" and t[i - 1] == t[i + 1] == "AN":
            t[i] = "AN"
    for i in range(n):
        if t[i] == "ET" and ((i and t[i - 1] == "EN") or (i + 1 < n and t[i + 1] == "EN")):
            t[i] = "EN"
    for i in range(n - 1, -1, -1):
        if t[i] == "ET" and i + 1 < n and t[i + 1] == "EN":
            t[i] = "EN"
    t = ["ON" if x in ("ES", "ET", "CS", "WS", "B", "S", "BN", "ON", "LRE", "RLE", "PDF", "LRO", "RLO", "LRI", "RLI", "FSI", "PDI", "NSM") else x for x in t]
    # N1/N2: neutrals between same direction (numbers count as R) else base direction
    def strong(x):
        return "R" if x in ("R", "EN", "AN") else ("L" if x == "L" else None)
    sbase = "R" if base else "L"
    for i in range(n):
        if t[i] != "ON":
            continue
        j = i
        while j < n and t[j] == "ON":
            j += 1
        before = strong(t[i - 1]) if i else sbase
        after = strong(t[j]) if j < n else sbase
        d = before if before == after and before else sbase
        for k in range(i, j):
            t[k] = d
    lv = []
    for x in t:
        if base == 0:
            lv.append(0 if x == "L" else 1 if x == "R" else 2)
        else:
            lv.append(1 if x == "R" else 2)
    # L2 reordering
    idx = list(range(n))
    hi, lo = max(lv), min(l for l in lv if l % 2 == 1) if any(l % 2 for l in lv) else None
    if lo is not None:
        for level in range(hi, lo - 1, -1):
            i = 0
            while i < n:
                if lv[idx[i]] >= level:
                    j = i
                    while j < n and lv[idx[j]] >= level:
                        j += 1
                    idx[i:j] = reversed(idx[i:j])
                    i = j
                else:
                    i += 1
    out = []
    for p, k in enumerate(idx):
        c = logical[k]
        if lv[k] % 2 == 1 and c in _MIRROR:
            c = _MIRROR[c]
        out.append((c, lv[k]))
    # combining marks must follow their base in drawing order: undo the reversal inside mark clusters of RTL runs
    res, i = [], 0
    while i < len(out):
        if _is_mark(out[i][0]) and out[i][1] % 2 == 1:
            j = i
            while j < len(out) and _is_mark(out[j][0]) and out[j][1] % 2 == 1:
                j += 1
            if j < len(out):
                res.append(out[j][0]); res.extend(reversed([o[0] for o in out[i:j]])); i = j + 1
                continue
        res.append(out[i][0]); i += 1
    return "".join(res)


def display_line(text: str, base: int | None = None) -> str:
    """One physical line: shape then reorder. Text without RTL characters is returned unchanged."""
    return visual_order(shape(text), base) if has_rtl(text) else text
