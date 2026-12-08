"""对生成末行 JSON 证书评分；不执行模型输出。"""
import json
from .certificates import verify

def score(text,row,truncated=False):
    lines=text.strip().splitlines()
    if not lines or len(text)>20000: return False
    last=lines[-1].strip()
    if not last.startswith("证书："): return False
    try:
        cert=json.loads(last[len("证书："):])
        return not truncated and verify(row["topic"],row["problem"],cert)
    except (ValueError,TypeError,RecursionError,OverflowError):
        return False
