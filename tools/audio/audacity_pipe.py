"""Client for the installed Audacity 3.7.3 mod-script-pipe on Linux.
O_RDWR is used so opening either FIFO cannot deadlock its counterpart.
"""
from pathlib import Path
import os,select,time,json
class AudacityPipe:
    def __init__(self,log=None):
        uid=os.getuid()
        self.to=os.open(f'/tmp/audacity_script_pipe.to.{uid}',os.O_RDWR|os.O_NONBLOCK)
        self.fr=os.open(f'/tmp/audacity_script_pipe.from.{uid}',os.O_RDWR|os.O_NONBLOCK)
        self.log=Path(log) if log else None
    def send(self,command,timeout=40,check=True):
        os.write(self.to,(command+'\n').encode())
        chunks=[];start=time.monotonic()
        while time.monotonic()-start<timeout:
            ready,_,_=select.select([self.fr],[],[],min(1,timeout))
            if ready:
                data=os.read(self.fr,131072)
                if data:
                    chunks.append(data)
                    joined=b''.join(chunks)
                    if b'BatchCommand finished:' in joined and joined.endswith(b'\n\n'):
                        break
        else:
            raise TimeoutError('Audacity command timed out: '+command)
        result=b''.join(chunks).decode(errors='replace')
        if self.log:
            with self.log.open('a',encoding='utf-8') as f:
                f.write(json.dumps({'command':command,'response':result,'seconds':time.monotonic()-start},ensure_ascii=False)+'\n')
        if check and 'BatchCommand finished: OK' not in result:
            raise RuntimeError(command+'\n'+result)
        return result
    def close(self):
        os.close(self.to);os.close(self.fr)
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
if __name__=='__main__':
    import sys
    with AudacityPipe() as a:
        for c in sys.argv[1:]:print(a.send(c,check=False))
