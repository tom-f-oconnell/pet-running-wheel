"""Optional: slice the print plates with PrusaSlicer to check they fit the
bed and to get print time and filament estimates.

PrusaSlicer is not needed to build the parts.  ``setup.sh`` unpacks the
Ubuntu package into ``.tools/prusaslicer`` if it can; any other PrusaSlicer
2.6+ on the PATH works too.  The printer, print and filament settings come
straight from PrusaSlicer's own Prusa Research profile bundle, so the numbers
are what the slicer would tell you for an Original Prusa i3 MK3S.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / ".tools" / "prusaslicer"

PRINTER = "Original Prusa i3 MK3S & MK3S+"
PRINT = "0.20mm SPEED @MK3"
FILAMENT = "Prusament PETG"


def find() -> tuple[list[str], dict, Path] | None:
    """(command, environment, profile bundle) or None if PrusaSlicer is absent."""
    env = dict(os.environ)
    local_bin = LOCAL / "usr" / "bin" / "prusa-slicer"
    if local_bin.exists():
        libs = [str(LOCAL / "usr" / "lib" / "x86_64-linux-gnu"), str(LOCAL / "usr" / "lib")]
        env["LD_LIBRARY_PATH"] = ":".join(libs + [env.get("LD_LIBRARY_PATH", "")])
        bundle = LOCAL / "usr" / "share" / "PrusaSlicer" / "profiles" / "PrusaResearch.ini"
        return [str(local_bin)], env, bundle
    exe = shutil.which("prusa-slicer") or shutil.which("PrusaSlicer")
    if exe:
        for cand in (
            Path(exe).resolve().parent.parent / "share" / "PrusaSlicer" / "profiles" / "PrusaResearch.ini",
            Path("/usr/share/PrusaSlicer/profiles/PrusaResearch.ini"),
        ):
            if cand.exists():
                return [exe], env, cand
    return None


def _parse_bundle(path: Path) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("[") and line.rstrip().endswith("]"):
            cur = sections.setdefault(line.strip()[1:-1], {})
            continue
        if cur is not None and "=" in line:
            k, _, v = line.partition("=")
            cur[k.strip()] = v.strip()
    return sections


def _resolve(sections, kind: str, name: str) -> dict[str, str]:
    sec = sections[f"{kind}:{name}"]
    out: dict[str, str] = {}
    for parent in [x.strip() for x in sec.get("inherits", "").split(";") if x.strip()]:
        out.update(_resolve(sections, kind, parent))
    out.update({k: v for k, v in sec.items() if k != "inherits"})
    return out


def config(found, printer=PRINTER, print_=PRINT, filament=FILAMENT, overrides=None) -> dict[str, str]:
    cmd, env, bundle = found
    defaults_path = ROOT / "out" / ".slicer_defaults.ini"
    defaults_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd + ["--save", str(defaults_path)], env=env, capture_output=True, timeout=120, check=True)
    cfg: dict[str, str] = {}
    for line in defaults_path.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            cfg[k.strip()] = v.strip()
    secs = _parse_bundle(bundle)
    for kind, name in (("printer", printer), ("print", print_), ("filament", filament)):
        for k, v in _resolve(secs, kind, name).items():
            if k in cfg:
                cfg[k] = v
    cfg["printer_settings_id"] = printer
    cfg["print_settings_id"] = print_
    cfg["filament_settings_id"] = filament
    cfg.update(overrides or {})
    return cfg


def write_ini(cfg: dict[str, str], path: Path) -> Path:
    path.write_text("".join(f"{k} = {v}\n" for k, v in sorted(cfg.items())))
    return path


_TIME = re.compile(r"estimated printing time \(normal mode\) = (.+)")
_GRAMS = re.compile(r"filament used \[g\] = ([\d.]+)")


def _seconds(text: str) -> int:
    total = 0
    for num, unit in re.findall(r"(\d+)([dhms])", text):
        total += int(num) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
    return total


def slice_3mf(found, ini: Path, model: Path, gcode: Path) -> dict:
    """Slice a plate (keeping the positions in the 3MF).  Returns time,
    filament and any error text."""
    cmd, env, _ = found
    run = subprocess.run(
        cmd + ["--export-gcode", "--dont-arrange", "--load", str(ini), "-o", str(gcode), str(model)],
        env=env,
        capture_output=True,
        text=True,
        timeout=3600,
    )
    res = {"ok": run.returncode == 0 and gcode.exists(), "log": (run.stdout + run.stderr)[-2000:]}
    if res["ok"]:
        tail = gcode.read_bytes()[-60000:].decode("utf-8", "replace")
        m = _TIME.search(tail)
        g = _GRAMS.search(tail)
        res["time_s"] = _seconds(m.group(1)) if m else None
        res["time_text"] = m.group(1).strip() if m else "?"
        res["filament_g"] = float(g.group(1)) if g else None
    return res
