import json,re,collections,sys,os
o=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','out')
r=json.load(open(os.path.join(o,'검사_겹침.json'),encoding='utf-8'))
c=collections.OrderedDict()
cl=lambda a: re.sub(r' (왼|오른)\d?(\(.\))?$| \d (왼|오른)$','',a)[:22]
for k,vs in r.items():
    for a,b,v in vs:
        key=(cl(a),cl(b)); c.setdefault(key,[0,0,k[:10]]); c[key][0]+=1; c[key][1]=max(c[key][1],v)
L=[f'{a} | {b} | {n}건 | {v:.0f} | {k}' for (a,b),(n,v,k) in c.items()]
t=open(os.path.join(o,'검사_받침_볼트.txt'),encoding='utf-8').read().split('\n')
L+=['---']+[x[:260] for x in t if x.startswith('받침 검사') or '아무것에도' in x or '못 묾' in x or '막힘:' in x or x.startswith('볼트') or x.startswith('공구')]
open(os.path.join(o,'_sum.txt'),'w',encoding='utf-8').write('\n'.join(L))
print(len(L))
