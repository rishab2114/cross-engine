import hashlib,json,sys,time,types
from pathlib import Path
from llama_cpp import Llama

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def chat(user):
    return ("<|im_start|>system\nYou design scientific experiments. Treat hypotheses as speculative.<|im_end|>\n"
            "<|im_start|>user\n"+user+"<|im_end|>\n<|im_start|>assistant\n")

def generate(packets,model,mode):
    weights=hashlib.sha256(Path(model).read_bytes()).hexdigest()
    assert weights=="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",weights
    llm=Llama(model_path=model,n_ctx=1536,n_threads=2,n_threads_batch=2,verbose=False,seed=13)
    for p in packets:
        if mode=='titles':
            jobs=[(name,cap,prompt(t,p,p['sources'])) for name,t in [('orig',ORIG),('schema',SCHEMA)] for cap in [128,512]]
        else:
            jobs=jobs_for(p,mode)
        for name,cap,user in jobs:
            text=chat(user)
            count=len(llm.tokenize(text.encode(),special=True))
            row=dict(id=p['id'],arm=p['arm'],sourced=bool(p['sources']),condition=name,cap=cap,weights=weights,input_hash=sha(text),context_tokens=count,overflow=count+cap>1536)
            if not row['overflow']:
                start=time.monotonic()
                result=llm(text,max_tokens=cap,temperature=0,stop=["<|im_end|>","<|endoftext|>"])
                c=result['choices'][0]
                row.update(seconds=round(time.monotonic()-start,3),text=c['text'],stop=c['finish_reason'],usage=result['usage'])
            print(json.dumps(row),flush=True)

if __name__=="__main__":
    from build import prompt,SCHEMA,ORIG
    packets=json.loads(Path(__file__).with_name("packets.json").read_text())
    if sys.argv[2]!='titles':
        from variants import jobs_for
    generate(packets,sys.argv[1],sys.argv[2])
