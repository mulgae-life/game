"""notice: 서버 공지 알림음(1.5초). 옛 PC 메신저처럼 맑은 소리로 주제의 첫 네 음(5, 1 2 3)을 빠르게 짚는다."""
import sys

import numpy as np

from kit import SR, Song, fade, hz

s = Song('notice', bpm=100, meter='4/4', key='D', mode='장', loop=None, lufs=-18, reverb='room', seed=9, warm=0, glue=0, air=0)


def ping(m: float, sec: float, vel: float):
    """옛 소리 카드의 맑은 종: 두 겹의 주파수 변조, 살짝 어긋난 짝."""
    t = np.arange(int(sec * SR)) / SR
    y = 0.0
    for cents, a in ((-3, 1), (4, .7)):
        w = 2 * np.pi * hz(m) * 2 ** (cents / 1200) * t
        y = y + a * (np.sin(w + 1.1 * vel * np.exp(-t / .05) * np.sin(4 * w)) + .22 * np.sin(2 * w) * np.exp(-t / .12))
    return fade(y * np.exp(-t / (.30 * sec)), .002, .08) * vel * .22


a = s.track('양금', vol=0, pan=-.12, rev=.18, name='왼', human=0)
b = s.track('양금', vol=0, pan=.14, rev=.18, name='오', human=0)
STEP = .105 / .3  # 0.105초 간격
for i, (m, v) in enumerate(((69, .75), (74, .8), (76, .85), (78, 1.0))):
    (a, b)[i % 2].add(1, ping(m, .5 if i < 3 else 1.15, v), pos=i * STEP)
a.add(1, ping(81, 1.1, .38), pos=3 * STEP)
b.add(1, ping(90, .5, .16), pos=5 * STEP)

s.tail = 1.5 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/notice.png')
