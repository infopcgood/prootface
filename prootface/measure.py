"""Probe controller progress and HTTP request time from this computer."""
import argparse
import json
from pathlib import Path
import time
from urllib.request import urlopen

from .metrics import distribution


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:8081')
    parser.add_argument('--seconds',type=float,default=10.)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(argv)
    if not 1<=args.seconds<=600:
        parser.error('seconds must be 1..600')
    started=time.monotonic();samples=[]
    while time.monotonic()-started<args.seconds:
        a=time.perf_counter()
        with urlopen(args.url.rstrip('/')+'/api/performance',timeout=5) as response:
            state=json.load(response)
        samples.append(dict(elapsed_s=time.monotonic()-started,request_ms=(time.perf_counter()-a)*1000,
                            sequence=state['sequence'],performance=state))
        time.sleep(.5)
    first,last=samples[0],samples[-1]
    elapsed=last['elapsed_s']-first['elapsed_s']
    report=dict(probe='HTTP request time includes server/network/client; no remote clock comparison',
                request=distribution([s['request_ms'] for s in samples]),
                observed_controller_hz=(last['sequence']-first['sequence'])/elapsed if elapsed else None,
                samples=samples)
    text=json.dumps(report,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text+'\n')
    print(text)


if __name__=='__main__':
    main()
