"""六类证书偏好数据：保留结构相同但数学错误的困难负例。"""
import hashlib
import json
import random
from .certificates import balanced as algebra_data
from .graph_certificates import balanced as graph_data
from .reward_data import corrupt,reward

SCHEMAS={
    "bezout":"[d,s,t]",
    "crt":"[x,M]",
    "polynomial":"[[Q的四个系数],[R的两个系数]]",
    "matrix_inverse":"[D,[B的四个元素]]",
    "shortest_path":'{"path":[顶点序列],"potential":[各顶点势函数]}',
    "max_flow":'{"flow":[按边顺序的流量],"cut":[源侧顶点]}',
}

def shape(obj):
    if isinstance(obj,dict): return ("dict",tuple((k,shape(v)) for k,v in sorted(obj.items())))
    if isinstance(obj,list): return ("list",tuple(shape(v) for v in obj))
    return type(obj).__name__

def dump(cert):
    return json.dumps(cert,ensure_ascii=False,sort_keys=True,separators=(",",":"))

def hard_pairs(part,n,seed):
    rows=algebra_data(part,n,seed)+graph_data(part,n,seed)
    result=[]
    for row in rows:
        good=row["certificate"]
        good_text=dump(good)
        bad=[x for x in corrupt(row) if shape(x)==shape(good) and not reward(row,x)]
        if not bad: raise ArithmeticError("no shape-preserving negative")
        distance=min(abs(len(dump(x))-len(good_text)) for x in bad)
        bad=[x for x in bad if abs(len(dump(x))-len(good_text))==distance]
        i=int(hashlib.sha256(row["key"].encode()).hexdigest(),16)%len(bad)
        result.append(dict(row,chosen="证书："+good_text,rejected="证书："+dump(bad[i])))
    random.Random(seed).shuffle(result)
    return result

def parse_answer(text):
    if not isinstance(text,str) or len(text)>20000: return None
    lines=text.strip().splitlines()
    if not lines: return None
    line=lines[-1].strip()
    if line.startswith("证书："): line=line[len("证书："):]
    # 接受无标记的完整末行 JSON；不猜测中间数字或执行文本。
    try: return json.loads(line)
    except (ValueError,TypeError,RecursionError): return None

def assess(row,text,truncated=False):
    cert=parse_answer(text)
    return bool(not truncated and cert is not None and reward(row,cert))
