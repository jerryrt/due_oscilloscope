import json
exec(open("sim/trim.py").read().split('if __name__ == "__main__":\n    mix')[0])
M = corners("rx", "U_MIX")
R = [(trim(dict(NOM, **o))[0], i) for i, o in enumerate(M)]
lo, hi = min(R), max(R)
json.dump({"lo": [lo[0], M[lo[1]]], "hi": [hi[0], M[hi[1]]]}, open("sim/s14/corner.json", "w"))
print(lo[0], M[lo[1]]); print(hi[0], M[hi[1]])
