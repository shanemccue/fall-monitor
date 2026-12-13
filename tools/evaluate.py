import csv
import glob
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, 'src/fall_monitor')
from fall_monitor.fall_logic import FallLogic  # noqa: E402


def load_refs(path='videos/urfd/reference_fall_times.csv'):
    with open(path) as f:
        return {r['sequence']: float(r['reference_fall_sec']) for r in csv.DictReader(f)}


def load_clips(folder='data/keypoints'):
    clips = {}
    for path in sorted(glob.glob(os.path.join(folder, '*.npz'))):
        z = np.load(path)
        clips[os.path.basename(path)[:-4]] = (z['kp'], float(z['fps']))
    return clips


def alert_times(kp, fps, params):
    logic = FallLogic(**params)
    times = []
    for i, k in enumerate(kp):
        if np.isnan(k).any():
            continue                      # no person this frame
        if logic.update(i / fps, k)['alert']:
            times.append(i / fps)
    return times


def evaluate(clips, refs, params, verbose=False):
    detected = n_falls = clean = n_adls = 0
    delays = []
    for name, (kp, fps) in clips.items():
        times = alert_times(kp, fps, params)
        if name.startswith('fall'):
            if name not in refs:
                print('no reference time for', name)
                continue
            n_falls += 1
            hits = [t for t in times if t >= refs[name] - 0.5]
            if hits:
                detected += 1
                delays.append(hits[0] - refs[name])
            if verbose:
                print(f'{name}: ref={refs[name]:.2f}s alerts={[round(t, 2) for t in times]}')
        else:
            n_adls += 1
            clean += 0 if times else 1
            if verbose:
                print(f'{name}: alerts={[round(t, 2) for t in times]}')
    med = float(np.median(delays)) if delays else float('nan')
    return detected, n_falls, clean, n_adls, med


if __name__ == '__main__':
    clips, refs = load_clips(), load_refs()

    print('--- default parameters, per clip ---')
    d, nf, c, na, med = evaluate(clips, refs, {}, verbose=True)
    print(f'\nfalls detected {d}/{nf}, ADLs with no alarm {c}/{na}, median delay {med:.2f}s\n')

    grid = {'angle_thresh': [40, 50, 60],
            'drop_thresh': [0.4, 0.6, 0.8],
            'aspect_thresh': [1.0, 1.3],
            'confirm_sec': [1.0, 1.5, 2.0, 3.0]}

    rows = []
    for vals in itertools.product(*grid.values()):
        params = dict(zip(grid.keys(), vals))
        dd, nf, cc, na, mm = evaluate(clips, refs, params)
        rows.append((dd + cc, dd, cc, mm, params))
    rows.sort(key=lambda r: -r[0])

    print('--- best parameter sets ---')
    for _, dd, cc, mm, params in rows[:8]:
        print(f'{dd}/{nf} falls, {cc}/{na} ADLs clean, delay {mm:.2f}s  {params}')

    print('\n--- robustness by confirm_sec ---')
    for cs in grid['confirm_sec']:
        sub = [r for r in rows if r[4]['confirm_sec'] == cs]
        best = max(r[0] for r in sub)
        n = sum(1 for r in sub if r[0] == best)
        print(f'confirm_sec={cs}: best score {best}/{nf + na}, reached by {n}/{len(sub)} settings')
