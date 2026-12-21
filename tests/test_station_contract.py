"""Exercise the customer station CLI in isolated checkouts and a simulated OpcOS installation."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/station_resolve.py")
MANIFEST = "workspace.station.json"
SLOTS = {
    "portfolio": "01_CUSTOMER_PORTFOLIO",
    "onboarding": "02_CUSTOMER_ONBOARD",
    "support": "03_CUSTOMER_SUPPORT",
    "retention": "04_CUSTOMER_RETENTION",
    "churn": "05_CUSTOMER_CHURN",
    "training": "06_CUSTOMER_TRAINING",
    "feedback": "07_CUSTOMER_FEEDBACK",
    "analytics": "08_CUSTOMER_ANALYTICS",
    "meetings": "99_MEETING_NOTES",
    "state": ".station",
}
GROUPS = [path for key, path in SLOTS.items() if key != "state"]


def test_resolver_matches_template():
    source = (ROOT / SCRIPT).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(source).hexdigest() == "10c4f71358dcaaba2dc142847fbcf86d085f7771c98a69d5d7689aa3ff6ff91d"


def test_customer_manifest():
    doc = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    assert doc["clients"] is True
    assert doc == {
        "version": 2,
        "repo_key": "agent-customer-team",
        "station_env": "WS_AGENT_CUSTOMER_TEAM",
        "area_id": "customer_workspace",
        "station_kind": "department",
        "clients": True,
        "slots": {key: {"path": path} for key, path in SLOTS.items()},
        "standalone_scaffold": GROUPS,
    }


@pytest.fixture
def plugin(tmp_path):
    repo = tmp_path / "plugin"
    (repo / "scripts").mkdir(parents=True)
    shutil.copyfile(ROOT / SCRIPT, repo / SCRIPT)
    shutil.copyfile(ROOT / MANIFEST, repo / MANIFEST)
    return repo


def run_cli(repo, *args, env=None):
    # Never inherit the host's OPCOS_* or WS_* settings, including per-slot overrides.
    clean = {key: os.environ[key] for key in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "TMPDIR") if key in os.environ}
    return subprocess.run(
        [sys.executable, "-B", str(repo / SCRIPT), *args],
        cwd=repo.parent, env=clean | {"PYTHONIOENCODING": "utf-8"} | (env or {}),
        capture_output=True, encoding="utf-8", timeout=60,
    )


def assert_error(result, code, exit_code=2):
    assert result.returncode == exit_code, result.stderr
    assert result.stderr.startswith(code + ":"), result.stderr
    assert result.stdout == ""


def assert_path(result, expected):
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [str(expected)]
    assert expected.is_dir()


@pytest.mark.parametrize("field,value,error", [
    ("slots", None, "WS_BAD_MANIFEST"),
    ("support", "absolute", "WS_BAD_MANIFEST"),
    ("support", "../outside", "WS_BAD_MANIFEST"),
    ("support", "duplicate", "WS_BAD_MANIFEST"),
    ("version", 99, "WS_BAD_MANIFEST"),
    ("station_kind", "unknown", "WS_BAD_MANIFEST"),
    ("standalone_scaffold", ["03_CUSTOMER_SUPPORT", "../outside"], "WS_BAD_MANIFEST"),
    ("standalone_scaffold", ["03_CUSTOMER_SUPPORT", "_CONFIDENTIAL"], "WS_SLOT_FORBIDDEN"),
])
def test_rejects_manifest_mutations_before_writing(plugin, tmp_path, field, value, error):
    manifest = plugin / MANIFEST
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    if field == "slots":
        del doc[field]
    elif field == "support":
        doc["slots"][field]["path"] = tmp_path.as_posix() if value == "absolute" else value
    else:
        doc[field] = value
    raw = json.dumps(doc)
    if value == "duplicate":
        raw = raw.replace('"support":', '"support": {"path": "other"}, "support":', 1)
    manifest.write_text(raw, encoding="utf-8")
    station = tmp_path / "station"
    assert_error(run_cli(plugin, "init", "--station", station), error)
    assert not station.exists()
    assert not (tmp_path / "outside").exists()


def test_init_preserves_frame_and_resolves_all_slots(plugin, tmp_path):
    station = tmp_path / "local station"
    station.mkdir()
    config = station / "station.json"
    frame = {"repo": "agent-customer-team", "dept": "05", "clients": True, "map_version": 3}
    config.write_text(json.dumps(frame), encoding="utf-8")
    assert_path(run_cli(plugin, "init", "--station", station), station)
    merged = json.loads(config.read_text(encoding="utf-8"))
    assert {key: merged[key] for key in frame} == frame
    assert merged["clients"] is True
    assert merged["slots"] == {key: {"path": path} for key, path in SLOTS.items()}
    assert {p.name for p in station.iterdir()} == {*GROUPS, "station.json"}
    assert_error(run_cli(plugin, "slot", "state", "--station", station), "WS_SLOT_MISSING", 3)
    assert not (station / ".station").exists()
    for key, path in SLOTS.items():
        flags = ["--ensure"] if key == "state" else []
        assert_path(run_cli(plugin, "slot", key, "--station", station, *flags), station / path)


def test_local_support_override_must_stay_inside_station(plugin, tmp_path):
    station = tmp_path / "station"
    station.mkdir()
    config = station / "station.json"
    for path in ("custom/support", "../outside"):
        config.write_text(json.dumps({"slots": {"support": {"path": path}}}), encoding="utf-8")
        result = run_cli(plugin, "slot", "support", "--ensure", "--station", station)
        if path == "custom/support":
            assert_path(result, station / path)
        else:
            assert_error(result, "WS_SLOT_OUTSIDE_STATION")
    assert not (station / SLOTS["support"]).exists()
    assert not (tmp_path / "outside").exists()


def fake_opcos(root):
    resolver = root / "system/operations/lib/ws_resolve.py"
    resolver.parent.mkdir(parents=True)
    resolver.write_text(
        """import os
import sys
from pathlib import Path

command, repo, *args, flag, manifest = sys.argv[1:]
assert repo == "agent-customer-team"
assert flag == "--manifest" and Path(manifest) == Path.cwd() / "plugin/workspace.station.json"
station = Path(os.environ["OPCOS_ROOT"]) / "managed/05_CUSTOMER"
if command == "station":
    assert not args
    print(station)
else:
    assert command == "slot" and args[:2] == ["support", "--path-only"]
    if args[2:]:
        assert args[2:] == ["--client", "demo-client"]
        station = station / "_PROJECTS" / args[3]
    print(station / "03_CUSTOMER_SUPPORT")
""", encoding="utf-8",
    )
    return root / "managed/05_CUSTOMER"


@pytest.mark.parametrize("mode", ["checkout", "standalone", "opcos"])
@pytest.mark.parametrize("client", [None, "demo-client"])
def test_support_only_created_on_request(plugin, tmp_path, mode, client):
    if mode == "opcos":
        station = fake_opcos(tmp_path)
        env = {"OPCOS_ROOT": str(tmp_path)}
    elif mode == "standalone":
        station = tmp_path / "local station"
        env = {"WS_AGENT_CUSTOMER_TEAM": str(station)}
    else:
        (plugin / ".git").mkdir()
        station = plugin / "workspaces"
        env = {}
    args = ["slot", "support"]
    if client:
        args.extend(["--client", client])
    parent = station / "_PROJECTS" / client if client else station
    assert_error(run_cli(plugin, *args, env=env), "WS_SLOT_MISSING", 3)
    assert not station.exists()
    assert_path(run_cli(plugin, *args, "--ensure", env=env), parent / SLOTS["support"])
    if client:
        assert not (station / SLOTS["support"]).exists()


def test_installed_plugin_never_writes_to_cache(plugin, tmp_path):
    cache = tmp_path / ".claude/plugins/cache/customer"
    shutil.copytree(plugin, cache)
    before = set(cache.rglob("*"))
    for flags in ([], ["--station", cache / "data"]):
        result = run_cli(cache, "slot", "support", "--ensure", *flags)
        assert_error(result, "WS_STATION_UNSET", 3)
        assert set(cache.rglob("*")) == before
