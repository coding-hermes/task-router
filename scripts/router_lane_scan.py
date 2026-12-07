#!/usr/bin/env python3
"""router_lane_scan.py — weekly lane-scan diff: live carrier catalogs vs registry.

TR-246 (2026-11-20): wires the TR-217/218/219 research-lane machinery
(scripts/router_provider_import.py presets + normalize) to a READ-ONLY diff
against data/tables/models.jsonl so a new model family (default: gpt-6.1-sol)
is caught on the weekly lane scan without anybody re-running imports by hand.

TR-409 (2026-12-07): adds an OUTPUT-JSON destination plus an explicit gap-count
line so the weekly research filer consumes a structured gap list instead of
scraping human text, and adds --models so the gap arm can be red-proved against
a scratch registry copy without touching the committed tables.

WHAT IT DOES (per preset in data/catalogs/*.json)
  * fetches the preset's live catalog (keyless, read-only) and normalizes it
    with the importer's own normalize() — no second source of truth;
  * diffs catalog ids against the registry rows for that provider;
  * reuses router_provider_import.py --dry-run for the official changed/
    removed summary (diff only, writes nothing);
  * prints one SUMMARY line per preset, every diff line touching the scanned
    family, an explicit `gap count:` line, and one GAP SUMMARY block naming the
    registry gaps for the foreman to file. This script NEVER files board rows
    and NEVER applies imports.

JSON GAP SHAPE (--output-json PATH, "-" = JSON on stdout)

    {"gap_count": 1,
     "gaps": [{"provider": "xkiro", "model": "openai/gpt-6.1-sol-x",
               "preset": "xkiro"}],
     "family": "gpt-6.1-sol", "presets_scanned": 5, ...}

`provider` is the registry provider key the models.jsonl rows are keyed on and
`model` is the catalog id with no registry row — the two fields a filer needs to
name the lane. `preset` records which catalog file answered, so one provider
served by several presets stays distinguishable.

USAGE
  python3 scripts/router_lane_scan.py                 # scan the gpt-6.1 family
  python3 scripts/router_lane_scan.py --family gpt-6.2-sol
  python3 scripts/router_lane_scan.py --preset xkiro  # one preset only
  python3 scripts/router_lane_scan.py --output-json /tmp/lane-gaps.json
  python3 scripts/router_lane_scan.py --output-json -   # JSON on stdout
  python3 scripts/router_lane_scan.py --models /tmp/scratch/models.jsonl

Exit code is 0 even when gaps are found — gaps are REPORTED, not enforced
(the foreman decides what becomes a row). 2 = unknown --preset.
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


def registry_provider_models(models_path: str = MODELS) -> dict[str, set[str]]:
    """provider -> set(model ids) from the registry JSONL at models_path."""
    out: dict[str, set[str]] = {}
    with open(models_path, encoding="utf-8") as f:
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


def scan_preset(preset_path: str, family: str, reg: dict[str, set[str]]):
    """Return (summary_line, family_lines, gap_entries, error) for one preset.

    gap_entries are structured rows {provider, model, preset} for the JSON
    destination (TR-409). `error` is None on success, else the fetch failure
    text — the scan stays fail-open and surfaces the failure in the payload.
    """
    pid_file = os.path.basename(preset_path).removesuffix(".json")
    try:
        cat, pid = catalog_ids(preset_path)
    except Exception as e:  # fail-open scan: report, never crash the lane
        return (f"{pid_file}: catalog fetch failed ({type(e).__name__}: {e})",
                [], [], f"{pid_file}: {type(e).__name__}: {e}")
    reg_ids = reg.get(pid or pid_file, set())
    added = sorted(cat - reg_ids)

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

    gap_entries = [{"provider": pid or pid_file, "model": m, "preset": pid_file}
                   for m in added if family in m]
    return summary, family_lines, gap_entries, None


def _gap_line(entry: dict) -> str:
    """Console rendering of one structured gap entry (wording unchanged)."""
    return (f"{entry['provider']}: + {entry['model']} "
            f"(in live catalog, missing from registry)")


def _write_json(payload: dict, dest: str) -> None:
    """Atomic JSON write: a torn file must never look like a clean scan."""
    tmp = f"{dest}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, dest)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--family", default="gpt-6.1-sol",
                    help="model-id substring to scan for (default gpt-6.1-sol)")
    ap.add_argument("--preset", default=None,
                    help="scan one preset id (default: every preset in data/catalogs)")
    ap.add_argument("--models", default=MODELS, metavar="PATH",
                    help="registry JSONL to diff against (default "
                         "data/tables/models.jsonl; point at a scratch copy to "
                         "prove the gap arm fires without touching the tables)")
    ap.add_argument("--output-json", default=None, metavar="PATH",
                    help="write structured gap entries as JSON to PATH "
                         "('-' writes JSON to stdout and the human report to "
                         "stderr)")
    args = ap.parse_args(argv)

    preset_paths = sorted(glob.glob(os.path.join(CATALOGS, "*.json")))
    if args.preset:
        preset_paths = [os.path.join(CATALOGS, f"{args.preset}.json")]
        if not os.path.exists(preset_paths[0]):
            print(f"no such preset: {args.preset}")
            return 2

    reg = registry_provider_models(args.models)
    family_rows = sorted((p, m) for p, models in reg.items()
                         for m in models if args.family in m)
    human: list[str] = [
        f"lane scan: family={args.family} presets={len(preset_paths)} "
        f"(read-only diff against {args.models}; writes nothing)",
        f"registry rows for family: {len(family_rows)} -> "
        + ", ".join(f"{p}/{m}" for p, m in family_rows),
    ]

    all_gaps: list[dict] = []
    preset_errors: list[str] = []
    for path in preset_paths:
        summary, family_lines, gaps, error = scan_preset(path, args.family, reg)
        human.append(summary)
        for fl in family_lines:
            human.append(f"  {fl}")
        all_gaps.extend(gaps)
        if error:
            preset_errors.append(error)

    human.append(f"gap count: {len(all_gaps)} (family={args.family})")
    human.append("GAP SUMMARY (for the foreman to file — nothing written by this scan):")
    if all_gaps:
        for g in all_gaps:
            human.append(f"  GAP: {_gap_line(g)}")
    else:
        human.append(f"  no {args.family} catalog-vs-registry gaps across "
                     f"{len(preset_paths)} presets")

    if args.output_json:
        payload = {
            "tool": "router_lane_scan",
            "scanned_at": _dt.datetime.now(_dt.timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"),
            "family": args.family,
            "presets_scanned": len(preset_paths),
            "registry_rows_for_family": len(family_rows),
            "models_jsonl": args.models,
            "gap_count": len(all_gaps),
            "gaps": all_gaps,
            "preset_errors": preset_errors,
        }
        if args.output_json == "-":
            print("\n".join(human), file=sys.stderr)
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print("\n".join(human))
            _write_json(payload, args.output_json)
            print(f"wrote {len(all_gaps)} gap entries -> {args.output_json}")
    else:
        print("\n".join(human))
        for e in preset_errors:
            print(f"  WARNING: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
