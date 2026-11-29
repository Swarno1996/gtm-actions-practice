"""Unit tests for the pipeline functions. No network: the homepage fetch and the LLM are not called."""
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import daily_digest  # noqa: E402
import enrich_leads as el  # noqa: E402


@pytest.mark.parametrize("raw,expected", [
    ("siemens.com", "https://siemens.com"),
    (" https://www.rewe-group.com/ ", "https://www.rewe-group.com"),
    ("HTTP://Example.org/path/", "HTTP://Example.org/path"),
])
def test_normalize_url(raw, expected):
    assert el.normalize_url(raw) == expected


def test_intake_guard_names_every_missing_field():
    el.intake_guard({"name": "A", "work_email": "a@x.example", "company_website": "x.example"})
    with pytest.raises(ValueError, match="company_website"):
        el.intake_guard({"name": "A", "work_email": "a@x.example", "company_website": " "})
    with pytest.raises(ValueError, match="name, work_email"):
        el.intake_guard({"company_website": "x.example"})


@pytest.mark.parametrize("score,tier", [(5, "A"), (4, "A"), (3, "B"), (2, "B"), (1, "C"), (0, "C")])
def test_tier_for(score, tier):
    assert el.tier_for(score) == tier


def test_rule_score_is_deterministic_and_explains_itself():
    text = "willkommen bei der muster gmbh, maschinenbau mit standorten weltweit"
    s1 = el.rule_score("https://muster.de", text)
    assert s1 == el.rule_score("https://muster.de", text) == (5, "DACH signal, target industry, size signal")
    assert el.rule_score("https://shop.example", "we sell socks") == (0, "no ICP signals found")


def test_lead_id_ignores_case_and_spaces():
    assert el.lead_id_for(" Ana@Firma.example ") == el.lead_id_for("ana@firma.example")
    assert len(el.lead_id_for("a@b.c")) == 10


def test_llm_score_skips_without_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert el.llm_score("Acme", "some text") == (None, None)


def test_digest_alerts_on_silence_and_counts_tiers():
    berlin = ZoneInfo("Europe/Berlin")
    now = datetime(2026, 11, 30, 9, 0, tzinfo=berlin)
    rows = [{"processed_at": "2026-11-30T07:30:00+00:00", "tier": "A", "name": "N", "normalized_url": "u", "reason": "r"},
            {"processed_at": "2026-11-29T10:00:00+00:00", "tier": "B", "name": "M", "normalized_url": "v", "reason": "s"},
            {"processed_at": "2026-11-01T10:00:00+00:00", "tier": "C", "name": "O", "normalized_url": "w", "reason": "t"}]
    status, md = daily_digest.build_digest(rows, now)
    assert status == "Pipeline healthy: 2 leads processed" and "| A | 1 |" in md and "| B | 1 |" in md
    status, _ = daily_digest.build_digest(rows[2:], now)
    assert status.startswith("ALERT")
