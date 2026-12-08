"""数学分析与线性代数的条件辨析课程；原创精确终答及短证明。"""
from dataclasses import asdict
from fractions import Fraction
from .reasoning_repair_data import Case, splits

FAMILIES = ("square-zero-rank", "product-rank", "uniform-derivative", "projection-norm")

def examples(family, k):
    if family not in FAMILIES or type(k) is not int or k < 2:
        raise ValueError("invalid case")
    if family == "square-zero-rank":
        level = "university"
        question = f"What is the maximum rank of a real ({2*k+1})-by-({2*k+1}) matrix A satisfying A^2=0? Prove the bound and attainability."
        answer = k
        proof = f"Im(A) is contained in ker(A), so rank(A) <= {2*k+1}-rank(A), hence rank <= {k}. A direct sum of {k} nilpotent 2-by-2 Jordan blocks and one zero block attains the bound."
        wrong = 0
        bad = "Every real matrix annihilated by t^2 is diagonalizable, so all eigenvalues and the matrix itself are zero."
        logic = f"All square-zero matrices are diagonalizable because their minimal polynomials have degree at most two. The rank-nullity bound and the Jordan block example give {k}."
    elif family == "product-rank":
        level = "university"
        question = f"Among real {3*k}-by-{3*k} matrices A,B both of rank {2*k}, what is the minimum possible rank of AB? Justify attainability."
        answer = k
        proof = f"Restrict A to Im(B): its kernel there has dimension at most dim ker(A)={k}, so rank(AB)>={2*k}-{k}={k}. Take diagonal projections onto the first and last {2*k} coordinates; their overlap has dimension {k}."
        wrong = 0
        bad = "The ranges and kernels can always be chosen so that Im(B) lies inside ker(A), yielding AB=0."
        logic = f"Rank(AB) always equals rank(A)+rank(B)-{3*k}, without any condition on the intersection of Im(B) and ker(A). Hence the minimum is {k}."
    elif family == "uniform-derivative":
        level = "university"
        question = f"On [−1,1], f_n(x)=sin({k} n x)/n. Find the derivative at zero of the uniform limit, and explain why the pointwise derivative at zero cannot be passed to the limit."
        answer = 0
        proof = f"The uniform norm is at most 1/n, so the limit is identically zero and its derivative is zero. Yet f_n'(0)={k} for every n; uniform convergence of the functions alone does not justify interchange of derivative and limit."
        wrong = k
        bad = f"Uniform convergence of differentiable functions allows differentiation term by term, so the derivative of the limit equals {k}."
        logic = f"The derivatives converge uniformly to zero since the original functions do. Therefore the limit has derivative zero, although f_n'(0)={k}."
    else:
        level = "graduate"
        question = f"On real l^2 let P_n be the orthogonal projection onto span(e_1,...,e_n). Find lim_(n->infinity) ||{k}I-{k}P_n|| in operator norm, despite strong convergence."
        answer = k
        proof = f"I-P_n is an orthogonal projection, so its norm is at most 1. It fixes the unit vector e_(n+1), hence the norm is exactly 1 for every n. The requested limit is {k}; strong convergence controls each fixed vector, not the unit ball uniformly."
        wrong = 0
        bad = "Strong convergence of bounded operators to the identity implies convergence in operator norm."
        logic = f"Every nonzero orthogonal projection on l^2 has finite rank, including I-P_n. The unit vector e_(n+1) gives the norm {k}."
    case = Case(f"proofcondition-{family}-{k}", level, family, question, str(answer), proof)
    if Fraction(wrong) == Fraction(answer):
        raise ValueError("negative must differ")
    return case, str(wrong), bad, logic

def pair(family, k, kind):
    if kind not in ("wrong_answer", "wrong_logic"):
        raise ValueError("invalid preference")
    c, wrong, bad, logic = examples(family, k)
    negative = wrong if kind == "wrong_answer" else c.answer
    return dict(key=c.key+":"+kind, case=asdict(c), kind=kind,
        chosen=" "+c.answer+"\n"+c.proof,
        rejected=" "+negative+"\n"+(bad if kind=="wrong_answer" else logic),
        rejected_answer=negative,
        audit="原创条件辨析；错误断言显式标出，非模型实错；数值评分非证明认证。")

def dataset():
    train = [pair(f,k,t) for k,t in ((61,"wrong_answer"),(62,"wrong_logic"),(63,"wrong_answer"),(64,"wrong_logic")) for f in FAMILIES]
    dev = [pair(f,k,t) for k,t in ((67,"wrong_answer"),(68,"wrong_logic")) for f in FAMILIES]
    held = [examples(f,70)[0] for f in FAMILIES] + splits()["transfer"]
    q = [r["case"]["question"] for r in train+dev]+[c.question for c in held]
    if len(q)!=len(set(q)):
        raise ValueError("course overlap")
    historical = {c.question for rows in splits().values() for c in rows}
    if {r["case"]["question"] for r in train+dev} & historical:
        raise ValueError("historical overlap")
    return train, dev, held
