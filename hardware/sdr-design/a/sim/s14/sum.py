import re,sys,collections
G=collections.defaultdict(list)
for l in open(sys.argv[1]):
    n=l.split(":")[0].replace("r14x_","").replace("r14_","")
    g=n.split("_")[0] if not n.startswith(("v_","i_")) else n[0]
    G[g].append((n,l))
for g,L in G.items():
    lo=[];hi=[];a2=[];s=[];c=[]
    for n,l in L:
        if "NOT RUN" in l: print("NOT RUN",n); continue
        m=re.search(r'DAC0/DAC1 ([-\d./]+), max ([-\d.]+) V, A2 ([-\d.]+)\.\.([-\d.]+)',l)
        lo.append((min(map(float,m[1].split('/'))),n)); hi.append((float(m[2]),n)); a2+=[float(m[3]),float(m[4])]
        c.append((float(re.search(r'controls min ([-\d.]+)',l)[1]),n))
        u=re.search(r'sum ([\d.]+) uA',l)
        if u: s.append((float(u[1]),n))
    print(g,len(L),"| A/DAC",min(lo),max(hi),"| A2",min(a2),max(a2),"| ctl",min(c),"| uA",max(s) if s else "-")
