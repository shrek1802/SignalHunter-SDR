import unittest, numpy as np, tempfile, threading
from pathlib import Path
from unittest.mock import patch
from live import Live, Demod, spectrum, RATE, BLOCK, AUDIO_RATE

class LiveTests(unittest.TestCase):
    def test_spectrum_and_audio(self):
        hz,center=96200000,96450000
        t=np.arange(BLOCK)/RATE
        z=.6*np.exp(2j*np.pi*((hz-center)*t+15*np.sin(2*np.pi*1000*t)))
        r=spectrum(.6*np.exp(2j*np.pi*(hz-center)*t),hz,center)
        self.assertEqual(len(r['values']),801)
        self.assertLess(abs(r['start']+np.argmax(r['values'])*r['step']-hz),25000)
        for mode in ('wbfm','fm','am','usb','lsb'):
            raw=Demod(mode).run(z,hz,center,0)
            self.assertEqual(len(raw),BLOCK//32*2)
        pcm=np.frombuffer(Demod('wbfm').run(z,hz,center,0),dtype='<i2').astype(float)
        f=np.fft.rfftfreq(len(pcm),1/AUDIO_RATE)
        self.assertLess(abs(f[np.argmax(abs(np.fft.rfft(pcm))) ]-1000),30)
    def test_receiver_exclusive_and_token(self):
        state={'mode':'scanning'}; live=Live(threading.RLock(),state,Path(tempfile.gettempdir()))
        with self.assertRaises(ValueError):live.start(96200000,29.7)
        state['mode']='idle'
        with patch('live.threading.Thread'):
            token=live.start(96200000,29.7)
        with self.assertRaises(ValueError):live.poll('wrong',0,0)
        self.assertTrue(live.poll(token,0,0)['active'])
        self.assertEqual(live.set_mode(token,'wbfm'),0)
        live.request_stop(token);self.assertTrue(live.stop.is_set())
