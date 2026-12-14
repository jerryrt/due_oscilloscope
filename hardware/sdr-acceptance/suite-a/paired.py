"""Reduce both settling windows while their one transient is in memory."""
from functools import wraps,lru_cache
from core import instance


def first(d,c):
    params=tuple(d.corner['params'].items())
    return instance(d.base,c,d.corner['supply'],d.corner['temp'],params,params,d.refinement)


def paired(fn):
    @lru_cache(32768)
    def both(base,c,supply,temp,params,scale,args):
        return tuple(fn(instance(base,c,supply,temp,params,params,scale,w),c,*args)
                     for w in (0,1))

    @wraps(fn)
    def read(d,c,*args):
        corner=d.corner
        return both(d.base,c,corner['supply'],corner['temp'],tuple(corner['params'].items()),
                    d.refinement,args)[d.window]
    return read
