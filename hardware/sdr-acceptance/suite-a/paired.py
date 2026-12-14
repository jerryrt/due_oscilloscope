"""Reduce both settling windows while their one transient is in memory."""
from functools import wraps,lru_cache
from core import instance
from journal import cached


def first(d,c):
    params=tuple(d.corner['params'].items())
    return instance(d.base,c,d.corner['supply'],d.corner['temp'],params,params,d.refinement)


def paired(fn):
    @lru_cache(32768)
    def both(base,c,supply,temp,params,scale,args):
        def compute():
            return tuple(fn(instance(base,c,supply,temp,params,params,scale,w),c,*args)
                         for w in (0,1))
        key=(c,supply,temp,params,scale,args)
        if fn.__name__=='spectra':
            from transmit import Spectrum
            def lines():
                return [(list(record.lines.items()),record.peaks,lo,ma)
                        for record,lo,ma in compute()]
            items=cached(base,'spectra',key,lines)
            return [(Spectrum.restore(values,peaks),lo,ma) for values,peaks,lo,ma in items]
        return cached(base,fn.__name__,key,compute)

    @wraps(fn)
    def read(d,c,*args):
        corner=d.corner
        return both(d.base,c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
                    d.refinement,args)[d.window]
    return read
