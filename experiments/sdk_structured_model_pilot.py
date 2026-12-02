"""Real pinned open-weight model paired feedback pilot, same SDK and oracle.

Interpret only bounded literal gate calls; NEVER execute arbitrary generated code.
Contract intent fixed outside model. Numeric vs named contract repair feedback.
This is not a general agent benchmark or human study.
"""
import json,random,sys,time,importlib.metadata as md
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qcontract import Circuit,ContractIR
from qcontract.sdk_workflow import bind

MODELS={
    "qwen3":("Qwen/Qwen2.5-Coder-3B-Instruct","d3a7bedd480bc27342f4336c71e86858b25df935"),
    "qwen05":("Qwen/Qwen2.5-Coder-0.5B-Instruct","bbf27711794f58ebd1796058f4280b53c32e19fc"),
    "qwen15":("Qwen/Qwen2.5-Coder-1.5B-Instruct","2e1fd397ee46e1388853d2af2c993145b0f1098a"),
}
GATES={"h":1,"x":1,"z":1,"s":1,"sdg":1,"t":1,"tdg":1,"cx":2}
TASKS=(
    ("bell-plus",2,"Prepare (|00>+|11>)/sqrt(2).",{"coherence":"XX","parity":"ZZ"},[("h",0),("cx",0,1)]),
    ("bell-minus",2,"Prepare (|00>-|11>)/sqrt(2).",{"coherence":"-XX","parity":"ZZ"},[("h",0),("cx",0,1),("z",0)]),
    ("bell-i",2,"Prepare (|00>+i|11>)/sqrt(2).",{"coherence":"XY","parity":"ZZ"},[("h",0),("cx",0,1),("s",0)]),
    ("ghz-minus",3,"Prepare (|000>-|111>)/sqrt(2).",{"coherence":"-XXX","pair01":"IZZ","pair12":"ZZI"},[("h",0),("cx",0,1),("cx",1,2),("z",0)]),
    ("graph-chain",3,"Prepare the graph state of a path on vertices 0,1,2 (all plus states then CZ on edges 0-1 and 1-2).",{"node0":"IZX","node1":"ZXZ","node2":"XZI"},[("h",0),("h",1),("h",2),("h",1),("cx",0,1),("h",1),("h",2),("cx",1,2),("h",2)]),
    ("product",3,"Prepare |1> on wire 2, |+> on wire 1, |0> on wire 0.",{"wire2":"-ZII","wire1":"IXI","wire0":"IIZ"},[("x",2),("h",1)]),
)
def require(ok,msg):
    if not ok:raise ValueError(msg)

def parse(text,n):
    # Only bounded JSON data, never eval or arbitrary generated Python.
    raw=text.strip()
    require(len(raw)<=4096,"output size")
    if raw.startswith("```"):
        lines=raw.splitlines()
        require(lines[0] in ("```","```json"),"JSON fence")
        end=next((i for i,l in enumerate(lines[1:],1) if l.strip()=="```"),None)
        require(end is not None,"unclosed fence")
        raw="\n".join(lines[1:end])
    else:
        # Decode one leading JSON value, allow trailing prose; no searching for
        # a favorable answer in multiple blocks, no correction of gate semantics.
        require(raw.startswith("["),"expected JSON array")
        value,_=json.JSONDecoder().raw_decode(raw)
        raw=json.dumps(value)
    ops=json.loads(raw)
    require(type(ops) is list and len(ops)<=32,"bounded operation array")
    result=[]
    for op in ops:
        require(type(op) is list and len(op)>=1 and type(op[0]) is str and op[0] in GATES,"gate")
        g,*w=op
        require(len(w)==GATES[g] and all(type(k) is int and 0<=k<n for k in w) and len(set(w))==len(w),"wires")
        result.append((g,*w))
    return result

def self_test():
    assert parse('[["h",0],["cx",0,1]]',2)==[("h",0),("cx",0,1)]
    assert parse('```json\n[["x",1]]\n```\nExplanation',2)==[("x",1)]
    for raw in ('[["h",true]]','[["cz",0,1]]','[["cx",0,0]]','[["x",3]]','import os','[["h",0]]'.replace("0","0.0")):
        try:parse(raw,2)
        except (ValueError,TypeError):pass
        else:raise AssertionError("invalid input admitted")

def state(n,ops):
    q=QuantumCircuit(n)
    for g,*w in ops:getattr(q,g)(*w)
    return np.asarray(Statevector.from_instruction(q).data)

def grade(text,n,properties,target):
    try:ops=parse(text,n)
    except (SyntaxError,ValueError,TypeError,RecursionError) as e:return {"valid":False,"correct":False,"feedback":str(e)[:200]}
    p=Circuit(n)
    for g,*w in ops:getattr(p,g)(*w)
    report=bind(ContractIR.states(n,**properties)).verify(p.snapshot())
    fidelity=float(abs(np.vdot(target,state(n,ops)))**2)
    correct=abs(fidelity-1)<1e-9
    require(not report.accepted or correct,"false contract acceptance")
    return {"valid":True,"correct":correct,"fidelity":fidelity,"accepted":report.accepted,"portable":report.portable_complete,"rows":[[r.name,r.verdict] for r in report.rows],"ops":ops}

def main():
    self_test()
    model_id,rev=MODELS[sys.argv[1]]
    torch.manual_seed(42);torch.set_num_threads(4)
    tok=AutoTokenizer.from_pretrained(model_id,revision=rev,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(model_id,revision=rev,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.bfloat16).eval()
    rows=[];rng=random.Random(42)
    for name,n,task,props,oracle in TASKS:
        target=state(n,oracle)
        # Independent Qiskit target plus SDK oracle positive control.
        sample=json.dumps(oracle)
        require(grade(sample,n,props,target)["accepted"],"invalid frozen task specification")
        prompt=task+"\nReturn a JSON array of operations only. Each entry is a list: gate name then literal wire indices. Allowed h,x,z,s,sdg,t,tdg,cx. Wires 0 through "+str(n-1)+". Little-endian ordering. CZ(a,b) is H(b), CX(a,b), H(b). Unrelated syntax example: [[\"x\",0]]. Required signed Pauli stabilizers: "+json.dumps(props)+". Do not write Python, imports or measurement. Output the single JSON array."
        def generate(messages):
            rendered=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
            inp=tok(rendered,return_tensors="pt",add_special_tokens=False);start=time.perf_counter_ns()
            with torch.inference_mode():out=model.generate(**inp,max_new_tokens=96,do_sample=False,pad_token_id=tok.eos_token_id)
            raw=tok.decode(out[0,inp["input_ids"].shape[1]:],skip_special_tokens=True)
            return {"completion":raw,"elapsed_ns":time.perf_counter_ns()-start,"grade":grade(raw,n,props,target)}
        initial=[{"role":"user","content":prompt}]
        first=generate(initial)
        arms=["scalar","contract"];rng.shuffle(arms)
        for arm in arms:
            attempts=[first]
            if not first["grade"]["correct"]:
                g=first["grade"]
                if not g["valid"]:feedback=g["feedback"]
                elif arm=="scalar":feedback="Independent target-state fidelity: "+str(round(g["fidelity"],8))+". Required fidelity is 1."
                else:feedback="Named mathematical contract verdicts: "+json.dumps(g["rows"])+". PASS established, FAIL refuted, UNSUPPORTED outside route. All required properties must PASS."
                msgs=initial+[{"role":"assistant","content":first["completion"]},{"role":"user","content":feedback+" Repair the circuit for the same target. Return only the JSON operation array."}]
                second=generate(msgs);second["feedback"]=feedback;attempts.append(second)
            rows.append({"task":name,"arm":arm,"attempts":attempts,"success":attempts[-1]["grade"]["correct"]})
        print(json.dumps({"task":name,"scalar":next(r["success"] for r in rows if r["task"]==name and r["arm"]=="scalar"),"contract":next(r["success"] for r in rows if r["task"]==name and r["arm"]=="contract")}),flush=True)
    summary={arm:sum(r["success"] for r in rows if r["arm"]==arm) for arm in ("scalar","contract")}
    out={"schema":"qcontract.structured-feedback-pilot/v1","model":model_id,"revision":rev,"tasks":len(TASKS),"first_success":sum(r["attempts"][0]["grade"]["correct"] for r in rows if r["arm"]=="scalar"),"first_admitted":sum(r["attempts"][0]["grade"]["valid"] for r in rows if r["arm"]=="scalar"),"eligible_math_repairs":sum(r["attempts"][0]["grade"]["valid"] and not r["attempts"][0]["grade"]["correct"] for r in rows if r["arm"]=="scalar"),"success":summary,"rows":rows,"versions":{m:md.version(m) for m in ("torch","transformers","qiskit","qcontract-p02-core-local")},"scope":"same SDK, same first generation, bounded JSON gate-list transport, scalar vs named contract feedback, one repair; API syntax bypassed intentionally; small public tasks, not general agent or productivity evaluation"}
    Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+"\n");print(json.dumps({"summary":summary,"first_success":out["first_success"],"tasks":len(TASKS),"first_admitted":out["first_admitted"],"eligible_math_repairs":out["eligible_math_repairs"]}))
if __name__=="__main__":main()
