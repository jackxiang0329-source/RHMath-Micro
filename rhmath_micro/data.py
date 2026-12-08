"""可复现、按数学问题分组的合成数据。"""
import hashlib
import random
import torch

VOCAB = "0123456789+-*x=?;A"
PAD, BOS, EOS = 0, 1, 2
CHARS = {c: i+3 for i,c in enumerate(VOCAB)}
REVERSE = {v:k for k,v in CHARS.items()}
VOCAB_SIZE = len(VOCAB)+3

def encode(s):
    return [CHARS[c] for c in s]

def split_of(key):
    n = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big") % 100
    return "test" if n < 10 else "val" if n < 20 else "train"

def example(rng):
    op = rng.choice(["+", "-", "*", "linear"])
    if op == "linear":
        a, x, b = rng.randint(1, 30), rng.randint(-99, 99), rng.randint(-99, 99)
        c = a*x+b
        # 相同数学方程固定归入同一数据分区。
        import math
        g = math.gcd(math.gcd(a, b), c)
        key = f"linear:{a//g}:{b//g}:{c//g}"
        return key, f"{a}*x{b:+d}={c};x=?A", str(x), op
    a, b = rng.randint(-999, 999), rng.randint(-999, 999)
    if op in ("+", "*"):
        a,b = sorted((a,b))
    answer = a+b if op=="+" else a-b if op=="-" else a*b
    return f"{op}:{a}:{b}", f"{a}{op}{b}=?A", str(answer), op

def generate(split, count, seed=42):
    if split not in {"train","val","test"} or count < 1:
        raise ValueError("invalid split/count")
    rng = random.Random(seed)
    rows, seen = [], set()
    while len(rows) < count:
        key, prompt, answer, op = example(rng)
        if key not in seen and split_of(key) == split:
            seen.add(key)
            rows.append((prompt, answer, op, key))
    return rows

def batch(rows, context):
    xs, ys = [], []
    for prompt, answer, _, _ in rows:
        p = [BOS]+encode(prompt)
        tokens = p+encode(answer)+[EOS]
        if len(tokens)-1 > context:
            raise ValueError("context too short")
        x = tokens[:-1]
        y = [-100]*(len(p)-1)+tokens[len(p):]
        xs.append(x+[PAD]*(context-len(x)))
        ys.append(y+[-100]*(context-len(y)))
    return torch.tensor(xs), torch.tensor(ys)
