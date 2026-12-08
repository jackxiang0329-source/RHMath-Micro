"""统一本地求解入口：受控文本、明确结构化数学任务、本地参考资料。"""
import argparse,json,time
from . import academic,academic_advanced,academic_text,routing,academic_extended,academic_high_text,academic_composite,academic_polynomial_proof,academic_proof_text,academic_general_proof,academic_linear_general,academic_sign_chart,academic_markov_general,academic_formula_input

BASE_OPERATIONS=frozenset(("polynomial_integral","polynomial_derivative","characteristic_polynomial","linear_system","least_squares","markov_stationary","quadratic_minimum","linear_ode","polynomial_division","polynomial_roots","rational_series","matrix_power"))

def solve_request(request,knowledge_db=None):
    start=time.perf_counter()
    def finish(r,route):
        # 核验仅针对具体结构化任务，不表示任意自然语言语义已证明。
        r=dict(r)
        r["route"]=route
        r["verification_scope"]="supported mathematical conditions only"
        r["elapsed_ms"]=(time.perf_counter()-start)*1000
        return r
    if not isinstance(request,dict):return finish(dict(status="unverified",source=None,reason="invalid request"),"none")
    if set(request)=={"operation","parameters"}:
        op=request["operation"]
        if not isinstance(op,str):return finish(dict(status="unverified",source=None,reason="invalid operation"),"none")
        try:
            if op in academic_formula_input.FIELDS:r=academic_formula_input.solve(op,request["parameters"])
            elif op in academic_markov_general.FIELDS:r=academic_markov_general.solve(op,request["parameters"])
            elif op in academic_sign_chart.FIELDS:r=academic_sign_chart.solve(op,request["parameters"])
            elif op in academic_linear_general.FIELDS:r=academic_linear_general.solve(op,request["parameters"])
            elif op in academic_general_proof.FIELDS:r=academic_general_proof.solve(op,request["parameters"])
            elif op in academic_polynomial_proof.FIELDS:r=academic_polynomial_proof.solve(op,request["parameters"])
            elif op in academic_composite.FIELDS:r=academic_composite.solve(op,request["parameters"])
            elif op in academic_extended.FIELDS:r=academic_extended.solve(op,request["parameters"])
            elif op in academic_advanced.FIELDS:r=academic_advanced.solve(op,request["parameters"])
            elif op in BASE_OPERATIONS:r=academic.solve(op,request["parameters"])
            else:raise ValueError("unsupported operation")
            return finish(r,"structured_tool")
        except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):return finish(dict(status="unverified",source=None,reason="unsupported or invalid mathematical conditions"),"structured_tool")
    if set(request)!={"question"} or not isinstance(request["question"],str) or not 1<=len(request["question"])<=6000:
        return finish(dict(status="unverified",source=None,reason="invalid question"),"none")
    q=request["question"]
    r=academic_text.answer(q)
    if r["status"]=="verified":return finish(r,"academic_text_tool")
    r=academic_high_text.answer(q)
    if r["status"]=="verified":return finish(r,"advanced_text_tool")
    r=academic_proof_text.answer(q)
    if r["status"]=="verified":return finish(r,"proof_or_composite_text_tool")
    r=academic_linear_general.text_answer(q)
    if r["status"]=="verified":return finish(r,"general_linear_text_tool")
    r=academic_sign_chart.text_answer(q)
    if r["status"]=="verified":return finish(r,"rational_inequality_text_tool")
    r=academic_formula_input.text_answer(q)
    if r["status"]=="verified":return finish(r,"formula_input_tool")
    r=routing.answer(q)
    if r["status"]=="verified_tool_fallback":return finish(r,"certificate_or_basic_tool")
    # 资料只作后续推理线索，绝不自动当作答案，不向任何远程模型发送。
    evidence=[]
    if knowledge_db is not None:
        from .knowledge_index import search
        try:evidence=search(knowledge_db,q,k=3)
        except (ValueError,OSError):pass
    return finish(dict(status="unverified",source=None,reason="requires further mathematical reasoning",
        reference_only=evidence,warning="retrieval does not verify an answer; no model called"),"retrieval_only" if evidence else "none")

def main():
    p=argparse.ArgumentParser()
    group=p.add_mutually_exclusive_group(required=True);group.add_argument("--question");group.add_argument("--request")
    p.add_argument("--knowledge-db")
    a=p.parse_args()
    try:
        if a.request is not None and len(a.request)>12000:raise ValueError("request too long")
        request={"question":a.question} if a.question is not None else json.loads(a.request)
        result=solve_request(request,a.knowledge_db)
    except (ValueError,TypeError,RecursionError):result=dict(status="unverified",source=None,reason="invalid request")
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
