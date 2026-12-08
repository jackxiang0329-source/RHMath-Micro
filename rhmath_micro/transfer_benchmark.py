"""独立于训练模板的原创开发评测；不是秘密盲测。"""
from fractions import Fraction
import math
import re
import json

# 题目仅用于评测，不导入课程训练注册表。答案为精确整数或有理数。
ROWS=[
 ("N01","数论","满足 n>0 且 n 整除 2026、n+1 整除 2025 的整数 n 有多少个？","1"),
 ("N02","数论","求最小正整数 k，使 7^k 除以 100 的余数为 1。","4"),
 ("N03","数论","1 到 1000 中，与 30 互素的整数有多少个？","266"),
 ("N04","数论","求 100! 末尾恰有多少个连续的零。","24"),
 ("C01","组合","在 1 到 10 中选取三个不同整数，且任意两个不相邻，共有多少种选法？","56"),
 ("C02","组合","由 4 个 0 和 4 个 1 构成的长度 8 字符串中，任意前缀的 1 的数量均不超过 0 的数量，共有多少个？","14"),
 ("C03","组合","8 个不同的人中有 3 对指定的不相交搭档。排成一行，要求这 3 对搭档中没有任何一对相邻，共有多少种排列？","17760"),
 ("C04","组合","将 7 个相同的球放入 3 个有编号的盒子，每个盒子至少 1 个且至多 4 个，共有多少种放法？","12"),
 ("A01","代数","已知 x+y=5，xy=3，求 x^5+y^5 的值。","1475"),
 ("A02","代数","设 x,y 为正实数且 xy=16，求 (x+1)(y+1) 的最小值。","25"),
 ("A03","代数","多项式 x^10+x^5+1 除以 x^2+x+1 的余式，求余式在 x=2 时的值。","0"),
 ("A04","代数","实数 a,b,c 满足 a+b+c=0，a²+b²+c²=14，abc=6，求 a^4+b^4+c^4。","98"),
 ("L01","线性代数","3 阶矩阵对角元均为 5，其他元素均为 2，求其行列式。","81"),
 ("L02","线性代数","实矩阵 A 满足 A²=A 且为 5 阶矩阵，迹为 3，求 A 的秩。","3"),
 ("L03","线性代数","求矩阵 [[1,2,3],[2,4,6],[0,1,1]] 的秩。","2"),
 ("L04","线性代数","3 阶矩阵 A 的行列式为 -2，求 det(3A 的转置) 的值。","-54"),
 ("P01","概率","从 1,2,3,4,5 不放回随机抽取两个数，求两数之积为偶数的概率。","7/10"),
 ("P02","概率","公平硬币连续抛掷 5 次，求恰有 3 次正面且第一次为正面的概率。","3/16"),
 ("P03","概率","均匀独立地抛两枚六面骰子，已知点数之和为偶数，求两骰点数相等的条件概率。","1/3"),
 ("P04","概率","随机排列 1,2,3,4，求没有任何元素处在原位置的概率。","3/8"),
 ("S01","分析","函数 f(x)=x^3-3x 在闭区间 [-2,2] 上的最大值是多少？","2"),
 ("S02","分析","求定积分 ∫_0^1 (x-x^2)^2 dx 的精确值。","1/30"),
 ("S03","分析","设 a_1=1 且 a_(n+1)=a_n+2n+1，求前 10 项的和。","385"),
 ("S04","分析","求级数 Σ_(n=1)^∞ 1/[n(n+2)] 的和。","3/4"),
]

def rational(text):
    if not isinstance(text,str) or len(text)>100: return None
    text=text.strip().replace("−","-")
    if not re.fullmatch(r"[+-]?\d+(?:/\d+|\.\d+)?",text): return None
    try:return Fraction(text)
    except (ValueError,ZeroDivisionError):return None

def extract(text):
    if not isinstance(text,str) or len(text)>20000:return None
    lines=text.strip().splitlines()
    if not lines:return None
    last=lines[-1].strip().replace("：",":").rstrip("。")
    if last.startswith("答案:"):last=last[3:].strip()
    last=last.strip("$").strip()
    last=re.sub(r"\\boxed\{([+-]?\d+(?:/\d+)?)\}",r"\1",last)
    last=re.sub(r"\\(?:d?frac)\{([+-]?\d+)\}\{(\d+)\}",r"\1/\2",last)
    return rational(last)

def check(text,expected,truncated=False):
    ans=extract(text)
    return not truncated and ans is not None and ans==Fraction(expected)

def dataset():
    return [dict(id=i,topic=t,question=q,expected=a) for i,t,q,a in ROWS]

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--questions-only",action="store_true")
    a=p.parse_args()
    for r in dataset():
        if a.questions_only:r.pop("expected")
        print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
