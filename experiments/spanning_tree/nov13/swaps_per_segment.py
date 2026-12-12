# Count vertex-order inversions along random grid segments of length D/g,
# for n points on a sphere of diameter D=1, to check swaps/segment ~ n^2/g.
import random, math
def inv(a):
    if len(a) < 2: return a, 0
    m = len(a)//2; l, x = inv(a[:m]); r, y = inv(a[m:]); out=[]; i=j=0; c=x+y
    while i < len(l) and j < len(r):
        if l[i] <= r[j]: out.append(l[i]); i+=1
        else: out.append(r[j]); j+=1; c += len(l)-i
    out += l[i:]+r[j:]; return out, c
random.seed(0)
def sphere(n):
    pts=[]
    for _ in range(n):
        v=[random.gauss(0,1) for _ in range(3)]; s=math.sqrt(sum(t*t for t in v)); pts.append([0.5*t/s for t in v])
    return pts
for n in (250, 500, 1000):
    P = sphere(n)
    for g in (10, 20, 40):
        h = 1.0/g; tot=0; S=60
        for _ in range(S):
            p=[random.uniform(-0.5,0.5) for _ in range(3)]
            d=[random.gauss(0,1) for _ in range(3)]; s=math.sqrt(sum(t*t for t in d)); q=[p[i]+h*d[i]/s for i in range(3)]
            fp=[sum((A[i]-p[i])**2 for i in range(3)) for A in P]; fq=[sum((A[i]-q[i])**2 for i in range(3)) for A in P]
            order=sorted(range(n), key=lambda k: fp[k]); rank={k:r for r,k in enumerate(sorted(range(n), key=lambda k: fq[k]))}
            tot += inv([rank[k] for k in order])[1]
        avg=tot/S
        print(f"n={n:5d} g={g:3d}  swaps/segment={avg:9.0f}   ratio to n^2/g = {avg/(n*n/g):.3f}")
