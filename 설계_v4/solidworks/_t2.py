from swlib import *
A, e, w = open_asm('하체')
for c in A.m.GetComponents(True):
    n = c.Name2
    if any(k in n for k in ('바퀴_안쪽판', '바퀴_바깥판-2', '버팀기둥_10x47-5', '구동모터')):
        a = c.Transform2.ArrayData; print(n, [round(x, 2) for x in a[:9]], [round(x * 1000, 1) for x in a[9:12]])
