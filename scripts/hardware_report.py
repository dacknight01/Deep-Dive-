#!/usr/bin/env python3
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

def command_output(args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None

def main():
    ram_gb = None
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemTotal:"):
                ram_gb = round(int(line.split()[1]) / 1024 / 1024, 1)
                break
    gpu = []
    nvidia = command_output(["nvidia-smi","--query-gpu=name,memory.total","--format=csv,noheader"])
    if nvidia:
        gpu.append({"vendor":"NVIDIA","details":nvidia})
    lspci = command_output(["lspci"])
    if lspci:
        lines = [line for line in lspci.splitlines()
                 if any(x in line.lower() for x in ("vga","3d controller","display controller"))]
        if lines and not gpu:
            gpu = [{"vendor":"PCI","details":line} for line in lines]
    disk = shutil.disk_usage(Path.home())
    report = {
        "os":platform.platform(),"architecture":platform.machine(),
        "cpu":platform.processor() or command_output(
            ["bash","-lc","grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | xargs"]),
        "logical_cpu_count":os.cpu_count(),"ram_gb_approx":ram_gb,
        "gpu":gpu or "Not detected (could be integrated, unsupported, or missing lspci)",
        "home_disk_free_gb":round(disk.free / 1024**3, 1),
    }
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
