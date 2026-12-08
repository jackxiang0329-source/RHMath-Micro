"""保守数学答案提取：格式和数学正确性分开，不执行模型文本。"""
import re
from .curriculum import normalize, correct

NUM = r"[+-]?\d+(?:/\d+|\.\d+)?"
PAIR = rf"{NUM}(?:\s*[,，]\s*{NUM})?"
def extract(text):
    text=text.strip().replace("−","-").replace("：",":")
    # 仅允许结尾处的完整答案；不从中间推导中猜测。
    text=re.sub(r"[。！!]+$","",text).strip()
    text=re.sub(r"\\(?:d?frac)\{([+-]?\d+)\}\{(\d+)\}",r"\1/\2",text)
    text=text.replace(r"\(","").replace(r"\)","").replace("$","").strip()
    boxed=re.search(r"\\boxed\{("+PAIR+r")\}$",text)
    if boxed:
        return normalize(boxed.group(1))
    pair=re.search(r"(?:^|\n|答案:\s*)x\s*=\s*("+NUM+r")\s*[,，]\s*y\s*=\s*("+NUM+r")$",text)
    if pair:
        return normalize(",".join(pair.groups()))
    direct=re.fullmatch(r"(?:答案:\s*)?("+PAIR+r")",text)
    if direct:
        return normalize(direct.group(1))
    terminal=re.search(r"=\s*("+PAIR+r")$",text)
    if terminal:
        return normalize(terminal.group(1))
    return None

def score(text,expected,truncated=False):
    parsed=extract(text)
    return {"format_correct":not truncated and correct(text,expected),
        "math_correct":not truncated and parsed is not None and parsed==normalize(expected),
        "parseable":parsed is not None,"truncated":truncated}
