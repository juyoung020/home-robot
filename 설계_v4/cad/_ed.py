import sys
def ed(path, reps):
    s = open(path, encoding='utf-8').read()
    for a, b in reps:
        if a not in s: print('NOT FOUND:', a[:70]); continue
        s = s.replace(a, b)
    open(path, 'w', encoding='utf-8').write(s)
