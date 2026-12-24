"""소리 전부 다시 만들기.

    python3 tools/audio/build.py            모든 song_*.py와 sfx.py
    python3 tools/audio/build.py title sfx  고른 것만
    python3 tools/audio/build.py --merge    만들지 않고 music.json만 합치기

곡마다 따로 도는 프로세스라 하나가 실패해도 나머지는 끝까지 만든다. 실패가 있으면 1로 끝난다.
"""
from __future__ import annotations

import glob
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 1800


def run(path: str) -> tuple[str, bool, float, str]:
    t = time.time()
    env = os.environ | {'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}  # 프로세스로 나누므로 안에서는 하나씩
    try:
        p = subprocess.run([sys.executable, path], cwd=HERE, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return os.path.basename(path), False, time.time() - t, f'{TIMEOUT}초를 넘겼습니다'
    return os.path.basename(path), p.returncode == 0, time.time() - t, p.stdout if p.returncode == 0 else p.stdout + p.stderr


def main(args: list[str]) -> int:
    from kit import merge_music

    bad = 0
    if '--merge' not in args:
        every = sorted(glob.glob(os.path.join(HERE, 'song_*.py'))) + [p for p in [os.path.join(HERE, 'sfx.py')] if os.path.exists(p)]
        names = {os.path.basename(p)[:-3].removeprefix('song_'): p for p in every}
        unknown = set(args) - set(names)
        if unknown:
            print('없는 이름:', ' '.join(sorted(unknown)), '| 있는 이름:', ' '.join(names))
            return 2
        jobs = [p for k, p in names.items() if not args or k in args]
        with ThreadPoolExecutor(max(1, min(len(jobs), (os.cpu_count() or 2) - 1))) as pool:
            for f in as_completed([pool.submit(run, p) for p in jobs]):
                name, ok, sec, log = f.result()
                bad += not ok
                print(f"{'됨' if ok else '실패'} {name} {sec:.0f}초\n{log if not ok else (log.strip().splitlines() or [''])[-1]}", flush=True)
    table = merge_music()
    print(f'music.json: {len(table)}곡 ({" ".join(table)})')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
