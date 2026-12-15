"""Resumable setup job for launchd; performs no formal pilot requests."""
import datetime
import fcntl
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'setup_check'
BASE='http://127.0.0.1:11434/api'
MODEL='gemma3:4b'


def state(phase,**extra):
    value={'updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,'model':MODEL,**extra}
    temp=OUT/'download_state.tmp'
    temp.write_text(json.dumps(value,indent=2)+'\n')
    temp.replace(OUT/'download_state.json')


def main():
    OUT.mkdir(exist_ok=True)
    with (OUT/'setup.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('A setup job is already running.')
        try:
            succeeded=False
            for attempt in range(1,4):
                state('downloading',attempt=attempt)
                last_record=0
                request=urllib.request.Request(BASE+'/pull',json.dumps({'model':MODEL,'stream':True}).encode(),headers={'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(request,timeout=600) as response:
                        for line in response:
                            if not line.strip():continue
                            item=json.loads(line)
                            if item.get('error'):raise RuntimeError(item['error'])
                            if time.monotonic()-last_record>=5 or item.get('status')=='success':
                                state('downloading',attempt=attempt,progress=item)
                                print(json.dumps(item),flush=True);last_record=time.monotonic()
                            if item.get('status')=='success':succeeded=True
                    if not succeeded:raise RuntimeError('Pull stream ended without success.')
                    break
                except Exception as exc:
                    state('download_retry' if attempt<3 else 'failed',attempt=attempt,error=str(exc))
                    if attempt==3:raise
                    time.sleep(10)
            state('testing')
            with (OUT/'smoke.log').open('a') as log:
                subprocess.run([sys.executable,str(ROOT/'tools/smoke_local_model.py')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
            result=json.loads((OUT/'summary.json').read_text())
            if not result.get('json_check_passed'):raise RuntimeError('The JSON smoke check did not pass.')
            state('complete',summary='summary.json')
        except Exception as exc:
            state('failed',error=str(exc))
            raise


if __name__=='__main__':main()
