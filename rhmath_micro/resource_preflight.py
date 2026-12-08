"""单机训练前物理内存预检；不启动训练，不构成运行时硬限制。"""
import argparse
import json
import math
import platform
from pathlib import Path

GIB = 1024 ** 3

def linux_memory(text):
    """读取内核报告的物理内存及预计可用内存。"""
    fields = {}
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if sep and key in ("MemTotal", "MemAvailable"):
            parts = value.split()
            if len(parts) != 2 or parts[1] != "kB":
                raise ValueError("unexpected meminfo unit")
            fields[key] = int(parts[0]) * 1024
    return fields["MemTotal"], fields["MemAvailable"]

def snapshot():
    system = platform.system()
    if system == "Linux":
        return linux_memory(Path("/proc/meminfo").read_text(encoding="ascii"))
    if system == "Windows":
        import ctypes
        from ctypes import wintypes
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
                (key, ctypes.c_uint64) for key in ("ullTotalPhys", "ullAvailPhys",
                "ullTotalPageFile", "ullAvailPageFile", "ullTotalVirtual",
                "ullAvailVirtual", "ullAvailExtendedVirtual")]
        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(status)
        call = ctypes.WinDLL("kernel32", use_last_error=True).GlobalMemoryStatusEx
        call.argtypes = [ctypes.POINTER(MemoryStatus)]
        call.restype = wintypes.BOOL
        if not call(ctypes.byref(status)):
            raise OSError(ctypes.get_last_error(), "GlobalMemoryStatusEx failed")
        return int(status.ullTotalPhys), int(status.ullAvailPhys)
    raise OSError("memory snapshot unsupported on " + system)

def assess(total, available, planned_gib=7, reserve_gib=3):
    if type(total) is not int or type(available) is not int or not 0 <= available <= total or total <= 0:
        raise ValueError("invalid physical memory snapshot")
    if not all(math.isfinite(x) for x in (planned_gib, reserve_gib)) or not 0 < planned_gib <= 10 or not 3 <= reserve_gib <= 10:
        raise ValueError("planned increment must be 0..10 GiB, reserve 3..10 GiB")
    planned = math.ceil(planned_gib * GIB)
    reserve = math.ceil(reserve_gib * GIB)
    return dict(total_bytes=total, available_bytes=available, planned_bytes=planned,
                reserve_bytes=reserve, remaining_estimated_bytes=available-planned,
                allowed=available >= planned+reserve,
                scope="point-in-time host physical memory preflight; not a measured model peak or runtime enforcement")

# 两种任务分别估算：数据采用小批量串行处理；数学BF16 LoRA的Linux实测峰值约5.26GiB。
# 预算不是Windows实测峰值，运行时仍保留3GiB安全余量。
def portable_budget(kind):
    if kind=="train":return 6,3
    if kind in ("scan","prepare","freeze","private"):return 2,3
    raise ValueError("unknown portable task")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--planned-gib", type=float, default=7)
    p.add_argument("--reserve-gib", type=float, default=3)
    a = p.parse_args()
    try:
        total, available = snapshot()
        report = assess(total, available, a.planned_gib, a.reserve_gib)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps(dict(allowed=False, error=str(exc)), ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["allowed"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
