from inspect_repairs import *
from html import escape
import random,base64
def booklet(keys,name):
    keys=list(keys)
    random.Random(33177).shuffle(keys)
    cards=[];key={}
    for i,k in enumerate(keys,1):
        c,n,a=k.split('/')
        g,e=newgraph(c,n,a)
        if not g:continue
        f=F/k/'diagram.svg'
        sid='V%02d'%i
        key[sid]=k
        svg=base64.b64encode(f.read_bytes()).decode()
        cards.append(f'<article><aside><h2>{sid} · {c}</h2><p>{escape(source(c))}</p><p>請依原文判定「正確／錯誤／無法判定」，可附上原因。</p></aside><img src="data:image/svg+xml;base64,{svg}"></article>')
    write(F/(name+'_key.json'),key)
    (F/(name+'.html')).write_text('<!doctype html><meta charset=utf-8><title>Activity Diagram Review</title><style>body{font:18px/1.65 system-ui;margin:0;color:#252525}article{display:flex;align-items:flex-start;padding:32px;border-bottom:3px solid #555}aside{width:34%;position:sticky;top:20px}img{width:64%;height:auto}h2{font-weight:600}@media print{article{break-after:page}img{max-height:92vh;object-fit:contain}}</style>'+''.join(cards))
