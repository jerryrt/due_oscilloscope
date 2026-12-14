"""Content-addressed restart records for completed measurements, never raw traces."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import threading

import numpy as np
import pytest


def fingerprint(path):
    digest=hashlib.sha256()
    root=Path(__file__).resolve().parent
    # Only the bundled, path-independent instrument travels with the suite.
    # External deliveries can depend on their working directory.
    bundled = path == root/'behavioural'/'seeded'
    def identity(file):
        if bundled and file.is_relative_to(root):
            return ('bundled',str(file.relative_to(root)))
        return str(file)
    digest.update(repr((identity(path),sys.version,np.__version__,pytest.__version__)).encode())
    files=[Path('/usr/bin/ngspice'),*sorted(root.glob('*.py')),root/'pytest.ini']
    files.extend(sorted(p for p in path.rglob('*') if p.is_file() and '__pycache__' not in p.parts))
    for file in files:
        digest.update(json.dumps(identity(file)).encode())
        digest.update(hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()


def encode(v):
    if isinstance(v,np.ndarray):
        return {'__array__':v.tolist()}
    if isinstance(v,complex):
        return {'__complex__':[v.real,v.imag]}
    if isinstance(v,np.generic):
        return v.item()
    raise TypeError(type(v))


def decode(v):
    if '__array__' in v:
        return np.asarray(v['__array__'])
    if '__complex__' in v:
        return complex(*v['__complex__'])
    return v


def dumps(v):
    return json.dumps(v,allow_nan=False,default=encode,separators=(',',':'))


class Journal:
    def __init__(self,folder,path):
        self.identity=fingerprint(path)
        folder.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(folder/(self.identity+'.sqlite3'),check_same_thread=False)
        self.lock=threading.RLock()
        self.hits=self.writes=0
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS cases (kind TEXT, token TEXT PRIMARY KEY, data TEXT, checksum TEXT)')

    def cached(self,kind,key,fn):
        token=hashlib.sha256(dumps([kind,key]).encode()).hexdigest()
        def check(data):
            return hashlib.sha256((token+data).encode()).hexdigest()
        with self.lock:
            hit=self.db.execute('SELECT data,checksum FROM cases WHERE token=?',(token,)).fetchone()
            if hit and check(hit[0])==hit[1]:
                self.hits+=1
                return json.loads(hit[0],object_hook=decode)
        result=fn()
        data=dumps(result)
        with self.lock,self.db:
            self.db.execute('INSERT OR REPLACE INTO cases VALUES(?,?,?,?)',(kind,token,data,check(data)))
            self.writes+=1
        return result


def cached(design,kind,key,fn):
    store=getattr(design,'journal',None)
    return store.cached(kind,key,fn) if store is not None else fn()
