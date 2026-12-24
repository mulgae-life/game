"""haunt: 달 없는 절. 진양조처럼 느린 9/8. 범종과 바람 → 아쟁이 묻는다 → 대금이 받는다 → 해금이 멀리서 운다 → 목탁만 남는다.
가락은 주제 A1의 오르내림(5, 1 2 3 2 1)을 계면조(5, 1 b3 4 b3 1)로 바꾼 것."""
import sys

import numpy as np

from kit import SR, Song, bp, fade, hz, loop_noise, mixin, modes, rng_of

s = Song('haunt', bpm=54, meter='9/8', key='D', mode='단', loop=(1, 24), lufs=-19, reverb='temple', seed=2200, warm=.4, glue=.5, air=9)
# 자유로운 숨: 구절 끝마다 늦춘다
for a in (1, 5, 9, 13, 17, 21):
    s.tempo(a, a + 1, 56, 57).tempo(a + 2, a + 3, 55, 49)


def moktak(vel: float, k: int, low: float = 1.0):
    """목탁. 속이 빈 나무라 낮은 울림 하나가 또렷하다."""
    r = rng_of('목탁', k)
    f = 415 * low * r.uniform(.992, 1.008)
    y = modes(f * np.array([1, 1.52, 2.42, 3.6, 5.1]), [1, .42, .3, .16 * vel, .08 * vel], [.16, .10, .06, .04, .03], .3, r, glide=.05, tau=.008)
    n = int(.012 * SR)
    y[:n] += bp(r.standard_normal(n), 700, 3000) * np.exp(-np.arange(n) / (.002 * SR)) * .5 * vel
    return fade(y, .0004, .05) * vel ** 1.3 * .30


def roll(n: int = 13):
    """목탁 내림: 점점 잦아지며 여려진다."""
    t, gap, parts = 0.0, .62, []
    for i in range(n):
        parts.append((t, moktak(.75 * .87 ** i, i)))
        t, gap = t + gap, max(gap * .78, .062)
    return mixin(*parts)


def pung(m: float, vel: float, k: int):
    """처마 끝 풍경."""
    r = rng_of('풍경', k)
    f = hz(m)
    y = modes([f, f * 1.0035, f * 2.74, f * 5.2], [1, .6, .3 * vel, .1 * vel], [2.6, 2.3, .9, .3], 3.0, r)
    return fade(y, .0015, .6) * vel ** 1.2 * .11


# ── 깔개: 양쪽에서 따로 부는 바람. 되풀이 구간 안에서 정수 번 숨 쉬어야 이음매가 없다
u = np.arange(s.loop_len) / s.loop_len
for side, f1, f2, turn in ((-.7, 170, 620, .0), (.7, 210, 760, .37)):
    gust = .5 + .30 * np.sin(2 * np.pi * (6 * u + turn)) + .20 * np.sin(2 * np.pi * (11 * u + 2 * turn))
    s.track('대금', vol=-15, pan=side, rev=.25, name=f'바람{turn}').bed(loop_noise(s.loop_sec, rng_of('바람', side), f1, f2) * gust)
    # 마른 잎과 부적이 떠는 높은 소리는 바람이 셀 때만
    s.track('대금', vol=-26, pan=side, rev=.3, name=f'잎{turn}').bed(loop_noise(s.loop_sec, rng_of('잎', side), 1500, 5200) * gust ** 2.5)
whistle = np.clip(np.sin(2 * np.pi * (3 * u + .1)), 0, 1) ** 2 * (.7 + .3 * np.sin(2 * np.pi * 17 * u))
s.track('대금', vol=-25, pan=.4, rev=.6, name='문틈').bed(loop_noise(s.loop_sec, rng_of('문틈'), 560, 640) * whistle)

# ── 범종: 여덟 마디마다. 가운데에는 여리게
jong = s.track('범종', vol=-3, rev=.4, tune=38)
for bar, v in ((1, .72), (9, .55), (17, .75)):
    jong.beat(bar, '종', vel=v)

# ── 아쟁: 1~8 가락, 9~20 받침, 21~22 가락
aj = s.track('아쟁', vol=-1, pan=-.14, rev=.4)
aj.play(2, r"5,/(3) 1(2) 3(1) 4~(3) | 3(2) 1(1) 1~(4.4) 쉼(1.6) |", oct=-1, vel=(.45, .62))
aj.play(5, r"쉼(3) 1(2) 3(1) 1\(2) 7,(1) | 5,~(7) 쉼(2) |", oct=-1, vel=(.6, .42))
aj.play(21, r"쉼(3) 3(2) 4(1) {3}1\(2) 7,(1) | {7,}5,~(7) 쉼(2) |", oct=-1, vel=(.62, .4))
low = s.track('아쟁', vol=-9, pan=-.3, rev=.35, name='아쟁받침')
low.play(9, "쉼(6) 1,(3) | 1,(8) 쉼(1) | 쉼(9) | 5,(8) 쉼(1) | 3,(8.5) 쉼(.5) | 1,(8) 쉼(1) | 4,(6) 5,(2.5) 쉼(.5) | 1,(8) 쉼(1) |", oct=-1, vel=.48)
low.play(17, "1(8.5) 쉼(.5) | 1(8.5) 쉼(.5) | 4,(8.5) 쉼(.5) | 5,(8) 쉼(1) |", oct=-1, vel=(.45, .65))

# ── 대금: 9~16 가락, 23 끝맺음
dae = s.track('대금', vol=-1, pan=.12, rev=.5, echo=.10)
dae.play(9, r"5/(3) 4(2) 3(1) 4~(3) | 3(2) 1(1) 1~(4.4) 쉼(1.6) | 쉼(3) 5,(2) 1(1) 3(2) 4(1) | 5~(7) 쉼(2) |", vel=(.42, .56))
dae.play(13, r"[mf] 7(3) 5(2) 4(1) 5\(3) | 4(2) 3(1) 1~(4.4) 쉼(1.6) | [mp] 3(3) 1(2) 7,(1) 5,(3) | 1~(7) 쉼(2) |", vel=.6)
dae.play(23, "[p] 3(2) 1(1) 7,(2) 1~(3.4) 쉼(.6) |", vel=.62)

# ── 해금: 17~20 처음 물음을 두 옥타브 위에서
hae = s.track('해금', vol=-3, pan=.32, rev=.62, echo=.14)
hae.play(17, r"5/(3) 1'(2) 3'(1) 4'~(3) | 3'(2) 1'(1) 1'~(4.4) 쉼(1.6) | 쉼(3) 7(2) 1'(1) 7\(2) 5(1) | 4(2) 5~(5) 쉼(2) |", vel=(.45, .66))

# ── 거문고: 드문드문 빈 5도
geo = s.track('거문고', vol=-5, pan=-.36, rev=.4, ring=1.6)
geo.play(4, "쉼(3) 1,+5,(6) |", vel=.42)
geo.play(7, "쉼(3) 5,,(3) 1,(3) |", vel=.42)
geo.play(10, "쉼(6) 5,(1) 1(2) | 4,,(9) | 쉼(3) 1,(2) 5,(1) 1(3) | 3,,(9) | 쉼(6) 5,(1) 1(2) | 4,,(6) 5,,(3) | 1,+5,(9) |", vel=.46)
geo.play(18, "쉼(3) 1,(2) 5,(1) 1(3) | 4,,(6) 1,(3) | 5,,(3) 2,(3) 5,(3) |", vel=.52)

pad = s.track('패드', vol=-14, rev=.6)
pad.play(13, "3,+1(9) 1,+5,+1(9) 4,+1(6) 5,+2(3) 1,+5,(8)", vel=.5)
pad.play(17, "1,+5,+1(18) 4,+1+4(9) 5,+2+5(8)", vel=.62)

# ── 목탁·풍경·방울·북·징
mok = s.track('박', vol=5, pan=.22, rev=.5, name='목탁')
for i, (bar, p, v) in enumerate(((4, 0, .55), (4, 3, .5), (4, 6, .5), (7, 6, .45), (12, 6, .4), (16, 6, .4), (22, 6, .5))):
    mok.add(bar, moktak(v, 40 + i), pos=p)
mok.add(8, roll())
mok.add(24, roll())
wind = s.track('방울', vol=7, pan=-.5, rev=.6, name='풍경')
for i, (bar, p, m, v) in enumerate(((3, 6, 81, .5), (3, 7.4, 86, .35), (6, 4, 84, .45), (11, 1, 86, .4), (14, 6, 81, .45), (14, 7, 84, .3), (19, 0, 86, .5), (19, 1.2, 81, .35), (23, 6.5, 81, .4), (24, 5, 86, .35))):
    wind.add(bar, pung(m, v, i), pos=p)
s.track('방울', vol=-2, pan=.5, rev=.6).beat(12, '......랑..', vel=.4).beat(16, '......랑..', vel=.45).beat(20, '...찰..랑..', vel=.5)
s.track('북', vol=-5, rev=.45).beat(17, '두........', vel=.5, times=3).beat(20, '두..두..둥..', vel=.6)
s.track('징', vol=-6, pan=-.1, rev=.5, tune=38).beat(21, '웅', vel=.5)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/haunt.png')
        print({k: round(v, 1) for k, v in s.levels.items()})
