exec(open("sim/tx.py").read().split('if __name__')[0])
from multiprocessing import Pool
def job(a):
    fc,j,A=a
    return f"TX nominal {j} {fc/1e6} A={A}: "+fmt(tx(fc,jumper=j,A=A,tag=f"ln{j}{int(A*100)}"))
if __name__=="__main__":
    with Pool(6) as p:
        for o in p.imap_unordered(job,[(6.765e6,"BASE",.6),(6.765e6,"BASE",.8),(6.765e6,"BASE",.85),(13.56e6,"LOW",.85),(29.7e6,"HIGH",.85)]): print(o,flush=True)
