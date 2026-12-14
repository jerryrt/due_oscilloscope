import subprocess, itertools
def run(name, v5, due, powered):
    dk = "D2 pin vdue DX" if powered else "D2 pin 0 DOFF"
    cir=f"""* {name}
V5 v5 0 {v5}
Vdue vdue 0 {due}
* EN = Due pin: 100k pull-up to Due supply, 1M pull-down on the shield
Rpu vdue en 100k
Rpd en 0 1meg
{"" if powered else "Den 0 en DX"+chr(10)+"Den2 en vdue DX"}
Brail rail 0 V = (V(en)>1.0 && V(v5)>1.0) ? min(V(v5)-0.1, 3.38) : 0
Bop op 0 V = V(rail)
R1 op x 1k
Bcmp s 0 V = (V(en)>0.77*V(rail) && V(rail)>2) ? V(rail) : 0
Ssw x pin s 0 SW
.model SW SW(VT=1.5 RON=200 ROFF=100meg)
Vm pin p2 0
D1 0 p2 DX
D3 p2 vdue DX
.model DX D(IS=1e-14)
.tran 1u 4m 0 1u
.control
run
let i = abs(i(vm))
meas tran avg_pk MAX i
let n = length(i)
linearize i
let worst = 0
let k = 0
while k < 39
  let a = k*0.1m
  let b = a+0.1m
  meas tran w AVG i from=$&a to=$&b
  if w > worst
    let worst = w
  end
  let k = k+1
end
print worst
.endc
.end
"""
    open("sim/_p.cir","w").write(cir)
    o=subprocess.run(["ngspice","-b","sim/_p.cir"],capture_output=True,text=True).stdout
    print(name,[l for l in o.splitlines() if l.startswith("worst =")])
up="PWL(0 0 1m 0 2m {v} 4m {v})"
run("Due off, V5 ramps up", up.format(v=5), "0", False)
run("Due off, V5 ramps down", "PWL(0 5 1m 5 2m 0 4m 0)", "0", False)
run("both ramp, V5 first", "PWL(0 0 1m 5 4m 5)", "PWL(0 0 1m 0 2m 3.3 4m 3.3)", True)
run("both ramp, Due first", "PWL(0 0 1m 0 2m 5 4m 5)", "PWL(0 0 1m 3.3 4m 3.3)", True)
run("Due falls first, V5 held", "5", "PWL(0 3.3 1m 3.3 2m 0 4m 0)", True)
