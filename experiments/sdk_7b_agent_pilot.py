"""Real pinned open-weight model paired feedback pilot, same SDK and oracle.

Interpret only bounded literal gate calls; NEVER execute arbitrary generated code.
Contract intent fixed outside model. Numeric vs named contract repair feedback.
This is not a general agent benchmark or human study.
"""
import json,random,sys,time,importlib.metadata as md
from pathlib import Path
import numpy as np
from llama_cpp import Llama
from huggingface_hub import hf_hub_download
import hashlib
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

MODEL="Qwen/Qwen2.5-Coder-7B-Instruct-GGUF"
REVISION="13fb94bfda8c8cf22497dc57b78f391a9acb426a"
FILE="qwen2.5-coder-7b-instruct-q4_k_m.gguf"
SHA256="509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c"

def main():
    self_test()
    mode,out=sys.argv[1:]
    require(mode in ("one-repair","iterative"),"mode")
    path=hf_hub_download(MODEL,FILE,revision=REVISION)
    with open(path,"rb") as stream:actual=hashlib.file_digest(stream,"sha256").hexdigest()
    require(actual==SHA256,"model hash mismatch")
    model=Llama(model_path=path,n_ctx=4096,n_threads=4,n_threads_batch=4,n_gpu_layers=0,seed=42,chat_format="chatml",verbose=False)
    rows=[];rng=random.Random(42)
    def generate(messages,max_tokens):
        start=time.perf_counter_ns()
        output=model.create_chat_completion(messages=messages,temperature=0,max_tokens=max_tokens)
        return {"completion":output["choices"][0]["message"]["content"],"elapsed_ns":time.perf_counter_ns()-start,"usage":output["usage"],"finish":output["choices"][0]["finish_reason"]}
    for name,n,task,props,oracle in TASKS:
        target=state(n,oracle)
        require(grade(json.dumps(oracle),n,props,target)["accepted"],"task oracle")
        prompt=task+"\nReturn a JSON array of gate operations only: each entry is a list containing a gate name and integer wire indices. Allowed h,x,z,s,sdg,t,tdg,cx. Wires 0 through "+str(n-1)+". Little-endian. CZ(a,b) = H(b), CX(a,b), H(b). Unrelated syntax example: [[\"x\",0]]. Required signed Pauli stabilizers: "+json.dumps(props)+". No Python or imports."
        initial=[{"role":"user","content":prompt}]
        plan=None
        if mode=="iterative":
            plan=generate([{"role":"user","content":task+"\nDecompose the task into preparation, entanglement and phase steps. Track the target signed Pauli stabilizers "+json.dumps(props)+". Give a brief plan, no code."}],128)
            initial=[{"role":"user","content":prompt+"\nYour earlier plan (may be wrong): "+plan["completion"]+"\nNow implement and check the original target."}]
        first=generate(initial,128);first["grade"]=grade(first["completion"],n,props,target)
        arms=["scalar","contract"];rng.shuffle(arms)
        for arm in arms:
            attempts=[first]
            for _ in range(3 if mode=="iterative" else 1):
                g=attempts[-1]["grade"]
                if g["correct"]:break
                if not g["valid"]:feedback="Format error: "+g["feedback"]
                elif arm=="scalar":feedback="Independent target-state fidelity: "+str(round(g["fidelity"],8))+". Required fidelity is 1."
                else:feedback="Named mathematical contract verdicts: "+json.dumps(g["rows"])+". PASS established, FAIL refuted, UNSUPPORTED outside route. All required properties must PASS."
                # Fixed target and same budget in both arms. Include latest attempt only.
                msgs=initial+[{"role":"assistant","content":attempts[-1]["completion"]},{"role":"user","content":feedback+" Repair the implementation. Return only the JSON array."}]
                nxt=generate(msgs,128);nxt["feedback"]=feedback;nxt["grade"]=grade(nxt["completion"],n,props,target);attempts.append(nxt)
            rows.append({"task":name,"arm":arm,"plan":plan,"attempts":attempts,"success":attempts[-1]["grade"]["correct"]})
        print(json.dumps({"task":name,**{arm:next(r["success"] for r in rows if r["task"]==name and r["arm"]==arm) for arm in arms}}),flush=True)
        # Save partial data so a CI timeout does not silently discard finished tasks.
        Path(out).write_text(json.dumps({"status":"partial","mode":mode,"model":MODEL,"revision":REVISION,"sha256":actual,"rows":rows},indent=2))
    initial=[r["attempts"][0]["grade"] for r in rows if r["arm"]=="scalar"]
    summary={"mode":mode,"tasks":len(TASKS),"first_admitted":sum(g["valid"] for g in initial),"first_success":sum(g["correct"] for g in initial),"eligible_math_repairs":sum(g["valid"] and not g["correct"] for g in initial),"success":{arm:sum(r["success"] for r in rows if r["arm"]==arm) for arm in ("scalar","contract")}}
    Path(out).write_text(json.dumps({"status":"complete","model":MODEL,"revision":REVISION,"sha256":actual,"quantization":"Q4_K_M","versions":{p:md.version(p) for p in ("llama-cpp-python","qiskit","qcontract-p02-core-local","numpy")},"summary":summary,"rows":rows},indent=2))
    print(json.dumps({"summary":summary}),flush=True)
if __name__=="__main__":main()
