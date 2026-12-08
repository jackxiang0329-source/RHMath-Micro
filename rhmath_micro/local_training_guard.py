"""低内存本地训练的软停止策略和吞吐量时间估计。"""
import math
from .resource_preflight import GIB

def stop_reason(elapsed, max_seconds, available, disk_free):
    if not math.isfinite(elapsed) or elapsed < 0 or not 60 <= max_seconds <= 3600:
        raise ValueError("session budget")
    if type(available) is not int or type(disk_free) is not int or min(available,disk_free)<0:
        raise ValueError("invalid resource measurement")
    if available < 3*GIB:
        return "low_memory"
    if disk_free < 5*GIB:
        return "low_disk"
    if elapsed >= max_seconds:
        return "time_budget"
    return None

def estimate_hours(target_tokens, observed_tokens, observed_seconds):
    if type(target_tokens) is not int or type(observed_tokens) is not int or min(target_tokens,observed_tokens)<=0 or not math.isfinite(observed_seconds) or observed_seconds<=0:
        raise ValueError("positive measured workload required")
    return target_tokens*observed_seconds/observed_tokens/3600


def runtime_reason(output,stop_file=None):
    """协作软停止：先检查物理内存、进程工作集、磁盘和可用温度，再接受用户暂停。"""
    import shutil
    from pathlib import Path
    from .resource_preflight import snapshot
    try:
        import psutil
        _,available=snapshot()
        if available<3*GIB:return "low_memory"
        if psutil.Process().memory_info().rss>10*GIB:return "process_rss"
        if shutil.disk_usage(output).free<5*GIB:return "low_disk"
        # 仅 Linux 等有可识别核心传感器的环境；Windows 缺失不假装有温度保护。
        sensors=getattr(psutil,"sensors_temperatures",None)
        if sensors:
            readings=sensors()
            for key in ("coretemp","k10temp","zenpower"):
                for entry in readings.get(key,()):
                    if entry.current is not None and entry.current>=80:return "temperature"
        if stop_file and Path(stop_file).exists():return "user_stop"
        return None
    except (ImportError,OSError,ValueError,KeyError):
        return "resource_snapshot_failed"
