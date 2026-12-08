"""有限 LaTeX/教材记号转受控多项式表达式；不执行代码、不猜测函数语义。"""
import re
import unicodedata

SUPERSCRIPT=str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹","0123456789")
COMMANDS={"cdot":"*","times":"*","left":"","right":"",",":"",";":"","!":""}
def normalize(text,variables="x"):
    if not isinstance(text,str) or not 1<=len(text)<=360:raise ValueError("notation length")
    text=re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+",lambda m:"^"+m[0].translate(SUPERSCRIPT),text)
    text=unicodedata.normalize("NFKC",text).replace("−","-").replace("×","*").replace("·","*").strip()
    if text.startswith("$") and text.endswith("$") and not text.startswith("$$"):text=text[1:-1]
    if "$" in text:raise ValueError("unsupported math delimiter")
    i=0;count=0
    def group(depth):
        nonlocal i
        while i<len(text) and text[i].isspace():i+=1
        if i>=len(text) or text[i]!="{":raise ValueError("explicit LaTeX group required")
        i+=1
        value=scan(depth+1,True)
        return value
    def scan(depth,braced=False):
        nonlocal i,count
        if depth>10:raise ValueError("notation nesting")
        out=[]
        while i<len(text):
            ch=text[i];i+=1;count+=1
            if count>400:raise ValueError("notation budget")
            if ch=="}":
                if not braced:raise ValueError("unmatched brace")
                return "".join(out)
            if ch=="{":
                out.append("("+scan(depth+1,True)+")");continue
            if ch=="\\":
                m=re.match(r"[A-Za-z]+|[,;!]",text[i:])
                if not m:raise ValueError("unknown LaTeX escape")
                cmd=m[0];i+=len(cmd)
                if cmd in ("frac","dfrac","tfrac"):
                    a=group(depth);b=group(depth)
                    out.append("(("+a+")/("+b+"))")
                elif cmd in COMMANDS:out.append(COMMANDS[cmd])
                else:raise ValueError("unsupported LaTeX command")
                continue
            if ch.isspace():
                # 保留空格直到词法分析，不能把 1 2 合成 12。
                out.append(" ");continue
            if ch in variables or ch in "0123456789+-*/^()":out.append(ch)
            else:raise ValueError("unsupported notation")
        if braced:raise ValueError("unclosed group")
        return "".join(out)
    expanded=scan(0)
    pat=re.compile(r"\d+|["+re.escape(variables)+r"]|\*\*|[+\-*/^()]")
    tokens=[];pos=0
    while pos<len(expanded):
        if expanded[pos].isspace():pos+=1;continue
        m=pat.match(expanded,pos)
        if not m:raise ValueError("invalid token")
        tokens.append(m[0]);pos=m.end()
    if not tokens or len(tokens)>140:raise ValueError("token budget")
    # x^{2} → x**2, but reject nonliteral exponent groups later in AST parser.
    normalized=[];j=0
    while j<len(tokens):
        t=tokens[j]
        if t in ("^","**") and tokens[j+1:j+2]==["("] and j+3<len(tokens) and tokens[j+2].isdigit() and tokens[j+3]==")":
            normalized.extend(["**",tokens[j+2]]);j+=4;continue
        normalized.append("**" if t=="^" else t);j+=1
    out=[]
    for t in normalized:
        if out:
            prev=out[-1]
            left=prev.isdigit() or prev in variables or prev==")"
            right=t.isdigit() or t in variables or t=="("
            if left and right:
                if t.isdigit():raise ValueError("ambiguous adjacent number")
                # 不自动重解释 1/2x：此类教材写法存在括号歧义。
                if len(out)>=2 and out[-2]=="/" and prev.isdigit():raise ValueError("ambiguous implicit product after division")
                out.append("*")
        out.append(t)
    result="".join(out)
    if len(result)>480:raise ValueError("normalized length")
    return result
