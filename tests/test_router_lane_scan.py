"""TR-409 — the weekly lane-scan must report gaps in a form a filer can act on.

The property under test is NOT "the script exits 0". It is:

  * a model the live catalog serves and the registry does not carry becomes a
    STRUCTURED gap entry (`provider`, `model`, `kind`, `row_candidate`) in a
    JSON destination, not prose on stdout;
  * a registry row dropped from a scratch copy makes exactly that entry appear
    — the gap arm is red-proved against the same code path the lane runs;
  * a catalog that cannot be fetched is recorded as a FAILED preset with an
    empty diff, never silently counted as "no gaps";
  * the exit code stays 0 in every case: this scan reports, it never blocks
    the lane and never files rows.

All tests are offline: `catalog_ids` and the importer dry-run subprocess are
replaced with fixtures, so no carrier is contacted from the test suite.
"""
import importlib.util
import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "router_lane_scan.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("router_lane_scan_t409", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def scan(tmp_path, monkeypatch):
    """Module with a fake catalog set and a scratch registry."""
    mod = _load_module()

    catalogs = tmp_path / "catalogs"
    catalogs.mkdir()
    for name in ("xkiro", "acme"):
        (catalogs / f"{name}.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(mod, "CATALOGS", str(catalogs))

    registry = tmp_path / "models.jsonl"
    rows = [
        {"provider": "xkiro", "model": "openai/gpt-6.1-sol"},
        {"provider": "acme", "model": "gpt-6.1-sol-turbo"},
    ]
    registry.write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(mod, "MODELS", str(registry))

    # live catalogs: xkiro serves one extra family id, acme serves an
    # unrelated id (must NOT become a gap for this family's scan)
    live = {
        "xkiro": {"openai/gpt-6.1-sol", "openai/gpt-6.1-sol-pro"},
        "acme": {"gpt-6.1-sol-turbo", "acme-embed-9"},
    }
    monkeypatch.setattr(
        mod, "catalog_ids",
        lambda path: (live[pathlib.Path(path).stem], pathlib.Path(path).stem))

    class _Done:
        stdout = "catalog: 2 ids\ndiff: +1 -0\n"
        stderr = ""

    monkeypatch.setattr(mod.subprocess, "run",
                        lambda *a, **k: _Done())

    return mod, registry, tmp_path


def test_missing_registry_row_becomes_a_structured_gap(scan, capsys):
    mod, registry, tmp_path = scan
    out = tmp_path / "scan.json"

    rc = mod.main(["--family", "gpt-6.1-sol", "--registry", str(registry),
                   "--output-json", str(out)])

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["gap_count"] == 1
    assert payload["failed_presets"] == []
    gap = payload["gaps"][0]
    assert gap["provider"] == "xkiro"
    assert gap["model"] == "openai/gpt-6.1-sol-pro"
    assert gap["kind"] == "missing_from_registry"
    assert gap["row_candidate"] == {"provider": "xkiro",
                                    "model": "openai/gpt-6.1-sol-pro"}
    # stdout keeps the human surface (foreman habit / TR-409 gate arm)
    printed = capsys.readouterr().out
    assert "GAP SUMMARY" in printed
    assert "GAP: xkiro: + openai/gpt-6.1-sol-pro" in printed
    assert "gap count: 1" in printed


def test_no_gap_means_zero_entries_and_exit_zero(scan, tmp_path):
    mod, registry, _ = scan
    full = tmp_path / "full.jsonl"
    full.write_text(registry.read_text(encoding="utf-8")
                    + json.dumps({"provider": "xkiro",
                                  "model": "openai/gpt-6.1-sol-pro"}) + "\n",
                    encoding="utf-8")
    out = tmp_path / "scan.json"

    rc = mod.main(["--family", "gpt-6.1-sol", "--registry", str(full),
                   "--output-json", str(out)])

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["gap_count"] == 0
    assert payload["gaps"] == []


def test_dropping_a_registry_row_red_proves_the_gap_arm(scan, tmp_path):
    """The detector must FIRE on a synthetic gap, not just pass when clean."""
    mod, registry, _ = scan
    clean_out = tmp_path / "clean.json"
    mod.main(["--family", "gpt-6.1-sol", "--registry", str(registry),
              "--output-json", str(clean_out)])
    assert json.loads(clean_out.read_text())["gap_count"] == 1

    scratch = tmp_path / "scratch.jsonl"
    kept = [ln for ln in registry.read_text(encoding="utf-8").splitlines()
            if "gpt-6.1-sol-pro" not in ln]
    # the scratch copy is the FULL registry (row present) -> gap disappears
    scratch.write_text("\n".join(kept) + "\n" + json.dumps(
        {"provider": "xkiro", "model": "openai/gpt-6.1-sol-pro"}) + "\n",
        encoding="utf-8")
    gapped_out = tmp_path / "gapped.json"
    mod.main(["--family", "gpt-6.1-sol", "--registry", str(scratch),
              "--output-json", str(gapped_out)])
    assert json.loads(gapped_out.read_text())["gap_count"] == 0

    # ...and dropping that row from the same copy brings the gap back
    scratch.write_text("\n".join(kept) + "\n", encoding="utf-8")
    mod.main(["--family", "gpt-6.1-sol", "--registry", str(scratch),
              "--output-json", str(gapped_out)])
    payload = json.loads(gapped_out.read_text())
    assert payload["gap_count"] == 1
    assert payload["gaps"][0]["model"] == "openai/gpt-6.1-sol-pro"


def test_catalog_failure_is_a_failed_preset_not_a_clean_diff(scan, tmp_path):
    mod, registry, _ = scan

    def boom(path):
        if pathlib.Path(path).stem == "acme":
            raise TimeoutError("catalog timed out")
        return ({"openai/gpt-6.1-sol", "openai/gpt-6.1-sol-pro"}, "xkiro")

    mod.catalog_ids = boom
    out = tmp_path / "scan.json"

    rc = mod.main(["--family", "gpt-6.1-sol", "--registry", str(registry),
                   "--output-json", str(out)])

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["failed_presets"] == [
        {"preset": "acme", "error": "TimeoutError: catalog timed out"}]
    acme = [p for p in payload["presets"] if p["preset"] == "acme"][0]
    assert acme["status"] == "error"
    assert acme["added"] == [] and acme["removed"] == []
    # the healthy preset's gap is still reported
    assert [g["provider"] for g in payload["gaps"]] == ["xkiro"]


def test_gap_count_only_prints_a_single_number(scan, capsys, tmp_path):
    mod, registry, _ = scan
    rc = mod.main(["--family", "gpt-6.1-sol", "--registry", str(registry),
                   "--gap-count-only"])
    assert rc == 0
    assert capsys.readouterr().out.strip() == "1"


def test_output_json_flag_is_exposed_on_the_cli():
    """Red-proof against the pre-TR-409 script: the flag did not exist."""
    proc = subprocess.run([sys.executable, str(SCRIPT), "--help"],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0
    assert "--output-json" in proc.stdout
    assert "--registry" in proc.stdout
    assert "--gap-count-only" in proc.stdout
