"""Read a Markdown policy file: front matter, headings, body lines."""
import re
from collections import namedtuple

Section = namedtuple("Section", "title key level line has_text")
HEAD = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


class Policy:
    def __init__(self, path, fm, fm_line, fm_start, body, sections):
        self.path = path
        self.fm = fm  # dict, or None when the file has no front matter
        self.fm_line = fm_line  # key -> line number
        self.fm_start = fm_start
        self.body = body  # list of (line number, text)
        self.sections = sections


def norm_title(title):
    """Drop a leading number such as '2.' or '3.1', lower case, collapse spaces."""
    title = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", title.strip())
    return " ".join(title.lower().split())


def parse_text(path, text):
    lines = text.splitlines()
    fm = None
    fm_line = {}
    body_from = 0
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is not None:
            fm = {}
            for i in range(1, end):
                raw = lines[i]
                if not raw.strip() or raw.lstrip().startswith("#") or ":" not in raw:
                    continue
                key, val = raw.split(":", 1)
                val = val.strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                    val = val[1:-1].strip()
                fm[key.strip().lower()] = val
                fm_line[key.strip().lower()] = i + 1
            body_from = end + 1
    body = [(i + 1, lines[i]) for i in range(body_from, len(lines))]
    return Policy(path, fm, fm_line, 1, body, _sections(body))


def _sections(body):
    heads = []  # (index, level, title, line)
    in_fence = False
    for idx, (no, text) in enumerate(body):
        s = text.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        m = None if in_fence else HEAD.match(text)
        if m:
            heads.append((idx, len(m.group(1)), m.group(2).strip(), no))
    head_idx = {h[0] for h in heads}
    out = []
    for n, (idx, level, title, no) in enumerate(heads):
        end = next((h[0] for h in heads[n + 1:] if h[1] <= level), len(body))
        has_text = any(body[j][1].strip() and j not in head_idx for j in range(idx + 1, end))
        out.append(Section(title, norm_title(title), level, no, has_text))
    return out


def read_policy(path, shown):
    try:
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        from .findings import InputError
        raise InputError(f"Cannot read {shown}: {e}")
    return parse_text(shown, text)
