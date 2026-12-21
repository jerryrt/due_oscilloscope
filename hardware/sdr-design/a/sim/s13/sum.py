import sys,re,collections
G=collections.defaultdict(list)
for f in sys.argv[1:]:
    for l in open(f):
        n=l.split(":")[0]
        g=n.split("_")[0]
        if g=="fall": g="fall_"+n.split("_")[2]
        if g=="sens": g="sens_"+n.split("_")[-1]
        G[g].append(l)
for g,L in G.items():
    pins=[];a2=[];s=[];nr=0
    for l in L:
        if "NOT RUN" in l: nr+=1; continue
        m=re.search(r'DAC0/DAC1 ([-\d./]+), max ([-\d.]+) V, A2 ([-\d.]+)\.\.([-\d.]+)',l)
        n=l.split(":")[0]
        pins+=[(min(map(float,m[1].split('/'))),n),(float(m[2]),n)]; a2+=[float(m[3]),float(m[4])]
        u=re.search(r'sum ([\d.]+) uA',l)
        if u: s.append((float(u[1]),n))
    print(g,len(L),"not run",nr,"| A/DAC",min(pins),max(pins),"| A2",min(a2),max(a2),"| uA",max(s) if s else "-")
