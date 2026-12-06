"""Score openly licensed CREMA-D acted clips using the same Follow face benchmark."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import cv2
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np

from evaluate_expressions import FPS, ROOT, measure

CLIPS = {'NEU': 'neutral', 'HAP': 'happy', 'SAD': 'sad', 'ANG': 'angry'}
SOURCE = 'https://media.githubusercontent.com/media/CheyneyComputerScience/CREMA-D/master/VideoFlash'


def frames(name, scratch):
    source = scratch / f'{name}.flv'
    subprocess.run(['curl', '-fsSL', '--retry', '2', '--max-time', '25',
                    f'{SOURCE}/{source.name}', '-o', str(source)], check=True)
    pixels = subprocess.check_output(
        [get_ffmpeg_exe(), '-loglevel', 'error', '-threads', '1', '-i', str(source),
         '-vf', f'fps={FPS},scale=640:360:force_original_aspect_ratio=decrease:force_divisible_by=2,'
         'pad=640:360:(ow-iw)/2:(oh-ih)/2', '-an', '-f', 'rawvideo',
         '-pix_fmt', 'bgr24', '-threads', '1', 'pipe:1'],
    )
    return np.frombuffer(pixels, np.uint8).reshape(-1, 360, 640, 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actor', required=True)
    parser.add_argument('--osf-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    cv2.setNumThreads(1)
    sys.path.insert(0, str(args.osf_root.resolve()))
    from tracker import Tracker

    character = json.loads((ROOT / 'assets/current/character.json').read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        warmup = frames(f'{args.actor}_IEO_NEU_XX', scratch)
        for line in ('DFA', 'ITS'):
            for tag, label in CLIPS.items():
                name = f'{args.actor}_{line}_{tag}_XX'
                result, poses = measure(name, label, warmup, frames(name, scratch),
                                        character, scratch, Tracker, args.osf_root)
                print('EXPRESSION_RESULT ' + json.dumps(result), flush=True)
                trace = json.dumps(dict(result=result, poses_12fps=poses))
                (args.output / f'{name}.json').write_text(trace + '\n')
                if line == 'DFA':
                    compressed_trace = base64.b64encode(gzip.compress(trace.encode())).decode()
                    print(f'EXPRESSION_TRACE {name} {compressed_trace}', flush=True)


if __name__ == '__main__':
    main()
