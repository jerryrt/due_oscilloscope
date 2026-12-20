"""Independent analytic waveforms through the actual measurement and campaign code."""
import os,tempfile
from unittest.mock import patch
import numpy as np
import pytest
import link_model,core,test_limits,test_rx,test_static,test_system,test_tx,signals,transmit
from prove import fixture


def run(path,broken):
    os.environ['SDR_DESIGN']=str(path)
    d=core.Design()
    d.quick=True
    def tone(unit,c,g,f,a,step=None,**kwargs):
        gain=1000 if g=='high' else 10**1.5
        t=.001+unit.window*.0002+np.arange(20000)*1e-8
        if abs(f)>=400000:
            gain*=.02 if broken else .001
        elif broken and abs(f)==10000:
            gain*=.5
        phase=2*np.pi*f*t
        return np.array([t,1.65+a*gain*np.cos(phase),1.65+a*gain*(.9 if broken and f<0 else 1)*np.sin(phase)])
    def signal(unit,c,f,**kw):
        t=.001+unit.window*.0002+np.arange(100000)*2e-9
        v=(.1 if broken and abs(f)!=10000 else .316227766)*np.cos(2*np.pi*(c+f)*t)
        if broken:
            for hz in (c,c-f,2*c+f,c+500000+f):
                v+=.02*np.cos(2*np.pi*hz*t)
        return transmit.Record(t,v*0 if kw.get("amplitude")==0 else v),c,110 if broken else 50
    def quiet(unit,c,mode,g):
        return [1e-3 if broken else 0],110 if broken else 50
    def broadcast(unit,c,drive,supply,temp,params,f,step):
        return [1 if f==c else (.1 if broken else .01)]*2
    with patch.object(test_tx,'OFF',(30000,)),patch.object(test_rx,'wave',tone),patch.object(test_system,'wave',tone),patch.object(link_model,'wave',tone),patch.object(test_limits,'filter_pair',broadcast),patch.object(test_tx,'inactive',quiet),patch.object(test_tx,'tx',signal),patch.object(transmit,'tx',signal):
        for fn in (test_static.test_carriers,test_limits.test_receive_gain,test_rx.test_rx_flat,
                   test_rx.test_blocker,test_limits.test_broadcast,test_tx.test_silent,test_tx.test_supply,
                   test_rx.test_rx_image,test_rx.test_noise,test_system.test_link,
                   test_tx.test_tx_power,test_tx.test_tx_leak,test_tx.test_tx_sideband,
                   test_tx.test_tx_images,test_tx.test_tx_harmonics,test_tx.test_tx_flat):
            r=dict(worst=None)
            expected=broken and fn!=test_rx.test_rx_image
            if broken and fn in (test_rx.test_noise,test_system.test_link):
                continue
            try:
                fn(d,r,**({'summary':{}} if fn==test_tx.test_supply else {}))
                if fn==test_rx.test_rx_image:
                    assert r["worst"]<1e-10  # stable mismatch is calibrated out
                assert not expected,(fn.__name__,r)
            except AssertionError:
                assert expected and r['margin']<0,(fn.__name__,r)
            print(fn.__name__,r['worst'],flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=core.ROOT) as folder:
        path=fixture(folder)
        net=path/'noise.cir'
        net.write_text(net.read_text().replace('31.6','{ngain}'))
        drive=path/'drive.py'
        drive.write_text(drive.read_text()+'\nprint(".param ngain="+("1000" if a.gain=="high" else "31.6227766017"))\n')
        run(path,False)
        run(path,True)
