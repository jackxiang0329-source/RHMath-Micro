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
