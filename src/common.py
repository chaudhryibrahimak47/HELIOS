"""Project paths, configuration and atomic artifact writing."""

import json
import os
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"


def config(name):
    with (ROOT / "config" / f"{name}.toml").open("rb") as handle:
        return tomllib.load(handle)


def atomic(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    write(temp)
    temp.replace(path)


def save_json(path, obj):
    atomic(path, lambda p: p.write_text(json.dumps(obj, indent=2), encoding="utf-8"))


def save_table(relative, frame, index=False):
    path = RESULTS / relative
    if path.suffix == ".parquet":
        atomic(path, lambda p: frame.to_parquet(p, index=index))
    else:
        atomic(path, lambda p: frame.to_csv(p, index=index))


def hardware():
    import shutil
    import subprocess

    memory, available = None, None
    if os.name == "nt":
        import ctypes

        status = (ctypes.c_ulonglong * 8)()
        status[0] = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(status):
            memory, available = status[1], status[2]
    elif hasattr(os, "sysconf"):
        memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    gpu = None
    if shutil.which("nvidia-smi"):
        try:
            gpu = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                capture_output=True, text=True, timeout=5, check=True,
            ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return {"logical_cpus": os.cpu_count(), "memory_bytes": memory,
            "available_memory_bytes": available, "nvidia_gpu": gpu}
