"""纯模型纠错试验的原创题。选模和训练共用题型，迁移使用不同题型。"""
from dataclasses import asdict, dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Case:
    key: str
    level: str
    family: str
    question: str
    answer: str
    proof: str


def make(family, k):
    if family == "radical":
        n = k * (k + 1)
        data = ("school", f"Solve sqrt(x+{n})=x over the reals. Give the sum of all real solutions.",
                k + 1, f"The right hand side requires x>=0. Squaring gives "
                f"(x-{k + 1})(x+{k})=0. The nonnegative root {k + 1} satisfies "
                "the original equation. The negative root violates x>=0.")
    elif family == "divisibility":
        data = ("school", f"How many integers between 1 and {12*k+5}, inclusive, "
                "are divisible by exactly one of 4 and 6?", 3*k + 1,
                f"Count multiples of 4 and of 6 separately. Multiples of lcm(4,6)=12 "
                f"are counted twice but must be excluded entirely, giving "
                f"({3*k+1})+({2*k})-2*({k})={3*k+1}.")
    elif family == "series":
        data = ("university", f"Sum the series from n=1 to infinity of 1/((n+{k})(n+{k+2})).",
                Fraction(1, 2)*(Fraction(1, k+1)+Fraction(1, k+2)),
                f"Split each summand as (1/(n+{k})-1/(n+{k+2}))/2. In the partial "
                f"sum only the first two positive terms and the last two negative terms "
                "remain. The last two tend to zero.")
    elif family == "variance":
        data = ("university", f"Let X and Y be independent with variances {k} and {k+2}. "
                "Find Cov(2X+Y, X-3Y).", -k-6,
                f"By bilinearity the covariance equals 2 Var(X)-3 Var(Y)-5 Cov(X,Y). "
                f"Independence makes the last term zero, yielding 2*{k}-3*({k+2}).")
    elif family == "weak-limit":
        data = ("graduate", f"In real l^2 with standard basis e_n, x_n={k}e_1+{k+2}e_n "
                "for n>=2. Find the squared norm of its weak limit and justify weak convergence.",
                k*k, f"For every y in l^2, y_n tends to zero. Hence the inner product "
                f"of x_n with y tends to {k} y_1, the pairing with {k}e_1. "
                f"The weak limit is {k}e_1 and its squared norm is {k*k}.")
    elif family == "tail-expectation":
        data = ("graduate", f"On (0,1) with Lebesgue probability let X_n={k}n on (0,1/n) "
                "and zero elsewhere. Find lim_(M->infinity) sup_(n>=1) E[|X_n| 1_(|X_n|>M)].",
                k, f"The expression is at most E|X_n|={k} for each n. For every finite M "
                f"choose n such that {k}n>M. The indicator then retains all the nonzero "
                f"mass and the expectation equals {k}. Thus the supremum is {k} for every M.")
    elif family == "rational-domain":
        data = ("school", f"For real x with x not equal to {k}, solve "
                f"(x^2-{k*k})/(x-{k})={2*k}. Give the number of solutions.", 0,
                f"For x different from {k} the quotient is x+{k}. Its only possible "
                f"solution is x={k}, which is outside the domain.")
    elif family == "matrix-trace":
        data = ("university", f"A real 4-by-4 matrix A has A^2={k}A and rank(A)=3. "
                "Find tr(A). Justify your answer even when A is not assumed symmetric.", 3*k,
                f"The polynomial t(t-{k}) annihilates A and has distinct roots. "
                f"So A is diagonalizable with eigenvalues 0 and {k}. The rank counts "
                f"three nonzero eigenvalues, giving trace {3*k}.")
    elif family == "essential-norm":
        data = ("graduate", f"Let I be the identity on infinite-dimensional l^2. Find "
                f"inf_K ||{k} I-K|| over compact linear operators K, in operator norm.", k,
                f"The choice K=0 gives upper bound {k}. The standard basis is weakly "
                "null and compact operators send it to a norm-null sequence. Thus "
                f"||({k}I-K)e_n|| tends to {k}, so every such operator norm is at least {k}.")
    else:
        raise ValueError(f"unknown family: {family}")
    level, question, answer, proof = data
    return Case(f"{family}-{k}", level, family, question, str(answer), proof)


def splits():
    families = ("radical", "divisibility", "series", "variance", "weak-limit", "tail-expectation")
    return {
        "train": [make(family, k) for k in (2, 4, 5) for family in families],
        "select": [make(family, 7) for family in families]
        + [make(family, 9) for family in families[::2]],
        "transfer": [make(family, k) for k in (3, 6)
                     for family in ("rational-domain", "matrix-trace", "essential-norm")],
    }


def serialise(rows):
    return [asdict(row) for row in rows]
