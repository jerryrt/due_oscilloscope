exec(open("sim/tx.py").read().split('if __name__')[0])
from multiprocessing import Pool
def job(fc):
    try: return f"{fc/1e6}: "+fmt(tx(fc, tag=f"tx{int(fc/1e3)}"))
    except Exception as e: return f"{fc} FAIL {str(e)[-500:]}"
if __name__=="__main__":
    with Pool(3) as p:
        for o in p.imap(job,[6.765e6,13.56e6,29.7e6]): print(o,flush=True)
