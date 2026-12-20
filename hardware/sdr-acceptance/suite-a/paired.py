"""Reduce both settling windows while their one transient is in memory."""
from functools import wraps,lru_cache
from core import instance, windows
from journal import cached


def first(d,c):
    params=tuple(d.corner['params'].items())
    return instance(d.base,c,d.corner['supply'],d.corner['temp'],params,params,d.refinement)


def paired(fn):
    @lru_cache(32768)
    def both(base,c,supply,temp,params,scale,args):
        def compute():
            return tuple(fn(instance(base,c,supply,temp,params,params,scale,w),c,*args)
                         for w in windows(scale))
        key=(c,supply,temp,params,scale,args)
        if fn.__name__=='spectra':
            from transmit import Spectrum
            def lines():
                return [(list(record.lines.items()),record.peaks,lo,ma)
                        for record,lo,ma in compute()]
            items=cached(base,'spectra',key,lines)
            return [(Spectrum.restore(values,peaks),lo,ma) for values,peaks,lo,ma in items]
        return cached(base,fn.__name__,key,compute)

    from threading import Lock
    from concurrent.futures import Future
    lock=Lock()
    pending={}

    @wraps(fn)
    def read(d,c,*args):
        corner=d.corner
        key=(d.base,c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
             d.refinement,args)
        with lock:
            owner=key not in pending
            task=pending.setdefault(key,Future())
        if owner:
            try:
                task.set_result(both(*key))
            except BaseException as exc:
                task.set_exception(exc)
            finally:
                with lock:
                    del pending[key]
        return task.result()[d.window]
    return read
