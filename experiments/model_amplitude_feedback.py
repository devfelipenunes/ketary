"""Real open-weight model generations; bounded SDK authoring pilot.

No arbitrary generated code execution. Interpret only a small published
Python subset into actual SDK calls. Not an autonomous-agent trial or
a study of human productivity. All completions and failures retained.
"""
import ast, hashlib, json, math, sys, time, random, importlib.metadata as md
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qcontract import Circuit
from qcontract.execution_policy import execute, ExecutionPolicy

MODELS={
 "qwen15":("Qwen/Qwen2.5-Coder-1.5B-Instruct","2e1fd397ee46e1388853d2af2c993145b0f1098a"),
 "qwen":("Qwen/Qwen2.5-Coder-0.5B-Instruct","bbf27711794f58ebd1796058f4280b53c32e19fc"),
 "smollm":("HuggingFaceTB/SmolLM2-360M-Instruct","f05dad45a8b8d3bfa6eead5e57724df40583363e"),
}
TASKS=(
 ("paired-real","Prepare (|00> + |11>)/sqrt(2) from |00>.",complex(1)),
 ("paired-negative","Prepare (|00> - |11>)/sqrt(2) from |00>. The negative relative phase is required.",complex(-1)),
 ("paired-complex","Prepare (|00> + exp(i*pi/4)|11>)/sqrt(2) from |00>. This is a complex paired-determinant trial state; preserve its relative phase.",complex(math.sqrt(.5),math.sqrt(.5))),
)
DOCS={
 "qiskit":"Use QuantumCircuit(2), methods h(i), s(i), sdg(i), t(i), tdg(i), x(i), z(i), cx(control,target). These append standard quantum gates. Set result = c for the completed QuantumCircuit.",
 "qcontract":"Use Circuit(2), methods h(i), s(i), sdg(i), t(i), tdg(i), x(i), z(i), cx(control,target). These append standard quantum gates. Set result = c.snapshot() for the completed immutable ProgramIR.",
}
GATES={"h":1,"s":1,"sdg":1,"t":1,"tdg":1,"x":1,"z":1,"cx":2}
def need(ok,msg):
    if not ok:raise ValueError(msg)

def parse(text,arm):
    # Accept only plain code or a single fenced Python code block.
    raw=text.strip()
    if raw.startswith("```"):
        lines=raw.splitlines()
        need(lines[0] in ("```","```python") and lines[-1]=="```","use one complete Python code block")
        raw="\n".join(lines[1:-1])
    need(len(raw)<=10000,"code length")
    tree=ast.parse(raw);nodes=list(tree.body)
    constructor="QuantumCircuit" if arm=="qiskit" else "Circuit"
    module="qiskit" if arm=="qiskit" else "qcontract"
    if nodes and isinstance(nodes[0],ast.ImportFrom):
        imp=nodes.pop(0)
        need(imp.module==module and imp.level==0 and len(imp.names)==1 and imp.names[0].name==constructor and imp.names[0].asname is None,"import")
    need(len(nodes)>=2 and len(nodes)<=34,"statement count")
    first,last=nodes[0],nodes[-1]
    need(isinstance(first,ast.Assign) and len(first.targets)==1 and isinstance(first.targets[0],ast.Name),"builder assignment")
    var=first.targets[0].id
    need(var!="result","builder name")
    call=first.value
    need(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id==constructor and not call.keywords and len(call.args)==1 and isinstance(call.args[0],ast.Constant) and type(call.args[0].value) is int and call.args[0].value==2,"constructor/width")
    ops=[]
    for stmt in nodes[1:-1]:
        need(isinstance(stmt,ast.Expr) and isinstance(stmt.value,ast.Call),"literal gate calls only")
        call=stmt.value;attr=call.func
        need(isinstance(attr,ast.Attribute) and isinstance(attr.value,ast.Name) and attr.value.id==var and attr.attr in GATES and not call.keywords,"gate method")
        need(len(call.args)==GATES[attr.attr] and all(isinstance(x,ast.Constant) and type(x.value) is int and x.value in (0,1) for x in call.args),"literal wire/arity")
        wires=[x.value for x in call.args];need(len(set(wires))==len(wires),"aliased wires")
        ops.append((attr.attr,wires))
    need(isinstance(last,ast.Assign) and len(last.targets)==1 and isinstance(last.targets[0],ast.Name) and last.targets[0].id=="result","final result assignment")
    if arm=="qiskit":need(isinstance(last.value,ast.Name) and last.value.id==var,"result must be circuit")
    else:
        call=last.value
        need(isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and isinstance(call.func.value,ast.Name) and call.func.value.id==var and call.func.attr=="snapshot" and not call.args and not call.keywords,"result must be snapshot")
    return ops

def grade(text,arm,phase):
    try:ops=parse(text,arm)
    except (SyntaxError,ValueError,RecursionError) as exc:return dict(valid_python_subset=False,correct=False,feedback=str(exc)[:300])
    if arm=="qiskit":
        c=QuantumCircuit(2)
        for g,w in ops:getattr(c,g)(*w)
        state=np.asarray(Statevector.from_instruction(c).data)
    else:
        c=Circuit(2)
        for g,w in ops:getattr(c,g)(*w)
        s,_=execute(c.snapshot(),ExecutionPolicy(backend="dense",max_support=4,max_work=10000))
        state=np.asarray(s.amplitudes)
    target=np.asarray([1,0,0,phase])/math.sqrt(2)
    fidelity=float(abs(np.vdot(target,state))**2)
    parity=float(abs(state[0])**2+abs(state[3])**2)
    correct=abs(fidelity-1)<1e-9
    return dict(valid_python_subset=True,correct=correct,fidelity=fidelity,paired_sector_probability=parity,amplitudes=[[float(a.real),float(a.imag)] for a in state],operations=ops,feedback="correct" if correct else f"State fidelity {fidelity:.6f}; paired-sector probability {parity:.6f}. Correct the implementation, not the required state.")

def main():
    tag,out,*modes=sys.argv[1:];mid,revision=MODELS[tag]
    mode=modes[0] if modes else "amplitude"
    need(mode in ("amplitude","semantics","translation"),"mode")
    torch.manual_seed(42);torch.set_num_threads(2)
    tok=AutoTokenizer.from_pretrained(mid,revision=revision,trust_remote_code=False)
    model=AutoModelForCausalLM.from_pretrained(mid,revision=revision,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.bfloat16).eval()
    rows=[];rng=random.Random(42)
    for name,task,phase in TASKS:
        arms=["qiskit","qcontract"];rng.shuffle(arms)
        for arm in arms:
            prompt=f"{task}\n{DOCS[arm]}\nOutput only Python, one builder assignment, separate gate calls with literal integer wires, then final result assignment. No functions, loops, measurements, extra text, or arbitrary rotations. You may omit imports."
            # An unrelated |10> example teaches syntax but not the paired-state solution.
            example = ("from qiskit import QuantumCircuit\nc = QuantumCircuit(2)\nc.x(1)\nresult = c" if arm=="qiskit" else
                       "from qcontract import Circuit\nc = Circuit(2)\nc.x(1)\nresult = c.snapshot()")
            prompt = prompt + "\nSyntax example for a DIFFERENT task (prepare |10>):\n" + example + "\nNow solve the original paired-state task, not the example. Use exactly the shown SDK import and final assignment. Return only the new short code."
            if mode=="semantics":
                # Identical SDK-neutral gate descriptions, no task-specific answer.
                prompt+="\nGate reference: H creates equal superpositions from a basis state; X flips a bit; CX flips target only when control is one; Z gives |1> a minus sign; S gives |1> phase i; T gives |1> phase exp(i*pi/4); sdg and tdg are inverses. Mentally track both occupied basis states and their relative phase before emitting code."
            elif mode=="translation":
                # Positive control: supply a correct mathematical plan, measure only API translation.
                plan="H on wire 0, then CX with control 0 and target 1"
                if name=="paired-negative":plan+=", then Z on wire 0"
                if name=="paired-complex":plan+=", then T on wire 0"
                prompt+="\nThe mathematical plan is supplied for this translation-only control: "+plan+". Translate exactly this ordered gate plan into the requested SDK."
            messages=[{"role":"user","content":prompt}];attempts=[]
            for attempt in range(2):
                rendered=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
                inp=tok(rendered,return_tensors="pt",add_special_tokens=False)
                start=time.perf_counter_ns()
                with torch.inference_mode():
                    seq=model.generate(**inp,max_new_tokens=512,do_sample=False,pad_token_id=tok.eos_token_id)
                elapsed=time.perf_counter_ns()-start
                completion=tok.decode(seq[0,inp["input_ids"].shape[1]:],skip_special_tokens=True)
                scored=grade(completion,arm,phase)
                attempts.append(dict(prompt_messages=list(messages),completion=completion,input_tokens=int(inp["input_ids"].shape[1]),output_tokens=int(seq.shape[1]-inp["input_ids"].shape[1]),elapsed_ns=elapsed,grade=scored))
                if scored["correct"]:break
                feedback=scored["feedback"]
                if scored["valid_python_subset"]:
                    feedback += " Computed amplitudes in order |00>, |01>, |10>, |11> (real, imaginary): "+json.dumps(scored["amplitudes"])+". Compare every amplitude with the original target, accounting for global phase. Keep the target unchanged."
                messages.extend([{"role":"assistant","content":completion},{"role":"user","content":"Validation feedback: "+feedback+" Return corrected Python for the same original task and API."}])
            rows.append(dict(task=name,arm=arm,attempts=attempts,success=attempts[-1]["grade"]["correct"]))
    result=dict(schema="qcontract.model-amplitude-feedback/v1",dtype="bfloat16",mode=mode,scope="three public paired state tasks; amplitude baseline vs SDK-neutral gate semantics or supplied-plan translation control; supplied plans intentionally solve the math and cannot measure independent problem solving; bounded SDK interpretation, not human productivity",model=mid,revision=revision,versions={x:md.version(x) for x in ("torch","transformers","qiskit","qcontract-p02-core-local","numpy")},rows=rows)
    Path(out).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(dict(model=mid,revision=revision,trials=len(rows),success={arm:sum(r["success"] for r in rows if r["arm"]==arm) for arm in DOCS},first_attempt={arm:sum(r["attempts"][0]["grade"]["correct"] for r in rows if r["arm"]==arm) for arm in DOCS},generations=sum(len(r["attempts"]) for r in rows))))
if __name__=="__main__":main()
