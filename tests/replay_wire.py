"""Replay a retained camera payload inside a locally assembled OVCAP1 packet."""
import io
import json
import sys
import time
import zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from capture import HEADER, MAGIC, Receiver

class RecordedPort(io.BytesIO):
    @property
    def in_waiting(self):
        return 0
    def read(self, n):
        buf=super().read(min(n,1024))
        if not buf:
            raise EOFError('Truncated packet')
        return buf

def main():
    raw=next((ROOT/'data/06_PSF27/point').glob('*_PSF_P01_*.raw'))
    data=raw.read_bytes()
    meta=raw.with_suffix('.json').read_bytes()
    crc=int(json.loads(meta)['sender_crc32'],16)
    header=HEADER.pack(MAGIC,1,2,len(meta),len(data),zlib.crc32(meta),crc)
    rx=Receiver(RecordedPort(header+meta+data),io.BytesIO())
    kind,record,payload=rx.packet(time.monotonic()+10)
    if kind!=2 or data!=payload or record['raw_file']!=raw.name:
        raise ValueError('RAW8 transport replay failed')
    print('PASS: retained P01 payload reproduced byte for byte without a serial device.')

if __name__=='__main__':
    main()
