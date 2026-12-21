# RX-5 (full scale), RX-6 and the check of noise.cir against circuit.cir, by transient on delivery/.
import sys
exec(open("sim/rxd.py").read().split('def rx7')[0])
exec("def rx6"+open("sim/rxc.py").read().split("def rx6")[1].split("def job")[0])
def job(a):
    try: return a[0](*a[1:])
    except Exception as e: return f"{a[1:]} FAIL {str(e)[-300:]}"
if __name__=="__main__":
    from multiprocessing import Pool
    J=[(rx5,6.765e6,"low","m1"),(rx5,13.56e6,"low","m2"),(rx5,29.7e6,"low","m3"),(rx5,29.7e6,"high","m4"),
       (rx6,13.56e6,"low",-400e3,"m5"),(rx6,13.56e6,"low",500e3,"m6"),(rx6,6.765e6,"low",400e3,"m7"),(rx6,29.7e6,"low",400e3,"m8")]
    J=[j for j in J if j[-1] in sys.argv[2:]]
    with Pool(int(sys.argv[1])) as p:
        for o in p.imap_unordered(job,J): print(o,flush=True)
