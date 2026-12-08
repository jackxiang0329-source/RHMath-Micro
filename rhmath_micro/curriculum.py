"""原创可验证数学课程数据；仅使用整数与有理数。"""
from fractions import Fraction
import hashlib
import random

def split(key):
    return ("dev" if int(hashlib.sha256(key.encode()).hexdigest(),16)%5==0 else "train")

def make(rng):
    k=rng.randrange(4)
    if k==0:
        a,b,c,d=rng.randint(-25,25),rng.randint(1,20),rng.randint(-25,25),rng.randint(1,20)
        u,v=sorted((Fraction(a,b),Fraction(c,d)))
        return ("fraction",f"fraction:{u}:{v}",f"计算有理数 ({u})+({v})。",str(u+v))
    if k==1:
        a,b,c,d=[rng.randint(-9,9) for _ in range(4)]
        if a*d-b*c==0:
            return None
        x,y=rng.randint(-15,15),rng.randint(-15,15)
        e,f=a*x+b*y,c*x+d*y
        # 按唯一解归组，防止同解方程跨训练/开发分区。
        return ("system",f"system:{x}:{y}",f"求方程组 ({a})x+({b})y={e}，({c})x+({d})y={f} 的解，按 x,y 顺序输出。",f"{x},{y}")
    if k==2:
        a,b,x=rng.randint(-20,20),rng.randint(-20,20),rng.randint(-20,20)
        if a==0:
            return None
        return ("derivative",f"derivative:{a}:{b}:{x}",f"设 f(x)=({a})x^2+({b})x+1，求 f'({x})。",str(2*a*x+b))
    a,b,l,r=rng.randint(-15,15),rng.randint(-15,15),rng.randint(-10,9),rng.randint(-9,10)
    if l>=r:
        return None
    return ("integral",f"integral:{a}:{b}:{l}:{r}",f"计算函数 ({a})x+({b}) 从 x={l} 到 x={r} 的定积分。",str(Fraction(a*(r*r-l*l),2)+b*(r-l)))

def generate(part,count,seed):
    if part not in ("train","dev") or count<1:
        raise ValueError("invalid data request")
    rng=random.Random(seed)
    rows={}
    for _ in range(max(10000,count*500)):
        row=make(rng)
        if row and split(row[1])==part:
            rows.setdefault(row[1],row)
            if len(rows)==count:
                return list(rows.values())
    raise ValueError("requested too many unique samples")

def normalize(answer):
    try:
        values=answer.strip().replace("，",",").split(",")
        if not 1<=len(values)<=2:
            return None
        return tuple(Fraction(v.strip()) for v in values)
    except (ValueError,ZeroDivisionError):
        return None

def correct(generated,expected):
    # 严格只接收最后的答案标记，不接受任意中间数字。
    if "答案：" not in generated:
        return False
    a=normalize(generated.rsplit("答案：",1)[-1])
    return a is not None and a==normalize(expected)
