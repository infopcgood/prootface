"""Replay matched RAVDESS videos through OpenSeeFace and Follow face."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from track_video import ROOT, pack_face
from prootface.server import Application
from prootface.timing import ANIMATION_FPS as FPS

LABELS = {'01': 'neutral', '03': 'happy', '04': 'sad', '05': 'angry'}


def code(actor, emotion, intensity, line, repeat='01'):
    return f'02-01-{emotion}-{intensity}-{line}-{repeat}-{actor}'


def read_frames(archive, files, name, scratch, cv2):
    source = scratch / 'source.mp4'
    video = scratch / 'resampled.mp4'
    source.write_bytes(archive.read(files[name + '.mp4']))
    subprocess.run(
        ['ffmpeg', '-y', '-loglevel', 'error', '-i', str(source),
         '-vf', f'fps={FPS},scale=640:360', '-an', '-threads', '1', str(video)],
        check=True,
    )
    stream = cv2.VideoCapture(str(video))
    frames = []
    while True:
        ok, frame = stream.read()
        if not ok:
            break
        frames.append(frame)
    stream.release()
    if not frames:
        raise ValueError(f'Empty video: {name}')
    return frames


def measure(name, expected, warmup, frames, character, scratch, Tracker, osf_root):
    tracker = Tracker(640, 360, model_type=3, max_faces=1, max_threads=2,
                      silent=True, static_model=True, max_feature_updates=0,
                      model_dir=str(osf_root / 'models'))
    app = Application(scratch / 'unused-profile.json')
    app.configure_character(character)
    app.mode = 'live'
    for frame in warmup:
        tracker.predict(frame)
    app.select_expression('auto', 0.)
    counts = Counter()
    changes = []
    peaks = dict(smile=0., frown=0., brow_down=0.)
    valid = 0
    last = None
    poses = []
    for i, frame in enumerate(frames):
        now = i / FPS
        faces = tracker.predict(frame)
        if faces:
            app.receive(b''.join(pack_face(face, now, 640, 360) for face in faces), now)
        valid += int(app.latest is not None and app.latest.received_at == now)
        app.tick(now)
        selected = app.reaction.name
        counts[selected] += 1
        if last != selected:
            changes.append([round(now, 3), selected])
            last = selected
        for cue in peaks:
            peaks[cue] = max(peaks[cue], getattr(app.reaction, cue))
        if i % 2 == 0:
            poses.append([selected, app.snapshot['pose']])
    result = dict(clip=name, expected=expected, frames=len(frames), valid=valid,
                  counts=dict(counts), changes=changes,
                  peaks={cue: round(value, 3) for cue, value in peaks.items()})
    return result, poses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actor', required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--osf-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    os.environ.setdefault('OMP_NUM_THREADS', '2')
    sys.path.insert(0, str(args.osf_root.resolve()))
    import cv2
    from tracker import Tracker

    cv2.setNumThreads(1)
    character = json.loads((ROOT / 'assets/current/character.json').read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, ZipFile(args.archive) as archive:
        scratch = Path(tmp)
        files = {Path(member).name: member for member in archive.namelist()}
        warmup = read_frames(archive, files, code(args.actor, '01', '01', '02', '02'),
                             scratch, cv2)
        for line in ('01', '02'):
            for emotion, label in LABELS.items():
                for intensity in (('01',) if label == 'neutral' else ('01', '02')):
                    name = code(args.actor, emotion, intensity, line)
                    frames = read_frames(archive, files, name, scratch, cv2)
                    result, poses = measure(name, label, warmup, frames, character,
                                            scratch, Tracker, args.osf_root)
                    print('EXPRESSION_RESULT ' + json.dumps(result), flush=True)
                    (args.output / f'{name}.json').write_text(
                        json.dumps(dict(result=result, poses_12fps=poses)) + '\n')


if __name__ == '__main__':
    main()
