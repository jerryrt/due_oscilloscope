# peak memory of one short run of each kind
exec(open("sim/s14/routine.py").read().split('if __name__')[0])
import resource, time
CLK = RUNCLK; t0 = time.time()
print(case("mem", v5=up(5,0,2e-6), due=up(3.3,0,2e-6), mode="tx", rf=2.0, step=5e-9, tstop=8e-6)[-80:], time.time()-t0)
print("ngspice peak MB", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024, "python", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
