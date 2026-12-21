import experiment as e
import subprocess,tempfile,concurrent.futures,json,time,os
p=e.BATCH
logs=p/'logs';logs.mkdir(exist_ok=True)
def execute(j):
 k=j['job'];f=p/'exchange'/k
 assert e.sha(f)==j['input_sha256']
 out=f.with_suffix('.out')
 if out.exists():return
 log=logs/(k+'.log')
 with tempfile.TemporaryDirectory() as temp:
  result=e.Path(temp)/'result'
  args=['codex','exec','--ephemeral','--ignore-user-config','--no-subagents','--skip-git-repo-check','-s','read-only','-C',temp,'-m','gpt-5.6-luna','-c','model_reasoning_effort="low"','-c','features.shell_tool=false','-c','features.memories=false','-o',str(result),'-']
  with f.open() as src,log.open('w') as dest:
   r=subprocess.run(args,stdin=src,stdout=dest,stderr=subprocess.STDOUT,timeout=240)
  raw=log.read_text()
  if r.returncode or not result.exists() or not result.stat().st_size or 'model: gpt-5.6-luna' not in raw or '\nexec\n' in raw or '\ntool ' in raw:raise RuntimeError(k)
  tmp=f.with_suffix('.tmp');tmp.write_bytes(result.read_bytes());tmp.replace(out)
  print(j['stage'],k,flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
 while True:
  jobs=e.run(p).jobs
  (p/'progress.json').write_text(json.dumps(jobs,indent=2))
  todo=[j for j in jobs if not j['complete']]
  print('jobs',len(jobs),'pending',len(todo),flush=True)
  if not todo:break
  for i in range(0,len(todo),3):list(pool.map(execute,todo[i:i+3]))
assert len(list(p.glob('P*/*/G*/evaluation.json')))==168
