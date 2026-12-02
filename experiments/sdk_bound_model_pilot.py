"""Real pinned open-weight model paired feedback pilot, same SDK and oracle.

Interpret only bounded literal gate calls; NEVER execute arbitrary generated code.
Contract intent fixed outside model. Numeric vs named contract repair feedback.
This is not a general agent benchmark or human study.
"""
import ast,json,random,sys,time,importlib.metadata as md
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qcontract import Circuit,ContractIR
from qcontract.sdk_workflow import bind

MODELS={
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
    raw=text.strip()
    if raw.startswith("```"):
        lines=raw.splitlines()
        require(lines[0] in ("```","```python") and lines[-1]=="```","one complete Python block")
        raw="\n".join(lines[1:-1])
    require(len(raw)<=4096,"code size")
    nodes=list(ast.parse(raw).body)
    if nodes and isinstance(nodes[0],ast.ImportFrom):
        imp=nodes.pop(0)
        require(imp.module=="qcontract" and imp.level==0 and len(imp.names)==1 and imp.names[0].name=="Circuit" and imp.names[0].asname is None,"import")
    require(2<=len(nodes)<=34,"statement count")
    first,last=nodes[0],nodes[-1]
    require(isinstance(first,ast.Assign) and len(first.targets)==1 and isinstance(first.targets[0],ast.Name),"builder")
    var=first.targets[0].id;call=first.value
    require(var!="result" and isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=="Circuit" and not call.keywords and len(call.args)==1 and isinstance(call.args[0],ast.Constant) and type(call.args[0].value) is int and call.args[0].value==n,"constructor")
    ops=[]
    for node in nodes[1:-1]:
        require(isinstance(node,ast.Expr) and isinstance(node.value,ast.Call),"literal gate calls")
        c=node.value;a=c.func
        require(isinstance(a,ast.Attribute) and isinstance(a.value,ast.Name) and a.value.id==var and a.attr in GATES and not c.keywords,"gate")
        require(len(c.args)==GATES[a.attr] and all(isinstance(v,ast.Constant) and type(v.value) is int and 0<=v.value<n for v in c.args),"wires")
        wires=[v.value for v in c.args];require(len(set(wires))==len(wires),"alias")
        ops.append((a.attr,*wires))
    require(isinstance(last,ast.Assign) and len(last.targets)==1 and isinstance(last.targets[0],ast.Name) and last.targets[0].id=="result","result assignment")
    c=last.value
    require(isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute) and isinstance(c.func.value,ast.Name) and c.func.value.id==var and c.func.attr=="snapshot" and not c.args and not c.keywords,"snapshot")
    return ops

def state(n,ops):
    q=QuantumCircuit(n)
    for g,*w in ops:getattr(q,g)(*w)
    return np.asarray(Statevector.from_instruction(q).data)

def grade(text,n,properties,target):
    try:ops=parse(text,n)
    except (SyntaxError,ValueError,RecursionError) as e:return {"valid":False,"correct":False,"feedback":str(e)[:200]}
    p=Circuit(n)
    for g,*w in ops:getattr(p,g)(*w)
    report=bind(ContractIR.states(n,**properties)).verify(p.snapshot())
    fidelity=float(abs(np.vdot(target,state(n,ops)))**2)
    correct=abs(fidelity-1)<1e-9
    require(not report.accepted or correct,"false contract acceptance")
    return {"valid":True,"correct":correct,"fidelity":fidelity,"accepted":report.accepted,"portable":report.portable_complete,"rows":[[r.name,r.verdict] for r in report.rows],"ops":ops}

def main():
    model_id,rev=MODELS[sys.argv[1]]
    torch.manual_seed(42);torch.set_num_threads(2)
    tok=AutoTokenizer.from_pretrained(model_id,revision=rev,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(model_id,revision=rev,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.bfloat16).eval()
    rows=[];rng=random.Random(42)
    for name,n,task,props,oracle in TASKS:
        target=state(n,oracle)
        # Independent Qiskit target plus SDK oracle positive control.
        sample="c = Circuit("+str(n)+")\n"+"\n".join("c."+g+"("+",".join(map(str,w))+")" for g,*w in oracle)+"\nresult = c.snapshot()"
        require(grade(sample,n,props,target)["accepted"],"invalid frozen task specification")
        prompt=task+"\nUse QContract Circuit("+str(n)+"), gates h,x,z,s,sdg,t,tdg,cx. Little-endian wire ordering. CZ(a,b) is H(b), CX(a,b), H(b). Output only Python, one builder, individual gate calls with literal wires and final result = c.snapshot(). No functions or loops. Example for unrelated single-wire flip:\nc = Circuit("+str(n)+")\nc.x(0)\nresult = c.snapshot()\nRequired stabilizers (signed Pauli labels, high wire at left): "+json.dumps(props)+"."
        def generate(messages):
            rendered=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
            inp=tok(rendered,return_tensors="pt",add_special_tokens=False);start=time.perf_counter_ns()
            with torch.inference_mode():out=model.generate(**inp,max_new_tokens=192,do_sample=False,pad_token_id=tok.eos_token_id)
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
                msgs=initial+[{"role":"assistant","content":first["completion"]},{"role":"user","content":feedback+" Repair the circuit for the same target. Return only Python."}]
                second=generate(msgs);second["feedback"]=feedback;attempts.append(second)
            rows.append({"task":name,"arm":arm,"attempts":attempts,"success":attempts[-1]["grade"]["correct"]})
        print(json.dumps({"task":name,"scalar":next(r["success"] for r in rows if r["task"]==name and r["arm"]=="scalar"),"contract":next(r["success"] for r in rows if r["task"]==name and r["arm"]=="contract")}),flush=True)
    summary={arm:sum(r["success"] for r in rows if r["arm"]==arm) for arm in ("scalar","contract")}
    out={"schema":"qcontract.bound-feedback-pilot/v1","model":model_id,"revision":rev,"tasks":len(TASKS),"first_success":sum(r["attempts"][0]["grade"]["correct"] for r in rows if r["arm"]=="scalar"),"success":summary,"rows":rows,"versions":{m:md.version(m) for m in ("torch","transformers","qiskit","qcontract-p02-core-local")},"scope":"same SDK, same first generation, scalar vs named contract feedback, one repair; small public tasks, not general agent or productivity evaluation"}
    Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+"\n");print(json.dumps({"summary":summary,"first_success":out["first_success"],"tasks":len(TASKS)}))
if __name__=="__main__":main()
