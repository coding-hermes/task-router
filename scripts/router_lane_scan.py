#!/usr/bin/env python3
"""router_lane_scan.py — weekly lane-scan diff: live carrier catalogs vs registry.

TR-246 (2026-11-20): wires the TR-217/218/219 research-lane machinery
(scripts/router_provider_import.py presets + normalize) to a READ-ONLY diff
against data/tables/models.jsonl so a new model family (default: gpt-6.1-sol)
is caught on the weekly lane scan without anybody re-running imports by hand.

TR-409 (2026-12-10): gives the scan a machine-readable destination so the
weekly research filer acts on gaps instead of re-reading stdout prose.
  * `--output-json PATH` writes one structured payload: per-preset scan state
    (ok / catalog fetch failed), the added/removed id sets, and one `gaps`
    entry per (provider, model) that the provider serves but the registry does
    not carry. `--gap-count-only` prints just the count for a cheap CI leg.
  * `--registry PATH` points the diff at a scratch copy of models.jsonl, which
    is how a synthetic gap is red-proofed without touching the committed tree.
  * The payload states, per preset, whether the catalog answered at all: a
    fetch failure is a MISSING MEASUREMENT, never a clean diff.

WHAT IT DOES (per preset in data/catalogs/*.json)
  * fetches the preset's live catalog (keyless, read-only) and normalizes it
    with the importer's own normalize() — no second source of truth;
  * diffs catalog ids against the registry rows for that provider;
  * reuses router_provider_import.py --dry-run for the official changed/
    removed summary (diff only, writes nothing);
  * prints one SUMMARY line per preset, every diff line touching the scanned
    family, and one GAP SUMMARY line naming the registry gaps for the foreman
    to file. This script NEVER files board rows and NEVER applies imports —
    filing is the weekly research lane's job (docs/research/lane-scan-runbook.md).

USAGE
  python3 scripts/router_lane_scan.py                 # scan the gpt-6.1 family
  python3 scripts/router_lane_scan.py --family gpt-6.2-sol
  python3 scripts/router_lane_scan.py --preset xkiro  # one preset only
  python3 scripts/router_lane_scan.py --output-json /tmp/lane-scan.json
  python3 scripts/router_lane_scan.py --registry /tmp/scratch-models.jsonl \
      --output-json /tmp/gap.json                     # red-proof on a copy

Exit code is 0 even when gaps are found — gaps are REPORTED, not enforced
(the foreman decides what becomes a row).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import router_provider_import as rpi  # noqa: E402

CATALOGS = os.path.join(REPO, "data", "catalogs")
IMPORTER = os.path.join(REPO, "scripts", "router_provider_import.py")
MODELS = os.path.join(REPO, "data", "tables", "models.jsonl")


def registry_provider_models(path: str = MODELS) -> dict[str, set[str]]:
    """provider -> set(model ids) from the registry at `path`."""
    out: dict[str, set[str]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            out.setdefault(str(row.get("provider")), set()).add(
                str(row.get("model")))
    return out


def catalog_ids(preset_path: str) -> tuple[set[str], str | None]:
    """Live catalog model ids for one preset, via the importer's own loader."""
    name = os.path.basename(preset_path).removesuffix(".json")
    preset = rpi.load_preset(name)
    catalog = rpi.fetch_catalog(preset["catalog_url"],
                                preset.get("user_agent", "task-router-lane-scan"))
    lanes = rpi.normalize(catalog, preset)
    return set(lanes), preset.get("id")


def scan_preset(preset_path: str, family: str, reg: dict[str, set[str]]) -> dict:
    """Structured scan of one preset.

    Returns a dict carrying BOTH the human summary lines and the structured
    gap entries, so stdout and the JSON destination can never drift apart.
    A catalog fetch failure is recorded as status="error" with the reason and
    an EMPTY diff — never as "no gaps".
    """
    pid_file = os.path.basename(preset_path).removesuffix(".json")
    result: dict = {
        "preset": pid_file,
        "provider": pid_file,
        "status": "ok",
        "error": None,
        "catalog_ids": 0,
        "registry_ids": 0,
        "added": [],
        "removed": [],
        "summary": None,
        "family_lines": [],
        "gaps": [],
    }
    try:
        cat, pid = catalog_ids(preset_path)
    except Exception as e:  # fail-open scan: report, never crash the lane
        msg = f"{pid_file}: catalog fetch failed ({type(e).__name__}: {e})"
        result.update(status="error", error=f"{type(e).__name__}: {e}",
                      summary=msg)
        return result
    result["provider"] = pid or pid_file
    reg_ids = reg.get(pid or pid_file, set())
    added = sorted(cat - reg_ids)
    removed = sorted(reg_ids - cat)
    result.update(catalog_ids=len(cat), registry_ids=len(reg_ids),
                  added=added, removed=removed)

    # official changed/removed summary from the importer's dry-run
    p = subprocess.run(
        [sys.executable, IMPORTER, "--preset", pid or pid_file, "--dry-run"],
        capture_output=True, text=True, timeout=180)
    dry = (p.stdout or "") + (p.stderr or "")
    summary = None
    family_lines = []
    for line in dry.splitlines():
        s = line.strip()
        if s.startswith("diff:"):
            summary = f"{pid or pid_file}: {s}"
        if family in s and not s.startswith(("catalog:", "registry:")):
            family_lines.append(f"{pid or pid_file}: {s}")
    if summary is None:
        summary = f"{pid or pid_file}: importer diff line not found"

    gaps = [{
        "provider": pid or pid_file,
        "model": m,
        "kind": "missing_from_registry",
        "detail": "lane served by provider, model missing from "
                  "data/tables/models.jsonl",
        "row_candidate": {"provider": pid or pid_file, "model": m},
    } for m in added if family in m]
    result.update(summary=summary, family_lines=family_lines, gaps=gaps)
    return result


def build_payload(family: str, registry: str, presets: list[dict]) -> dict:
    """The machine-readable scan record the weekly filer consumes."""
    gaps = [g for p in presets for g in p["gaps"]]
    failed = [{"preset": p["preset"], "error": p["error"]}
              for p in presets if p["status"] != "ok"]
    return {
        "generated_at": _dt.datetime.now(_dt.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "family": family,
        "registry": registry,
        "preset_count": len(presets),
        "failed_presets": failed,
        "gap_count": len(gaps),
        "gaps": gaps,
        "presets": presets,
        "files_rows": False,
        "filed_by": "weekly research lane (docs/research/lane-scan-runbook.md)",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--family", default="gpt-6.1-sol",
                    help="model-id substring to scan for (default gpt-6.1-sol)")
    ap.add_argument("--preset", default=None,
                    help="scan one preset id (default: every preset in data/catalogs)")
    ap.add_argument("--registry", default=MODELS,
                    help="registry JSONL to diff against (default "
                         "data/tables/models.jsonl; point at a scratch copy to "
                         "red-proof the gap arm)")
    ap.add_argument("--output-json", "--json-out", dest="output_json",
                    default=None, metavar="PATH",
                    help="write the structured scan (gaps, per-preset state, "
                         "gap_count) as JSON to PATH")
    ap.add_argument("--gap-count-only", action="store_true",
                    help="print only the gap count (still honours --output-json)")
    args = ap.parse_args(argv)

    preset_paths = sorted(glob.glob(os.path.join(CATALOGS, "*.json")))
    if args.preset:
        preset_paths = [os.path.join(CATALOGS, f"{args.preset}.json")]
        if not os.path.exists(preset_paths[0]):
            print(f"no such preset: {args.preset}")
            return 2

    reg = registry_provider_models(args.registry)
    family_rows = sorted((p, m) for p, models in reg.items()
                         for m in models if args.family in m)
    if not args.gap_count_only:
        print(f"lane scan: family={args.family} presets={len(preset_paths)} "
              f"(read-only diff against {args.registry}; writes nothing)")
        print(f"registry rows for family: {len(family_rows)} -> "
              + ", ".join(f"{p}/{m}" for p, m in family_rows))

    presets: list[dict] = []
    for path in preset_paths:
        result = scan_preset(path, args.family, reg)
        presets.append(result)
        if not args.gap_count_only:
            print(result["summary"])
            for fl in result["family_lines"]:
                print(f"  {fl}")

    payload = build_payload(args.family, args.registry, presets)
    all_gaps = [f"{g['provider']}: + {g['model']} (in live catalog, missing "
                f"from registry)" for g in payload["gaps"]]

    if args.gap_count_only:
        print(payload["gap_count"])
    else:
        print("GAP SUMMARY (for the foreman to file — nothing written by this scan):")
        if all_gaps:
            for g in all_gaps:
                print(f"  GAP: {g}")
        else:
            print(f"  no {args.family} catalog-vs-registry gaps across "
                  f"{len(preset_paths)} presets")
        print(f"gap count: {payload['gap_count']} "
              f"(failed presets: {len(payload['failed_presets'])})")

    if args.output_json:
        dest = args.output_json
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, sort_keys=True)
            f.write("\n")
        if not args.gap_count_only:
            print(f"wrote {len(payload['gaps'])} gap entries -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
