"""void: 하늘문. 지워지는 땅. 마을 주제 A가 구멍 난 채로 되풀이된다.
한 박이 1초이고 시계가 똑딱인다. 군데군데 모든 소리가 통째로 끊기고 서버 돌아가는 소리만 남는다.
주제의 마지막 음 '1'은 끝내 나오지 않는다. 그 자리는 늘 정적이고, 되풀이의 첫 화음이 대신 받는다.
1~4 가야금(구멍) / 5~12 대금이 두 배로 늘여서 / 13~16 한 음씩 세 악기가 나눠 부름 / 17~18 주제 B가 솟다 끊김 / 19~20 가야금 혼자, 느려지다 멎음"""
import sys

import numpy as np

from kit import SR, Song, daegeum, fade, gayageum, hz, line, loop_noise, lp, modes, rng_of, tone, warp, yanggeum

# 소리가 지워지는 자리 (마디, 8분음표 자리, 길이)
HOLES = [(4, 8, 2.5), (8, 9, 2), (12, 7, 4.2), (16, 0, 5), (18, 7, 3.5), (20, 8, 4)]
ALWAYS = ('서버', '바람왼', '바람오', '끊김')  # 구멍에서도 남는 소리


class Broken(Song):
    def mix(self, only=None):
        names = [t.name for t in self.tracks if not only or t.name in only or t.inst in only]
        music, rest = [n for n in names if n not in ALWAYS], [n for n in names if n in ALWAYS]
        out = 0.0
        if music:
            x = super().mix(music)
            t = np.arange(x.shape[1]) / SR
            g = np.ones(x.shape[1])
            for bar, pos, n in HOLES:
                u = (bar - 1) * self.bar + pos
                a, b = self.time(u), self.time(u + n)
                for off in (0, self.loop_sec, 2 * self.loop_sec):
                    g = np.minimum(g, np.interp(t, [a + off, a + off + .006, b + off, b + off + .09], [1, 0, 0, 1]))
            out = out + x * g
        lv = getattr(self, 'levels', {}) if music else {}
        if rest:
            out = out + super().mix(rest)
        self.levels = {**lv, **self.levels}
        return out


s = Broken('void', bpm=60, meter='12/8', key='D', mode='장', loop=(1, 20), lufs=-19, reverb='void', seed=2359, warm=.3, glue=.4, echo=(2, .45), air=7)
s.tempo(19, 20, 60, 46)


def crush(x, bits: int, hold: int):
    """옛 소리 카드처럼 거칠게."""
    q = 2 ** (bits - 1)
    top = np.abs(x).max() + 1e-9
    return np.repeat(np.round(x[::hold] / top * q) / q, hold)[:len(x)] * top


def stutter(x, at: float, size: float, n: int, seed: int):
    """마지막 조각이 걸려서 되풀이된다."""
    i, k = int(at * SR), int(size * SR)
    g = fade(x[i - k:i], .002, .004)
    return lp(np.concatenate([crush(g, max(8 - j, 4), 2 + j) * .86 ** j for j in range(n)]), 5000)


def stop(x, dur: float):
    """테이프가 멎듯 늘어지며 떨어진다."""
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    y = warp(x, -1700 * u ** 2.2)[:n]
    return fade(y * np.interp(u, [0, .75, 1], [1, .7, 0]), .01, .05)


# ── 언제나 남는 소리: 서버 돌아가는 낮은 울림과 바람
u = np.arange(s.loop_len) / s.loop_len
hum = np.zeros(s.loop_len)
for f, a in ((73.42, .5), (146.83, .5), (220.0, .22), (293.66, .12), (440.0, .05)):
    c = round(f * s.loop_sec)  # 되풀이 안에서 정수 번 떨게
    hum += a * np.sin(2 * np.pi * c * u) * (1 + .3 * np.sin(2 * np.pi * (round(f) % 7 + 5) * u + f))
s.track('범종', vol=-26, rev=.1, name='서버').bed(hum * .22)
for nm, side, f1, f2 in (('바람왼', -.8, 260, 1100), ('바람오', .8, 330, 1400)):
    s.track('대금', vol=-24, pan=side, rev=.3, name=nm).bed(loop_noise(s.loop_sec, rng_of(nm), f1, f2) * (.7 + .3 * np.sin(2 * np.pi * (7 * u + side * .2))))

# ── 가야금: 처음과 끝. 구멍 난 주제
gaya = s.track('가야금', vol=-1, pan=-.18, rev=.42, echo=.12, ring=2.0)
gaya.play(1, r"쉼(1) 쉼(2) 5,(3) 1(2) 2(1) 3~(3) | 쉼(3) 2(3) 3(2) 쉼(1) 1(3) | 5,(3) 쉼(3) 6,(2) 1(1) 2(3) | 3~(5) 쉼(1) 2~(6) |", vel=.58)
gaya.play(19, r"6,(3) 1(2) 2(1) 3(2) 2(1) 1(2) 6,(1) | 쉼(3) 3(2) 2(7) |", vel=(.6, .42))
gaya.play(6, "쉼(9) 5(3) | 쉼(12) | 쉼(6) 5(1.5) 6(1.5) 쉼(3) | 쉼(12) | 쉼(9) 6(3) |", vel=.34)

# ── 대금: 두 배로 늘어진 주제 A1~A4
dae = s.track('대금', vol=0, pan=.12, rev=.55, echo=.12)
dae.play(5, r"5,/(6) 1(4) 2(2) | 3~(6) 2(2.5) 쉼(3.5) | 2(6) 3(4) 2(2) | 1(4.5) 쉼(1.5) 6,(6) |", vel=(.46, .6))
dae.play(9, r"5,(6) 6,(4) 1(2) | 2(6) 3(5.4) 쉼(.6) |", vel=(.5, .66))
dae.add(11, stop(daegeum(64, 5.2, .62, '~', rng_of('멎음')), 3.6))
dae.play(17, r"[mf] 5(3) 6(2) 1'(1) 1'~(3) 6(2) 5(1) | {5}6(3) 5(2) 3(1) 5(4) 쉼(2) |", vel=(.6, .72))

# ── 13~15: 주제 A5~A7을 한 음씩 나눠 부른다. 비는 음은 아무도 받지 못한 음
gaya.play(13, "쉼(3) 5(2) 쉼(1) 2(3) 쉼(3) | 6(3) 쉼(2) 3(1) 쉼(3) 1(3) | 쉼(3) 1(2) 쉼(1) 3(2) 쉼(1) 1(2) 쉼(1) |", vel=.6)
yang = s.track('양금', vol=-6, pan=.42, rev=.55, echo=.25, ring=2.4)
yang.play(13, "5(3) 쉼(2) 3(1) 쉼(3) 3(2) 쉼(1) | 쉼(3) 5(2) 쉼(1) 2(3) 쉼(3) | 쉼(5) 2(1) 쉼(2) 2(1) 쉼(2) 6,(1) |", oct=1, vel=.55)
hae = s.track('해금', vol=-3, pan=.26, rev=.6)
hae.play(13, "쉼(11) 5(1) | 쉼(12) | 6,/(2.8) 쉼(9.2) |", vel=.6)
hae.play(17, "쉼(6) 1(5.4) 쉼(.6) | 3(3) 1(3) 3(1) 쉼(5) |", vel=.5)
# 멀리서 부서진 메아리
yang.play(3, "쉼(4) 5,(2) 쉼(6) | 쉼(4) 3(1) 2(1) 쉼(6) |", oct=1, vel=.36)
yang.play(7, "쉼(4) 3(1) 5(1) 쉼(6) |", oct=1, vel=.38)
yang.play(9, "쉼(6) 1(1) 2(1) 5(4) | 쉼(4) 3(1) 6(1) 쉼(6) | 쉼(3) 5(1) 6(1) 1'(7) |", oct=1, vel=.42)
yang.play(17, "쉼(4) 1(1) 6,(1) 1(6) | 쉼(3) 3(3) 1(6) |", oct=1, vel=.45)

# ── 패드와 낮은 줄: 1도와 6도 사이에서 자리를 못 잡는다
pad = s.track('패드', vol=-8, rev=.6)
pad.play(1, "1,+5,(12) | 6,,+3,+5,(12) | 4,,+1,+6,(12) | 6,,+3,(6) 5,,+2,+5,(6) | 1,+5,+1(12) | 1,+5,(12) | 6,,+3,+6,(12) | 4,,+1,+6,(12) | 4,,+1,+5,(12) | 5,,+2,+6,(6) 6,,+3,+6,(6) | 5,,+2,+6,(24) |", vel=.55)
pad.play(13, "1,+5,+1(12) | 6,,+3,+6,(12) | 6,,+3,(6) 5,,+2,(6) | 쉼(12) | 4,,+1,+6,+1(12) | 6,,+3,+6,(12) | 6,,+3,(6) 6,,+1,(6) | 5,,+2,+6,(9) 쉼(3) |", vel=.6)
low = s.track('아쟁', vol=-9, pan=-.32, rev=.4)
low.play(5, "1,(10) 쉼(2) | 1,(7) 쉼(5) | 6,,(10) 쉼(2) | 4,,(8) 쉼(4) | 4,,(11.4) 쉼(.6) | 5,,(6) 6,,(5.4) 쉼(.6) | 5,,(11) 쉼(1) |", vel=(.45, .62))
low.play(17, "4,,(11.4) 쉼(.6) | 6,,(7) 쉼(5) |", vel=(.55, .68))


# ── 시계: 한 박에 한 번. 5~12마디와 16~18마디에서만
def tick(vel: float, k: int):
    r = rng_of('시계', k)
    f = 1500 if k % 2 else 1880
    return fade(modes([f, f * 1.62, f * 2.5], [1, .5, .25], [.05, .035, .02], .09, r), .0004, .02) * vel * .22


clock = s.track('박', vol=2, pan=-.05, rev=.3, name='시계')
for bar in (*range(5, 13), 16, 17, 18):
    for b in range(4):
        if (bar, b) not in ((16, 0), (16, 1)):
            clock.add(bar, tick(.55 + .1 * (b == 0), bar * 4 + b), pos=b * 3)

# ── 끊기는 순간: 하던 소리가 걸려서 되풀이되고 사라진다
cut = s.track('박', vol=3, rev=0, name='끊김', human=0)
g1 = gayageum(64, 1.0, .6, '', rng_of('걸림1'))
d1 = line('대금', [(0, 1.0, 59, .6, '')], rng_of('걸림2'))
d2 = line('대금', [(0, 1.2, 69, .72, '')], rng_of('걸림3'))
y1 = yanggeum(71, .5, .6, '', rng_of('걸림4'))
cut.add(4, stutter(g1, .5, .085, 5, 1), pos=8)
cut.add(8, stutter(d1, .6, .070, 4, 2), pos=9)
cut.add(16, stutter(y1, .20, .055, 9, 3), pos=0)
cut.add(18, stutter(d2, .7, .095, 7, 4), pos=7)

# ── 떨어져 나가는 조각: 아래로 흩어지는 짧은 신호음
bit = s.track('방울', vol=-9, pan=.3, rev=.5, echo=.3, name='조각')
r = rng_of('조각')
for bar, pos, n in ((4, 6, 5), (12, 3.5, 8), (15, 9, 6), (20, 4, 6)):
    for i in range(n):
        if r.random() < .8:
            m = (93, 90, 88, 86, 83, 81, 78, 76)[i % 8]
            x = crush(tone(hz(m), .07, (1, 0, .25)) * np.exp(-np.arange(int(.07 * SR)) / (.02 * SR)), 6, 3)
            bit.add(bar, fade(lp(x, 6000), .001, .01) * (.4 - .03 * i), pos=pos + i * .5)

s.track('범종', vol=-7, pan=0, rev=.5, tune=38).beat(5, '종', vel=.5).beat(13, '종', vel=.45)
s.track('징', vol=-3, rev=.5, tune=43).beat(17, '웅', vel=.5)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/void.png')
        print({k: round(float(v), 1) for k, v in s.levels.items()})
