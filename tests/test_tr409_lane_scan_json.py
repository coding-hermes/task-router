"""TR-409 — router_lane_scan.py must emit STRUCTURED gap entries to a JSON
destination, print an explicit gap count, and stay provably capable of firing.

The card's AC4 is a red-proof: the gap arm has to be shown to FIRE on a missing
registry row, not merely to run quietly. These tests own that pair — same
fixture, one row present (silent, gap_count 0) and the row dropped (gap_count 1)
— so the arm is proven in both directions without touching data/tables or the
network.

No live catalog is contacted: load_preset/fetch_catalog/normalize and the
importer subprocess are stubbed on the module's own namespace.
"""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), 'scripts'))
import router_lane_scan as rls  # noqa: E402


class _FakeRan:
    def __init__(self, stdout="diff: +1 row(s) changed\n"):
        self.stdout = stdout
        self.stderr = ""
        self.returncode = 0


class _FakeSubprocess:
    """Stand-in for the module's `subprocess` global (importer dry-run)."""

    @staticmethod
    def run(*args, **kwargs):
        return _FakeRan()


LIVE_CATALOG = {"fakeprov/sol-a": {}, "fakeprov/sol-b": {}}


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    """Scratch catalogs dir + stub catalog loader. Returns a helper."""
    catalogs = tmp_path / "catalogs"
    catalogs.mkdir()
    (catalogs / "fake.json").write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(rls, "CATALOGS", str(catalogs))
    monkeypatch.setattr(rls, "subprocess", _FakeSubprocess)
    monkeypatch.setattr(rls.rpi, "load_preset",
                        lambda name: {"catalog_url": "http://stub.invalid",
                                      "id": "fakeprov"})
    monkeypatch.setattr(rls.rpi, "fetch_catalog",
                        lambda url, ua: {"data": []})
    monkeypatch.setattr(rls.rpi, "normalize",
                        lambda catalog, preset: dict(LIVE_CATALOG))

    def write_registry(models):
        path = tmp_path / "models.jsonl"
        with open(path, "w", encoding="utf-8") as fh:
            for provider, model in models:
                fh.write(json.dumps({"provider": provider, "model": model}) + "\n")
        return str(path)

    return {"tmp_path": tmp_path, "write_registry": write_registry}


def _run(sandbox, models_path, out_path, capsys, family="sol"):
    rc = rls.main(["--preset", "fake", "--family", family,
                   "--models", models_path, "--output-json", out_path])
    return rc, capsys.readouterr()


def test_gap_entries_are_structured_and_counted(sandbox, capsys):
    """One live catalog id without a registry row -> one structured gap entry."""
    models = sandbox["write_registry"]([("fakeprov", "fakeprov/sol-a")])
    out = sandbox["tmp_path"] / "gaps.json"
    rc, captured = _run(sandbox, models, str(out), capsys)

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["gap_count"] == 1
    assert payload["gaps"] == [
        {"provider": "fakeprov", "model": "fakeprov/sol-b", "preset": "fake"}
    ]
    # AC3: the dry run prints the gap count.
    assert "gap count: 1" in captured.out
    assert "GAP: fakeprov: + fakeprov/sol-b" in captured.out


def test_red_proof_registered_row_suppresses_the_gap(sandbox, capsys):
    """Negative control for the test above: with the row present, no gap.

    Same fixture, only the registry row differs — so the pair proves the diff
    arm actually depends on the registry, not on the fixture being empty.
    """
    models = sandbox["write_registry"](
        [("fakeprov", "fakeprov/sol-a"), ("fakeprov", "fakeprov/sol-b")])
    out = sandbox["tmp_path"] / "gaps.json"
    rc, captured = _run(sandbox, models, str(out), capsys)

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["gap_count"] == 0
    assert payload["gaps"] == []
    assert "gap count: 0" in captured.out
    assert "no sol catalog-vs-registry gaps" in captured.out


def test_dash_destination_puts_json_on_stdout(sandbox, capsys):
    """`--output-json -` is pipe-safe: JSON on stdout, human report on stderr."""
    models = sandbox["write_registry"]([("fakeprov", "fakeprov/sol-a")])
    rc, captured = _run(sandbox, models, "-", capsys)

    assert rc == 0
    payload = json.loads(captured.out)  # stdout parses as JSON on its own
    assert payload["gap_count"] == 1
    assert "gap count: 1" in captured.err


def test_fetch_failure_is_fail_open_and_reported(sandbox, capsys, monkeypatch):
    """A dead catalog must not crash the lane; the failure rides in the payload."""
    def boom(url, ua):
        raise RuntimeError("catalog unreachable")

    monkeypatch.setattr(rls.rpi, "fetch_catalog", boom)
    models = sandbox["write_registry"]([("fakeprov", "fakeprov/sol-a")])
    out = sandbox["tmp_path"] / "gaps.json"
    rc, captured = _run(sandbox, models, str(out), capsys)

    assert rc == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["gap_count"] == 0
    assert payload["gaps"] == []
    assert payload["preset_errors"], "the fetch failure must be named in the payload"
    assert "catalog unreachable" in payload["preset_errors"][0]


def test_unknown_preset_still_exits_2(sandbox, capsys):
    rc = rls.main(["--preset", "nope", "--models",
                   sandbox["write_registry"]([])])
    assert rc == 2
    assert "no such preset: nope" in capsys.readouterr().out


def test_registry_loader_reads_alternate_path_and_skips_blank_lines(tmp_path):
    path = tmp_path / "m.jsonl"
    path.write_text('{"provider": "p", "model": "m1"}\n\n'
                    '{"provider": "p", "model": "m2"}\n', encoding="utf-8")
    reg = rls.registry_provider_models(str(path))
    assert reg == {"p": {"m1", "m2"}}
