"""set_exam_mode keeps every claim key the Exam code reads (negates, defense_checks, underlying, undisputed were dropped before 1.9.603)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_read_claim_key_is_stored():
    src = (ROOT / "alto/mcp_server.py").read_text()
    assert 'brief["exam"] = {"claims": [{k: c[k] for k in CLAIM_KEYS if k in c} for c in claims]}' in src     # one list, shared with the page's editor (exam_edit.py)
    from alto.build.exam_edit import CLAIM_KEYS
    kept = set(CLAIM_KEYS)
    read = set()
    for f in (ROOT / "alto/build").glob("exam*.py"):
        read |= set(re.findall(r'spec\.get\("([a-z_]+)"', f.read_text())) | set(re.findall(r'spec\["([a-z_]+)"\]', f.read_text()))
    assert read <= kept, f"dropped by set_exam_mode: {sorted(read - kept)}"
