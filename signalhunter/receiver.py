"""Cross-process lease held until the owning SDR child has exited (Linux)."""
import fcntl
import os
import stat
import subprocess
from pathlib import Path

class ReceiverProcess(subprocess.Popen):
    def __init__(self, args, *, data, **kwargs):
        path=Path('/tmp')/('signalhunter-rtlsdr-'+str(os.getuid())+'-0.lock')
        fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        self.lease=os.fdopen(fd,'a')
        info=os.fstat(fd)
        if info.st_uid!=os.getuid() or not stat.S_ISREG(info.st_mode):
            self.lease.close();raise RuntimeError('Unsafe SDR lock file')
        try:
            fcntl.flock(self.lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            # Inherit the open file description: a server crash must not release
            # ownership while a decoder child is still using the dongle.
            kwargs['pass_fds']=tuple(kwargs.get('pass_fds',()))+(self.lease.fileno(),)
            super().__init__(args,**kwargs)
        except BaseException:
            self.lease.close()
            raise
    def _release(self):
        if not self.lease.closed:self.lease.close()
    def poll(self):
        rc=super().poll()
        if rc is not None:self._release()
        return rc
    def wait(self,*args,**kwargs):
        rc=super().wait(*args,**kwargs);self._release();return rc

def launch(args,data,**kwargs):
    try:return ReceiverProcess(args,data=data,**kwargs)
    except BlockingIOError as e:raise RuntimeError('SDR is owned by another SignalHunter process') from e
