"""효과음 전부. 결과는 public/assets/audio/sfx.mp3 와 sfx.json.

    python3 tools/audio/sfx.py               만들고 잰다
    python3 tools/audio/sfx.py /tmp/내폴더    다른 곳에 만든다

- 소리마다 앞머리(때리는 순간), 몸통, 여운을 따로 만들어 lay()로 쌓는다. lay는 겹마다 최고값을 1로 맞춘 뒤 세기를 곱한다
- @make의 셋째 값은 변주의 수다. 쓰는 쪽에서 돌아가며 고른다
- 음은 D장조 5음(레 미 파# 라 시)에서 고른다. 전투 중에 나는 소리는 레·솔·라만 써서 장조 곡에도 단조 곡에도 어울린다
- 크기는 가장 큰 0.2초의 K 가중 세기(dB)로 맞춘다. @make의 둘째 값이 목표다
"""
from __future__ import annotations

import os
import sys

import numpy as np
from scipy import signal

from kit import (HOP, OUT, SR, Arr, _drift, _smooth, ajaeng, bangul, beomjong, bp, buk, drive, env, eq, export_sfx, fade, gayageum, hp, hz, janggu, jing,
                 kkwaenggwari, limit, line, lp, modes, noise, read, reverb, rng_of, tone, yanggeum)

LONGEST = 1.6
SOUNDS: dict = {}  # 소리 → (만드는 함수, 몇 번째 변주, 목표 크기, 부르는 이름)

# 목표 크기(dB). 화면 소리는 여리게, 큰 기술과 보스는 조금 세게
FAINT, SOFT, SCREEN, MID, HIT, HUGE = -31, -25, -21, -18, -15.5, -13.5


def make(name: str, level: float, takes: int = 1):
    def deco(fn):
        for i in range(takes):
            SOUNDS[name + ('', '_b', '_c')[i]] = (fn, i, level, name)
        return fn
    return deco


# ───────────────────────── 재료 ─────────────────────────

def T(sec: float) -> Arr:
    return np.arange(int(sec * SR)) / SR


def pts(sec: float, p) -> Arr:
    """숫자 하나나 [(초, 값)...]을 곡선으로."""
    return np.full(int(sec * SR), float(p)) if np.isscalar(p) else env(sec, p)


def glide(sec: float, p) -> Arr:
    """주파수 곡선. 귀에 고르게 들리도록 로그로 잇는다."""
    return np.exp(env(sec, [(t, np.log(f)) for t, f in p])) if not np.isscalar(p) else pts(sec, p)


def dec(sec: float, tau: float, att: float = .0008) -> Arr:
    t = T(sec)
    return (1 - np.exp(-t / att)) * np.exp(-t / tau)


def unit(x: Arr) -> Arr:
    return x / (np.abs(x).max() + 1e-12)


def lay(*parts) -> Arr:
    """(시작 초, 세기, 소리)를 쌓는다."""
    n = max(int(t * SR) + len(x) for t, _, x in parts)
    y = np.zeros(n)
    for t, g, x in parts:
        i = int(t * SR)
        y[i:i + len(x)] += unit(x) * g
    return y


def air(sec: float, rng, f, width: float, amp, floor: float = 0.0) -> Arr:
    """가운데 주파수가 움직이는 잡음. f는 [(초, Hz)], width는 폭(옥타브), amp는 [(초, 세기)]."""
    fc = glide(sec, f)
    seg = 512 if fc.min() > 500 else 2048
    n = int(sec * SR)
    _, tt, Z = signal.stft(rng.standard_normal(n), SR, nperseg=seg, noverlap=seg * 3 // 4)
    ff = np.maximum(np.arange(seg // 2 + 1) * SR / seg, 20)[:, None]
    c = np.interp(tt, T(sec), fc)[None]
    Z = Z * (np.exp(-.5 * (np.log2(ff / c) / (width / 2)) ** 2) + floor) * np.sqrt(1000 / c)
    y = signal.istft(Z, SR, nperseg=seg, noverlap=seg * 3 // 4)[1]
    y = np.pad(y, (0, max(0, n - len(y))))[:n]
    return y * pts(sec, amp)


def thump(f1: float, f2: float, sec: float, tau: float, drop: float = .025, push: float = 1.6) -> Arr:
    """묵직한 저음. 높이가 뚝 떨어진다. 가죽처럼 어긋난 윗울림이 먼저 사라져야 전자 드럼처럼 들리지 않는다."""
    t = T(sec)
    ph = 2 * np.pi * np.cumsum(f2 + (f1 - f2) * np.exp(-t / drop)) / SR
    y = sum(a * np.sin(k * ph + j) * np.exp(-t / (tau * d)) for j, (k, a, d) in enumerate(((1, 1, 1), (1.59, .8, .75), (2.30, .7, .6), (3.16, .55, .45), (4.6, .35, .3))))
    return drive(y * (1 - np.exp(-t / .0012)) * .6, push, .15)


def burst(sec: float, rng, f1: float, f2: float, tau: float, att: float = .0004) -> Arr:
    """짧은 잡음 한 방. 살짝 눌러 두어야 저음 옆에서 묻히지 않는다."""
    return drive(unit(bp(noise(sec, rng), f1, f2, 1)) * 2.2, 1.0) * dec(sec, tau, att)


def grains(sec: float, rng, count: int, one, when=None) -> Arr:
    """작은 소리를 흩뿌린다. one(rng, 자리 0~1) → 소리. when(u) → 0~1 자리."""
    y = np.zeros(int((sec + .6) * SR))
    for u in np.sort(rng.random(count)):
        u = when(u) if when else u
        x = one(rng, u)
        i = int(u * sec * SR)
        y[i:i + len(x)] += x[:len(y) - i]
    return y[:int(sec * SR)]


def bubble(f: float, sec: float, rise: float = .6, tau: float | None = None) -> Arr:
    """물방울 하나. 높이가 올라가며 사라진다."""
    t = T(sec)
    return tone(f * (1 + rise * (t / sec) ** 1.5), sec) * dec(sec, tau or sec / 4, .002)


def chime(m: float, sec: float, rng, bright: float = 1.0, soft: float = .002) -> Arr:
    """맑은 종. 화면 소리와 회복에 쓴다."""
    a = np.array([1, .42, .2, .1, .05]) * bright ** np.arange(5)
    y = modes(hz(m) * np.array([1, 2.003, 3.01, 4.22, 5.43]), a, sec * np.array([1.1, .7, .45, .28, .18]), sec, rng)
    return fade(y * (1 - np.exp(-T(sec) / soft)), .001, sec * .3)


PLATE = np.array([1, 1.71, 2.43, 3.18, 4.27, 5.36, 6.61])


def steel(f: float, sec: float, rng, t60: float = .5, bright: float = .75) -> Arr:
    """쇠붙이 울림."""
    r = PLATE * rng.uniform(.985, 1.015, 7)
    a = bright ** np.arange(7) * rng.uniform(.7, 1.2, 7)
    return modes(np.r_[f * r, f * r[:4] + rng.uniform(3, 9, 4)], np.r_[a, a[:4] * .6], np.r_[t60 * r ** -.7, t60 * r[:4] ** -.7], sec, rng, glide=.01, tau=.02)


def coin(f: float, sec: float, rng) -> Arr:
    """엽전 하나."""
    return steel(f, sec, rng, .28, .62) * (1 - .3 * np.sin(2 * np.pi * 31 * T(sec))) + .5 * burst(sec, rng, 1500, 5000, .002)


def shine(sec: float, rng, count: int, notes=(86, 91, 93, 98), when=None) -> Arr:
    """반짝임. 레·솔·라만 흩뿌린다."""
    return grains(sec, rng, count, lambda r, u: chime(r.choice(notes), .35, r, .6) * r.uniform(.3, 1) * (1 - .6 * u), when)


def creak(sec: float, rng, rate, body=(310, 540, 870, 1380, 2100)) -> Arr:
    """나무가 삐걱댄다: 붙었다 미끄러지는 딸깍거림이 나무통을 울린다."""
    n = int(sec * SR)
    ph = np.cumsum(glide(sec, rate) * (1 + .22 * np.interp(np.arange(n), np.arange(n // HOP + 2) * HOP, _drift(n // HOP + 2, 14, rng)))) / SR
    x = np.zeros(n)
    at = np.nonzero(np.diff(np.floor(ph)))[0]
    x[at] = rng.uniform(.4, 1, len(at))
    ir = modes(np.array(body), [1, .9, .7, .4, .2], [.07, .06, .045, .03, .02], .1, rng)
    return signal.fftconvolve(x, ir)[:n]


def paper(sec: float, rng, amp, f=2300, count: int = 60) -> Arr:
    """종이: 스치는 소리 위에 잔구김."""
    crisp = grains(sec, rng, count, lambda r, u: burst(.012, r, 700, 3200, .002) * r.uniform(.2, 1) ** 2)
    return lp(unit(air(sec, rng, f, 1.6, 1)) * .55 + unit(crisp), 4200, 1) * pts(sec, amp)


def space(x: Arr, name: str, amount: float, tail: float = 0.0) -> Arr:
    """울림을 섞는다. tail만큼 길어진다."""
    x = np.pad(x, (0, int(tail * SR)))
    return x + reverb(x, name).mean(0) * amount


def wobble(sec: float, rng, rate: float, depth: float) -> Arr:
    """1 둘레에서 제멋대로 흔들리는 곡선."""
    n = int(sec * SR)
    k = n // HOP + 2
    return np.maximum(0, 1 + depth * np.interp(np.arange(n), np.arange(k) * HOP, _drift(k, rate, rng)))


# 모음마다 입안 울림 네 개(Hz)
VOWEL = {'아': (780, 1250, 2600, 3500), '어': (600, 1000, 2550, 3400), '오': (440, 820, 2500, 3300), '우': (330, 760, 2300, 3200), '으': (360, 1350, 2400, 3300),
         '이': (300, 2150, 2850, 3600), '에': (500, 1800, 2550, 3500), '크': (520, 900, 1700, 2600)}


def throat(sec: float, f0, rng, rough: float = 0.0, growl: float = 0.0, jitter: float = .01) -> Arr:
    """성대. rough는 떨림마다 세기가 들쭉날쭉한 정도, growl은 두 번에 한 번 약해지는 정도(으르렁)."""
    up = 4
    n = int(sec * SR)
    k = n // HOP + 2
    f = glide(sec, f0) * (1 + jitter * np.interp(np.arange(n), np.arange(k) * HOP, _drift(k, 25, rng)))
    ph = np.interp(np.arange(n * up) / up, np.arange(n), np.cumsum(f) / SR)
    c = np.floor(ph).astype(int)
    p = ph - c
    flow = np.where(p < .38, .5 - .5 * np.cos(np.pi * p / .38), np.where(p < .48, np.cos(np.pi / 2 * (p - .38) / .10), 0))  # 빨리 닫힐수록 힘준 목소리
    g = np.maximum(.05, 1 + rough * rng.standard_normal(c.max() + 2))[c] * (1 - growl * (c % 2))
    return unit(signal.resample_poly(np.diff(flow * g, prepend=0) * up, 1, up)[:n])


def mouth(x: Arr, shapes, size: float = 1.0, width: float = 1.0, floor: float = .015) -> Arr:
    """입. shapes = [(초, 모음)...] 사이를 이어 움직인다. size가 크면 몸집이 커서 울림이 낮다."""
    seg = 1024
    _, tt, Z = signal.stft(x, SR, nperseg=seg, noverlap=seg * 3 // 4)
    ff = np.arange(seg // 2 + 1)[:, None] * SR / seg
    at = [s[0] for s in shapes]
    H = np.full((len(ff), len(tt)), floor)
    for i, (bw, g) in enumerate(((95, 1), (120, .75), (180, .42), (260, .24))):
        fc = np.interp(tt, at, [VOWEL[s[1]][i] / size for s in shapes])[None]
        H = H + g / (1 + ((ff - fc) / (bw * width)) ** 2)
    H = H * np.sqrt(np.clip(ff / 400, .3, 5))  # 입 밖으로 나오며 밝아진다
    y = signal.istft(Z * H, SR, nperseg=seg, noverlap=seg * 3 // 4)[1]
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]


def cry(sec: float, f0, shapes, amp, rng, breath: float = .1, rough: float = .1, growl: float = 0.0, jitter: float = .01, size: float = 1.0, width: float = 1.0) -> Arr:
    """목소리 = 성대 + 숨, 입을 지난다."""
    src = throat(sec, f0, rng, rough, growl, jitter) + breath * bp(noise(sec, rng), 300, 7000, 1)
    return mouth(src, shapes, size, width) * pts(sec, amp)


def hum(sec: float, f, rng, shape: tuple, amp) -> Arr:
    """배음 몇 개를 더한 지속음. 세 겹이 조금씩 어긋나 두텁다."""
    fc = glide(sec, f)
    return sum(tone(fc * d, sec, shape) for d in (.996, 1.0, 1.005)) * pts(sec, amp)


def scale_run(notes, gap: float, sec: float, play) -> Arr:
    """음을 차례로 뜯는다. play(미디, 순서) → 소리."""
    return lay(*[(i * gap, .75 + .25 * i / len(notes), play(m, i)) for i, m in enumerate(notes)], (sec - .001, 0, np.ones(1)))[:int(sec * SR)]


# ───────────────────────── 화면 ─────────────────────────

@make('move', -28)
def _(r, i):
    s = .07
    return lay((0, 1, modes([hz(81), hz(81) * 2.76], [1, .3], [.06, .02], s, r)), (0, .16, burst(s, r, 1200, 4000, .003)))


@make('ok', SCREEN)
def _(r, i):
    return lay((0, .7, yanggeum(74, .1, .5, ring=.15)[:int(.22 * SR)]), (.055, 1, chime(81, .24, r, .8)), (0, .25, burst(.03, r, 900, 3500, .004)))


@make('cancel', SCREEN - 1)
def _(r, i):
    return lay((0, .8, chime(81, .1, r, .6)), (.05, 1, chime(74, .2, r, .6)), (0, .25, burst(.03, r, 500, 2200, .005)))


@make('open', SCREEN - 1)
def _(r, i):
    s = .2
    return lay((0, .5, air(s, r, [(0, 700), (.13, 2600), (s, 2600)], 1.5, [(0, 0), (.09, 1), (s, 0)])), (.05, .8, chime(74, .22, r, .5)), (.09, .8, chime(81, .2, r, .5)),
               (.02, .5, modes([420, 760, 1290], [1, .6, .3], [.06, .04, .03], .09, r)))


@make('close', SCREEN - 2)
def _(r, i):
    s = .17
    return lay((0, .5, air(s, r, [(0, 2300), (s, 600)], 1.5, [(0, 0), (.03, 1), (s, 0)])), (.01, .6, chime(74, .14, r, .5)), (.07, 1, modes([330, 590, 1010], [1, .6, .3], [.09, .05, .03], .12, r)))


@make('deny', SCREEN + 1.5)
def _(r, i):
    def knock(g):
        x = tone(hz(50), .11, (1, .5, .5, .25, .22, .1)) * dec(.11, .03, .002)
        return lay((0, g, drive(x, 1.4)), (0, .4 * g, modes([410, 690, 1130], [1, .7, .4], [.05, .04, .03], .11, r)))
    return lay((0, .85, knock(1)), (.095, 1, knock(1)))


@make('page', -23, 2)
def _(r, i):
    s = .3
    return lay((0, 1, paper(s, r, [(0, 0), (.05, .5), (.13, 1), (.17, .45), (.22, .8), (s, 0)], [(0, 1200), (.14, 2200), (s, 1500)])), (.2, .3, burst(.07, r, 250, 900, .015)))


def _type(m: float, vowel: str, size: float = 1.0):
    def fn(r, i):
        s = .058
        x = throat(s, [(0, hz(m) * 1.05), (.015, hz(m)), (s, hz(m) * .97)], r, 0, 0, .002)
        x = mouth(np.pad(x, (0, 300)), [(0, vowel)], size, 1.5)[:int(s * SR)]
        return lp(x, 3200, 1) * env(s, [(0, 0), (.004, 1), (.022, .8), (s, 0)])
    return fn


make('type_me', -29)(_type(62, '오'))
make('type_low', -29)(_type(54, '어', 1.15))
make('type_mid', -29)(_type(69, '오', .95))
make('type_high', -29.5)(_type(76, '우', .8))


@make('chat', SCREEN)
def _(r, i):  # 옛 메신저의 '똑똥'
    a = lay((0, 1, bubble(hz(81), .09, .12, .035)), (0, .5, chime(81, .1, r, .5)))
    b = lay((0, 1, bubble(hz(86), .2, .04, .06)), (0, .7, chime(86, .28, r, .5)))
    return space(lay((0, .8, a), (.085, 1, b)), 'room', .12, .05)


@make('login', MID - 1)
def _(r, i):  # 전화선이 이어지고 세상이 열린다
    s = 1.2
    dial = lay((0, 1, tone(941, .045) + tone(1336, .045)), (.065, 1, tone(770, .045) + tone(1209, .045)))
    rise = scale_run([62, 69, 74, 78, 81, 86], .075, 1.05, lambda m, k: chime(m, .75, r, .7) + .5 * chime(m - 12, .75, r, .5))
    return space(lay((0, .22, fade(dial, .004, .01)), (.13, 1, rise), (.1, .22, air(1.0, r, [(0, 500), (.5, 3000), (1, 2200)], 1.8, [(0, 0), (.45, 1), (1.0, 0)])), (.55, .22, shine(.5, r, 8))),
                 'hall', .22, .2)[:int(1.45 * SR)]


# ───────────────────────── 물건 ─────────────────────────

@make('coin', SCREEN + .5, 3)
def _(r, i):
    f = (1960, 2130, 1840)[i]
    return lay((0, .75, coin(f, .16, r)), (.055 + .01 * i, 1, coin(f * 1.335, .3, r)))


@make('buy', MID - 1.5)
def _(r, i):
    pouch = lay(*[(t, g, coin(f, .2, r)) for t, g, f in ((0, .6, 1760), (.05, .8, 2210), (.115, .7, 1980))])
    return lay((0, .7, pouch), (0, .4, burst(.12, r, 300, 1500, .03)), (.2, 1, modes([240, 455, 790, 1240], [1, .8, .4, .2], [.12, .08, .05, .03], .16, r)), (.2, .5, thump(170, 90, .12, .03)),
               (.21, .55, chime(81, .35, r, .6)), (.27, .6, chime(86, .4, r, .6)))


@make('equip', MID - 1.5)
def _(r, i):
    leather = air(.17, r, [(0, 900), (.1, 1700), (.17, 1100)], 1.8, [(0, 0), (.04, 1), (.08, .4), (.12, .9), (.17, 0)]) * wobble(.17, r, 60, .6)
    snap = lay((0, 1, steel(1180, .3, r, .22, .6)), (0, .7, burst(.03, r, 900, 4000, .004)), (.032, .7, steel(1510, .25, r, .16, .55)))
    return lay((0, .5, leather), (.15, .7, snap), (.152, 1, thump(190, 95, .16, .035)), (.152, .5, burst(.1, r, 250, 1100, .02)))


@make('chest', MID)
def _(r, i):
    latch = lay((0, 1, steel(760, .2, r, .12, .6)), (0, .8, burst(.04, r, 600, 3000, .006)), (.004, .8, thump(210, 120, .1, .025)))
    lid = creak(.42, r, [(0, 38), (.25, 74), (.42, 105)]) * env(.42, [(0, .2), (.2, 1), (.42, .2)])
    glow = scale_run([74, 78, 81, 86, 90], .055, .75, lambda m, k: chime(m, .5, r, .7))
    return space(lay((0, .9, latch), (.1, .5, lid), (.47, 1, thump(140, 75, .16, .04)), (.47, .45, modes([260, 480, 850], [1, .7, .4], [.1, .07, .05], .15, r)), (.5, .85, glow), (.55, .25, shine(.6, r, 9))),
                 'room', .15, .1)


@make('letter', SCREEN + 1)
def _(r, i):
    s = .42
    fold = paper(s, r, [(0, 0), (.03, .8), (.09, .3), (.15, .3), (.21, 1), (.3, .4), (s, 0)], [(0, 2600), (.2, 1700), (s, 2700)], 80)
    return space(lay((0, .75, fold), (.3, .75, gayageum(74, .4, .5, ring=.5)[:int(.8 * SR)]), (.42, .8, gayageum(81, .4, .55, ring=.5)[:int(.75 * SR)])), 'room', .2)


def _anvil(r, f=655, sec=.75) -> Arr:
    return lay((0, 1, steel(f, sec, r, .85, .86)), (0, .85, thump(230, 95, .2, .035)), (0, .6, burst(.05, r, 900, 4500, .005)), (0, .4, burst(.1, r, 200, 900, .02)))


@make('forge', MID + 1, 2)
def _(r, i):
    f = (655, 612)[i]
    return space(lay((0, 1, _anvil(r, f)), (.17, .28, steel(f * 1.01, .4, r, .3, .6))), 'room', .15)


@make('forge_ok', MID - 1)
def _(r, i):
    ring = scale_run([74, 81, 86, 90], .085, 1.0, lambda m, k: yanggeum(m, .3, .7, ring=.7)[:int(.9 * SR)])
    x = space(lay((0, .85, _anvil(r, hz(74), .6)), (.2, .9, ring), (.45, .22, shine(.7, r, 12)), (.455, .3, steel(hz(86), .8, r, .8, .5))), 'hall', .16, .1)
    return eq(x, 'pk', 3600, -5, .8)


@make('eat', SCREEN + 1)
def _(r, i):  # 와삭, 냠냠
    def chew(g, f):
        s = .13
        crunch = grains(s, r, 16, lambda q, u: burst(.02, q, 500, 3200, .003) * q.uniform(.3, 1))
        return lay((0, .8 * g, crunch), (0, .7 * g, mouth(burst(s, r, 200, 3000, .03, .006), [(0, '으'), (.08, '아')], 1, 1.6)), (.01, .6 * g, thump(f, f * .6, s, .03)))
    return lay((0, 1, chew(1, 210)), (.19, .75, chew(1, 180)), (.37, .65, chew(1, 170)))


@make('drink', SCREEN + 1)
def _(r, i):  # 꿀꺽 꿀꺽 캬
    def gulp(f):
        s = .13
        return lay((0, 1, tone(glide(s, [(0, f * 1.5), (.03, f * .8), (s, f * 2.1)]), s, (1, .3, .12)) * env(s, [(0, 0), (.02, 1), (.05, .35), (.09, .9), (s, 0)])),
                   (0, .25, burst(s, r, 300, 1400, .02)), (.075, .35, bubble(f * 3.1, .06, .8)))
    ah = mouth(noise(.42, r), [(0, '크'), (.08, '아'), (.42, '아')], 1, 1.3) * env(.42, [(0, 0), (.03, 1), (.12, .6), (.42, 0)])
    return lay((0, .8, gulp(205)), (.2, .9, gulp(220)), (.4, 1, gulp(212)), (.62, .42, lp(ah, 4500, 1)))


# ───────────────────────── 걷기와 둘레 ─────────────────────────

@make('step_grass', FAINT, 3)
def _(r, i):
    s = .13
    blades = grains(s, r, 22, lambda q, u: burst(.014, q, 900, 2900, .003) * q.uniform(.2, 1), lambda u: u ** 1.4 * .8)
    return lay((0, .5, air(s, r, 1500 + 200 * i, 1.8, [(0, 0), (.02, 1), (.05, .5), (.075, .7), (s, 0)])), (0, .55, blades), (.006, .3, thump(150, 85, .08, .014)))


@make('step_stone', FAINT, 3)
def _(r, i):
    s, f = .1, (690, 745, 640)[i]
    tap = modes(np.array([f, f * 1.63, f * 2.7]), [1, .6, .3], [.035, .025, .015], s, r)
    return lay((0, .8, tap), (0, .3, burst(s, r, 500, 1900, .005)), (0, .45, thump(190, 100, s, .013)), (.028, .10, burst(.05, r, 700, 2200, .012, .004)))


@make('step_wood', FAINT + .5, 3)
def _(r, i):
    s, f = .14, (182, 196, 170)[i]
    return lay((0, 1, modes(np.array([f, f * 1.72, f * 2.9, f * 4.6]), [1, .7, .4, .15], [.11, .08, .05, .03], s, r)), (0, .35, burst(s, r, 400, 2200, .005)))


@make('step_water', FAINT + 1, 3)
def _(r, i):
    s = .2
    drops = grains(s, r, 7, lambda q, u: bubble(q.uniform(500, 1500), .05, .7) * q.uniform(.3, 1), lambda u: .1 + .75 * u)
    return lay((0, .6, air(s, r, [(0, 900), (.05, 2000), (s, 1200)], 1.8, [(0, 0), (.012, 1), (.07, .45), (s, 0)])), (0, .7, drops), (0, .7, thump(200, 90, .1, .022)))


@make('gate', MID)
def _(r, i):  # 큰 나무문
    c = creak(.75, r, [(0, 27), (.3, 52), (.55, 40), (.75, 66)], (180, 330, 560, 940, 1500)) * env(.75, [(0, .3), (.15, 1), (.35, .5), (.55, .9), (.75, .1)])
    drag = air(.8, r, 260, 1.8, [(0, 0), (.15, .8), (.7, .6), (.8, 0)]) * wobble(.8, r, 18, .5)
    shut = lay((0, 1, thump(120, 52, .45, .09)), (0, .5, modes([145, 262, 410, 690], [1, .8, .5, .3], [.3, .2, .14, .08], .4, r)), (0, .4, burst(.2, r, 250, 1800, .02)))
    return space(lay((0, .5, c), (0, .3, drag), (.78, 1, shut), (.86, .3, steel(420, .3, r, .2, .6))), 'cave', .18, .25)


@make('shrine', MID - 2)
def _(r, i):  # 서낭당 방울
    bow = lay((0, 1, bangul('랑', .7, r)), (.42, .7, bangul('랑', .6, r)))
    return space(lay((0, .7, bow), (0, .55, chime(62, 1.1, r, .5, .02)), (.05, .45, chime(69, 1.0, r, .5, .02)), (.42, .35, chime(81, .8, r, .5, .01))), 'hall', .3, .15)


@make('spring', SCREEN + 1)
def _(r, i):  # 퐁, 졸졸
    s = 1.2
    brook = grains(s, r, 75, lambda q, u: bubble(q.uniform(420, 1700), q.uniform(.03, .09), q.uniform(.3, .9)) * q.uniform(.1, 1) ** 2)
    drops = lay((0, 1, bubble(620, .12, .9)), (.3, .7, bubble(840, .1, .9)), (.72, .6, bubble(730, .1, .9)))
    return space(lay((0, .55, brook * env(s, [(0, .3), (.2, 1), (.8, .8), (s, 0)])), (0, .13, air(s, r, 1500, 2, [(0, 0), (.2, 1), (s, 0)])), (0, .9, drops), (.12, .3, chime(81, .9, r, .5, .01)), (.32, .3, chime(86, .8, r, .5, .01))),
                 'hall', .2)


@make('stone', SCREEN)
def _(r, i):  # 돌탑에 돌 하나
    def clack(f, g):
        return g * lay((0, 1, modes(f * np.array([1, 1.58, 2.31, 3.4]), [1, .8, .5, .2], [.05, .04, .03, .015], .1, r)), (0, .5, burst(.1, r, 600, 3000, .004)), (0, .6, thump(260, 150, .1, .015)))
    return space(lay((0, 1, clack(880, 1)), (.1, .4, clack(960, 1)), (.155, .22, clack(930, 1)), (.19, .12, clack(990, 1)), (.02, .15, air(.2, r, 1300, 1.6, [(0, 0), (.06, 1), (.2, 0)]))), 'room', .15, .05)


# ───────────────────────── 전투 ─────────────────────────

def _swing(r, sec: float, lo: float, hi: float, width: float = 1.2) -> Arr:
    """휘두르는 바람."""
    top = sec * .55
    return air(sec, r, [(0, lo), (top, hi), (sec, lo * 1.2)], width, [(0, 0), (top * .6, .35), (top, 1), (sec, 0)])


def _cut(r, f: float = 150, weight: float = 1.0, k: float = 1.0) -> Arr:
    """베이는 순간: 저음 + 찢기는 잡음 + 칼날 울림."""
    return lay((0, weight, thump(f * 1.6, f * .42, .22, .045 * k)), (0, .75, burst(.12, r, 700, 3600, .012 * k)), (.004, .45, air(.13, r, [(0, 3000), (.13, 900)], 1.4, [(0, 1), (.13, 0)])),
               (0, .16, steel(1750 * r.uniform(.95, 1.05), .22, r, .2, .6)))


@make('slash', HIT - 1, 3)
def _(r, i):
    return lay((0, .5, _swing(r, .12, 1100, (3000, 3400, 2700)[i])), (.06, 1, _cut(r, (150, 165, 138)[i])))


@make('slash2', HIT - .5)
def _(r, i):
    return lay((0, .5, _swing(r, .11, 1200, 3200)), (.055, .85, _cut(r, 165)), (.13, .5, _swing(r, .11, 1000, 2700)), (.185, 1, _cut(r, 138, 1, 1.2)))


@make('bigslash', HUGE - .5)
def _(r, i):
    wind = air(.34, r, [(0, 350), (.26, 2600), (.34, 1000)], 1.4, [(0, 0), (.15, .25), (.25, 1), (.34, 0)])
    hit = lay((0, 1, thump(230, 44, .6, .13, .04, 2.2)), (0, .7, burst(.3, r, 500, 3000, .03)), (.01, .45, air(.45, r, [(0, 2600), (.45, 400)], 1.6, [(0, 1), (.1, .5), (.45, 0)])), (0, .2, steel(980, .6, r, .6, .7)),
              (.03, .25, burst(.4, r, 120, 500, .09)))
    return space(lay((0, .5, wind), (.24, 1, hit)), 'room', .2, .1)


@make('stab', HIT - 1, 2)
def _(r, i):
    f = (1, 1.1)[i]
    dart = air(.075, r, [(0, 1500), (.06, 4200 * f), (.075, 3000)], .9, [(0, 0), (.055, 1), (.075, 0)])
    hit = lay((0, 1, thump(320 * f, 85, .14, .028, .012)), (0, .7, burst(.06, r, 900, 3800, .005)), (.012, .4, burst(.1, r, 350, 1500, .02, .003)), (0, .14, steel(2050 * f, .16, r, .14, .5)))
    return lay((0, .45, dart), (.055, 1, hit))


@make('blunt', HIT - .5, 2)
def _(r, i):
    f = (1, .9)[i]
    return lay((0, .3, _swing(r, .1, 500, 1500)), (.05, 1, thump(210 * f, 50 * f, .32, .07, .03, 2.0)), (.05, .55, modes(np.array([265, 430, 710, 1130]) * f, [1, .8, .5, .3], [.09, .07, .04, .025], .14, r)),
               (.05, .7, burst(.1, r, 400, 2600, .009)), (.055, .35, burst(.2, r, 150, 700, .035)))


@make('claw', HIT - 1, 2)
def _(r, i):
    rip = lambda f: air(.1, r, [(0, f * 1.5), (.1, f * .6)], 1.1, [(0, 0), (.008, 1), (.04, .5), (.1, 0)]) * wobble(.1, r, 120, .7)
    g = (.03, .036)[i]
    return lay(*[(k * g, (.75, .85, 1)[k], rip((2700, 2300, 1950)[k] * (1, .93)[i])) for k in range(3)], (0, .75, thump(240, 70, .2, .04)), (g * 2, .5, thump(180, 65, .16, .03)), (0, .4, burst(.06, r, 700, 3000, .006)))


@make('bite', HIT - 1, 2)
def _(r, i):
    f = (1, .9)[i]
    teeth = lambda: modes(np.array([820, 1370, 2150, 3000]) * f * r.uniform(.96, 1.04), [1, .8, .5, .2], [.03, .025, .018, .01], .05, r) + .6 * burst(.05, r, 900, 3500, .003)
    crunch = grains(.13, r, 20, lambda q, u: burst(.016, q, 450, 2600, .003) * q.uniform(.3, 1) * (1 - .6 * u))
    return lay((0, .6, teeth()), (.045, 1, teeth()), (.045, 1, thump(210 * f, 72, .2, .04)), (.055, .65, crunch), (.05, .35, burst(.12, r, 250, 1000, .03)))


@make('crit', HUGE - 1)
def _(r, i):
    snap = lay((0, 1, burst(.05, r, 1000, 4500, .005)), (0, .8, modes([520, 1240, 1980], [1, .8, .5], [.05, .04, .03], .1, r)))
    return space(lay((0, .85, snap), (.03, .75, _cut(r, 170)), (.03, .8, burst(.09, r, 1100, 4200, .014)), (.03, .8, thump(290, 52, .5, .10, .035, 2.4)), (.03, .5, kkwaenggwari('갱', .9, r)[:int(.55 * SR)]), (.045, .55, air(.4, r, [(0, 2800), (.4, 500)], 1.5, [(0, 1), (.4, 0)])),
                     (.03, .3, burst(.4, r, 130, 600, .08))), 'room', .2, .08)


@make('miss', SCREEN, 2)
def _(r, i):
    s = (.22, .25)[i]
    return lay((0, 1, _swing(r, s, 480, (1700, 1450)[i], 1.0)), (.02, .35, _swing(r, s - .02, 1100, 3200, .8)))


@make('block', HIT - 1, 2)
def _(r, i):
    f = (560, 505)[i]
    return space(lay((0, .75, steel(f, .45, r, .38, .72)), (0, .85, thump(240, 88, .2, .04)), (0, .6, burst(.05, r, 700, 3600, .005)), (0, .5, modes([205, 370, 610], [1, .8, .5], [.12, .08, .05], .16, r))), 'room', .15, .04)


@make('counter', HIT)
def _(r, i):
    parry = lay((0, 1, steel(840, .4, r, .4, .75)), (0, .7, burst(.04, r, 900, 4000, .004)), (0, .5, thump(260, 130, .1, .02)))
    slide = air(.16, r, [(0, 1500), (.16, 3800)], .6, [(0, .2), (.12, 1), (.16, 0)])
    return lay((0, .75, parry), (.05, .22, slide), (.15, .4, _swing(r, .11, 1100, 3000)), (.2, 1, _cut(r, 150, 1, 1.3)))


@make('hurt', HIT - 1.5, 2)
def _(r, i):
    f = (1, 1.08)[i]
    yelp = tone(glide(.15, [(0, 430 * f), (.15, 170 * f)]), .15, (1, .5, .33, .2, .12)) * env(.15, [(0, 0), (.004, 1), (.06, .6), (.15, 0)])  # 옛 게임의 '윽'
    return lay((0, .9, thump(250 * f, 92, .18, .036, .02, 2.0)), (0, .75, burst(.09, r, 450, 2500, .012)), (.006, .45, lp(yelp, 2200)), (0, .4, burst(.15, r, 200, 800, .03)))


@make('ko', MID + 1)
def _(r, i):  # 쓰러져 흩어진다
    drop = tone(glide(.38, [(0, 520), (.38, 70)]), .38, (1, .4, .28, .14, .1)) * env(.38, [(0, 0), (.005, 1), (.2, .6), (.38, 0)])
    dust = air(.55, r, [(0, 2200), (.55, 700)], 2.0, [(0, 0), (.02, 1), (.15, .45), (.55, 0)])
    return space(lay((0, .5, lp(drop, 1800)), (0, .7, burst(.08, r, 500, 2800, .009)), (.2, 1, thump(140, 48, .32, .07)), (.2, .5, dust), (.27, .25, thump(120, 60, .2, .04)), (.28, .16, shine(.35, r, 8, (81, 86, 91), lambda u: u ** 1.5))),
                 'room', .18, .1)


@make('ko_ally', MID + 1.5)
def _(r, i):  # 동료가 쓰러진다: 무릎, 몸, 꺾이는 아쟁
    fall = lay((0, .6, thump(170, 75, .2, .045)), (.17, 1, thump(130, 42, .5, .11, .04, 2.0)), (.17, .5, burst(.2, r, 200, 1400, .03)), (.2, .15, steel(690, .3, r, .25, .6)), (.33, .1, steel(860, .3, r, .18, .6)))
    moan = line('아쟁', [(0, .3, 57, .8, '*'), (.3, .55, 50, .7, '_')], r)
    return space(lay((0, 1, fall), (.18, .55, moan[:int(1.15 * SR)])), 'hall', .25, .1)


@make('revive', MID)
def _(r, i):
    run = scale_run([62, 67, 69, 74, 79, 81, 86], .06, 1.2, lambda m, k: gayageum(m, .4, .55, ring=.7)[:int(1.0 * SR)])
    beam = air(.9, r, [(0, 500), (.6, 3000), (.9, 2500)], 1.6, [(0, 0), (.45, 1), (.9, 0)])
    glow = sum(chime(m, 1.0, r, .5, .05) for m in (74, 81, 86, 93))
    return space(lay((0, .85, run), (0, .22, beam), (.42, .7, glow), (.45, .2, shine(.7, r, 14)), (.42, .4, thump(150, 73, .3, .08))), 'hall', .25, .1)


@make('heal', MID - 1)
def _(r, i):
    bells = scale_run([74, 81, 79, 86], .085, .95, lambda m, k: chime(m, .65, r, .55, .006))
    dew = lay(*[(t, g, bubble(f, .09, .5)) for t, g, f in ((0, .6, 700), (.12, .7, 930), (.23, .6, 1180))])
    return space(lay((0, 1, bells), (0, .3, dew), (0, .4, hum(.9, [(0, hz(62)), (.9, hz(62))], r, (1, .3, .1), [(0, 0), (.25, 1), (.9, 0)])), (.2, .14, shine(.6, r, 9))), 'hall', .22, .08)


@make('buff', MID)
def _(r, i):
    s = .5
    rise = hum(s, [(0, hz(50)), (.28, hz(62)), (s, hz(62))], r, (1, .6, .5, .35, .25, .15), [(0, 0), (.25, 1), (s, 0)])
    return space(lay((0, .55, lp(rise, 1800)), (0, .3, air(s, r, [(0, 500), (.3, 2600), (s, 2000)], 1.3, [(0, 0), (.27, 1), (s, 0)])), (.26, .75, yanggeum(74, .2, .8, ring=.4)[:int(.5 * SR)]), (.33, .9, yanggeum(81, .3, .85, ring=.5)[:int(.55 * SR)]),
                     (.26, .75, thump(190, 74, .22, .05))), 'room', .2, .05)


@make('debuff', MID)
def _(r, i):
    s = .62
    v = 1 + .035 * np.sin(2 * np.pi * 9 * T(s))
    fall = sum(tone(glide(s, [(0, 330 * d), (s, 98 * d)]) * v, s, (1, .55, .4, .28, .18, .1)) for d in (1, 1.06, .943))
    return space(lay((0, 1, lp(fall, 1500) * env(s, [(0, 0), (.02, 1), (.4, .6), (s, 0)])), (0, .35, air(s, r, [(0, 2000), (s, 350)], 1.4, [(0, 0), (.05, 1), (s, 0)])), (.02, .6, thump(150, 58, .3, .06))), 'room', .2, .05)


@make('status', MID - 1)
def _(r, i):  # 어질어질
    s = .55
    f = 370 * 2 ** (.28 * np.sin(2 * np.pi * (5.5 * T(s) + 3.5 * T(s) ** 2)) - .5 * T(s))
    return space(lay((0, 1, lp(tone(f, s, (1, .3, .3, .1, .12)), 2400) * env(s, [(0, 0), (.015, 1), (.35, .6), (s, 0)])), (0, .35, tone(f * 1.414, s) * env(s, [(0, 0), (.03, 1), (s, 0)])), (0, .4, burst(.08, r, 400, 1800, .01))), 'room', .2, .04)


@make('charge', MID)
def _(r, i):  # 기 모으기: 점점 잦아지는 떨림
    s = 1.15
    t = T(s)
    trem = .62 + .38 * np.sin(2 * np.pi * (5 * t + 9 * t ** 2))
    core = hum(s, [(0, hz(45)), (s, hz(57))], r, (1, .7, .55, .4, .3, .2, .15), [(0, 0), (.9, 1), (1.08, 1), (s, 0)])
    pull = air(s, r, [(0, 400), (s, 2800)], 1.2, [(0, 0), (1.0, 1), (s, 0)])
    return space(lay((0, 1, lp(core, 1400) * trem), (0, .4, pull * trem), (.25, .16, shine(.85, r, 16, (81, 86, 91, 93), lambda u: u ** .6))), 'room', .15, .06)


@make('interrupt', HIT - 1)
def _(r, i):  # 쨍강, 기운이 꺼진다
    glass = lay(*[(t, g, modes(np.array([1, 1.63, 2.41]) * f, [1, .6, .3], [.16, .1, .06], .22, r)) for t, g, f in ((0, 1, 1320), (.018, .7, 1730), (.05, .5, 2110), (.09, .35, 1560))])
    sag = tone(glide(.36, [(0, 480), (.36, 62)]), .36, (1, .5, .35, .2)) * env(.36, [(0, 0), (.004, 1), (.36, 0)])
    return space(lay((0, .55, glass), (0, .7, burst(.05, r, 800, 4000, .006)), (0, .9, thump(250, 72, .2, .045)), (.02, .55, lp(sag, 1600))), 'room', .18, .04)


@make('flee', SCREEN + 2)
def _(r, i):  # 후다닥
    step = lambda g: lay((0, g, thump(190, 95, .07, .016)), (0, .5 * g, burst(.05, r, 600, 2800, .008)))
    return lay(*[(t, g, step(1)) for t, g in ((0, 1), (.085, .9), (.165, .75), (.24, .58), (.31, .42), (.378, .28), (.44, .16))], (0, .35, air(.5, r, [(0, 1700), (.12, 2400), (.5, 700)], 1.4, [(0, 0), (.08, 1), (.5, 0)])))


@make('momentum', MID + 2)
def _(r, i):  # 두두두두 둥! 기세가 찼다
    ts = np.cumsum(np.r_[0, np.linspace(.075, .042, 9)])
    roll = lay(*[(t, .25 + .5 * k / 9, buk('두', .5 + .04 * k, r)[:int(.25 * SR)]) for k, t in enumerate(ts)])
    hit = lay((0, 1, buk('둥', 1, r, size=1.6)[:int(.75 * SR)]), (0, .4, kkwaenggwari('갱', .8, r)[:int(.7 * SR)]), (0, .4, jing('징', .8, r, tune=50, sec=1.0)), (0, .4, yanggeum(74, .3, .9, ring=.6)[:int(.75 * SR)]), (.01, .4, yanggeum(81, .3, .9, ring=.6)[:int(.75 * SR)]))
    return space(lay((0, .6, roll), (.05, .3, air(.55, r, [(0, 500), (.5, 3000), (.55, 2500)], 1.3, [(0, 0), (.5, 1), (.55, 0)])), (.56, 1, hit)), 'room', .2, .06)


@make('encounter', HUGE - 1)
def _(r, i):  # 두둥! 화면이 갈라진다
    hit = lay((0, 1, buk('둥', 1, r, size=1.6)[:int(.9 * SR)]), (0, .75, thump(170, 42, .5, .12, .04, 2.2)), (0, .4, jing('징', .9, r, tune=50, sec=1.0)), (0, .3, kkwaenggwari('캣', .9, r)), (0, .4, burst(.2, r, 300, 2500, .02)))
    return space(lay((0, .32, air(.36, r, [(0, 350), (.33, 2800), (.36, 2000)], 1.4, [(0, 0), (.2, .3), (.33, 1), (.36, 0)])), (.2, .55, buk('둥', .8, r)[:int(.3 * SR)]), (.33, 1, hit), (.36, .3, line('태평소', [(0, .32, 69, .8, '*/')], r))), 'hall', .2, .1)


@make('combo', HUGE - .5)
def _(r, i):  # 두 사람의 얼굴이 엇갈려 지나간다: 휙, 챙, 휙, 챙, 쾅
    dash = lambda lo, hi: air(.24, r, [(0, lo), (.16, hi), (.24, lo)], 1.3, [(0, 0), (.15, 1), (.24, 0)])
    clang = lambda f: lay((0, 1, steel(f, .4, r, .35, .72)), (0, .8, burst(.04, r, 800, 3800, .005)), (0, .9, thump(220, 90, .16, .035)))
    end = lay((0, 1, thump(230, 41, .6, .14, .045, 2.4)), (0, .8, buk('둥', 1, r, size=1.6)[:int(.8 * SR)]), (0, .35, kkwaenggwari('갱', .9, r)[:int(.7 * SR)]), (0, .4, jing('징', .9, r, tune=50, sec=.9)), (0, .5, burst(.3, r, 400, 3000, .03)))
    call = line('태평소', [(0, .13, 69, .8, '*'), (.13, .5, 74, .95, '*~')], r)
    return space(lay((0, .4, dash(700, 2700)), (.15, .5, clang(784)), (.27, .4, dash(900, 3200)), (.42, .55, clang(880)), (.54, .3, call[:int(.8 * SR)]), (.56, .35, dash(400, 2600)), (.68, 1, end)), 'hall', .16, .05)


@make('levelup', MID + 1)
def _(r, i):  # 주제가의 첫 도막이 솟아오른다: 라 레 미 파# 라 레
    mel = [(0, 69), (.12, 74), (.24, 76), (.36, 78), (.48, 81)]
    pluck = lay(*[(t, .8, yanggeum(m, .3, .8, ring=.6)[:int(.8 * SR)]) for t, m in mel], (.66, 1, yanggeum(86, .5, .9, ring=.8)[:int(.8 * SR)]), (.66, .6, yanggeum(78, .5, .8, ring=.8)[:int(.8 * SR)]))
    wind = line('피리', [(0, .12, 69, .6, ''), (.12, .12, 74, .65, ''), (.24, .12, 76, .7, ''), (.36, .12, 78, .72, ''), (.48, .18, 81, .8, ''), (.66, .52, 86 - 12, .85, '~')], r)
    drum = lay((0, .5, janggu('덕', .6, r)), (.24, .5, janggu('덕', .6, r)), (.48, .4, janggu('기', .6, r)), (.66, 1, janggu('덩', .9, r)))
    return space(lay((0, 1, pluck), (0, .45, wind), (0, .5, drum), (.66, .2, shine(.7, r, 14)), (.66, .3, chime(62, .8, r, .6, .004))), 'hall', .18)


@make('learn', MID - 1)
def _(r, i):  # 책장이 넘어가고 깨달음
    flip = paper(.3, r, [(0, 0), (.06, 1), (.12, .4), (.18, .9), (.3, 0)], [(0, 1600), (.15, 2900), (.3, 1900)])
    run = scale_run([74, 76, 81], .12, 1.0, lambda m, k: gayageum(m, .4, .6, ring=.8)[:int(.9 * SR)])
    return space(lay((0, .5, flip), (.22, 1, run), (.46, .5, chime(93, .6, r, .5, .003)), (.46, .4, chime(69, .7, r, .5, .01))), 'hall', .22, .08)


@make('mastery', MID)
def _(r, i):  # 몸에 밴다: 낮은 종과 맑은 두 음
    return space(lay((0, .75, beomjong('종', .7, r, tune=50, sec=1.4)), (0, .6, thump(140, 73, .3, .08)), (.14, .7, yanggeum(81, .4, .8, ring=.8)[:int(1.0 * SR)]), (.32, .85, yanggeum(86, .5, .85, ring=.9)[:int(1.1 * SR)]),
                     (.14, .35, chime(74, 1.1, r, .5, .01)), (.36, .16, shine(.8, r, 12))), 'hall', .2, .1)


# ───────────────────────── 기술 ─────────────────────────

def _flame(r, sec: float, amp, low: float = 420, flutter: float = 13) -> Arr:
    """불길: 낮게 펄럭이는 잡음 + 탁탁 튀는 불티."""
    body = air(sec, r, [(0, low * 1.8), (sec * .3, low * 1.3), (sec, low * .7)], 2.2, amp, .02) * wobble(sec, r, flutter, .55)
    lick = air(sec, r, [(0, 2100), (sec, 1100)], 1.6, amp) * wobble(sec, r, flutter * 1.7, .8)
    spark = grains(sec, r, int(38 * sec), lambda q, u: burst(.012, q, 900, 4200, .0016) * q.uniform(.15, 1) ** 2) * pts(sec, amp) ** .5
    return lay((0, 1, body), (0, .5, lick), (0, .4, spark))


@make('fire', HIT - 1, 2)
def _(r, i):
    s = (.75, .8)[i]
    puff = air(.16, r, [(0, 500), (.09, 1700), (.16, 900)], 1.7, [(0, 0), (.08, 1), (.16, 0)])
    return space(lay((0, .5, puff), (.06, 1, _flame(r, s, [(0, 0), (.03, 1), (.18, .7), (.4, .35), (s, 0)])), (.06, .8, thump(130, 52, .3, .07))), 'room', .12)


@make('bigfire', HUGE - .5)
def _(r, i):
    s = 1.25
    suck = air(.24, r, [(0, 2200), (.24, 500)], 1.4, [(0, 0), (.2, 1), (.24, 0)])
    boom = lay((0, 1, thump(170, 38, .8, .18, .05, 2.4)), (0, .5, burst(.4, r, 300, 2200, .05, .002)))
    return space(lay((0, .3, suck), (.2, 1, boom), (.2, .85, _flame(r, s, [(0, 0), (.02, 1), (.3, .75), (.7, .4), (s, 0)], 330, 11))), 'hall', .15, .1)


def _zap(r, sec: float, rate: float = 95) -> Arr:
    """전기: 들쭉날쭉 튀는 불꽃이 목구멍처럼 좁은 틈을 지난다."""
    buzz = throat(sec, [(0, rate * 1.6), (sec * .3, rate), (sec, rate * .8)], r, .7, .4, .12)
    arc = np.repeat(r.choice([0, .35, 1], int(sec / .011) + 1, p=[.3, .3, .4]), int(.011 * SR) + 1)[:int(sec * SR)]
    arc = signal.sosfiltfilt(signal.butter(1, 400, 'low', fs=SR, output='sos'), arc)
    x = mouth(buzz + .3 * noise(sec, r) * np.abs(buzz), [(0, '에'), (sec * .4, '아'), (sec, '어')], .8, 3.0, .05)
    return drive(unit(eq(hp(x, 450), 'hs', 1800, 6)) * arc, 2.2)


@make('shock', HIT - 1, 2)
def _(r, i):
    s = .42
    return space(lay((0, 1, burst(.05, r, 800, 4500, .005)), (0, .6, thump(280, 90, .16, .03, .015)), (.005, 1, _zap(r, s, (92, 104)[i]) * env(s, [(0, 1), (.12, .6), (.3, .35), (s, 0)])), (.17, .35, burst(.04, r, 900, 4000, .004)), (.29, .2, burst(.04, r, 900, 4000, .004))), 'room', .15, .05)


@make('thunder', HUGE)
def _(r, i):  # 갈라지고, 떨어지고, 구른다
    s = 1.5
    tear = lay(*[(t, g, burst(.09, r, 500, 4200, .010)) for t, g in ((0, .6), (.022, .45), (.045, 1), (.078, .5), (.105, .75), (.16, .35))])
    boom = thump(150, 34, .9, .24, .06, 2.6)
    roll = air(s, r, [(0, 520), (.4, 260), (s, 130)], 2.8, [(0, .4), (.08, 1), (.5, .55), (.9, .4), (s, 0)], .01) * wobble(s, r, 7, .7)
    return space(lay((0, 1, tear), (.04, .9, boom), (.04, .9, drive(unit(roll), 1.8)), (.04, .25, _zap(r, .25, 80) * env(.25, [(0, 1), (.25, 0)]))), 'cave', .15)[:int(1.58 * SR)]


@make('frost', MID + 1)
def _(r, i):  # 쩌적 얼어붙는다
    s = .85
    ice = grains(s, r, 26, lambda q, u: modes(np.array([1, 1.71, 2.6]) * q.uniform(1050, 2300), [1, .5, .25], [.12, .07, .04], .16, q) * q.uniform(.15, 1) * (1 - .5 * u), lambda u: u ** 1.6)
    crackle = grains(.4, r, 30, lambda q, u: burst(.02, q, 600, 3400, .003) * q.uniform(.2, 1), lambda u: u ** .8)
    return space(lay((0, .5, air(s, r, [(0, 1900), (.3, 1000), (s, 1500)], 1.6, [(0, 0), (.08, 1), (.4, .4), (s, 0)])), (.05, .55, crackle), (.1, .6, ice), (.3, .9, thump(260, 95, .2, .04, .015)), (.3, .6, burst(.12, r, 600, 3200, .012)), (.3, .35, chime(81, .55, r, .8)), (.31, .3, chime(86, .5, r, .8))),
                 'hall', .2, .06)


@make('wind', MID)
def _(r, i):
    s = 1.05
    a = [(0, 0), (.3, 1), (.5, .5), (.68, .85), (s, 0)]
    whistle = air(s, r, [(0, 700), (.3, 1250), (.5, 900), (.7, 1150), (s, 650)], .16, a)
    return lay((0, 1, air(s, r, [(0, 350), (.3, 1300), (.5, 700), (.7, 1100), (s, 400)], 1.7, a)), (0, .55, whistle), (.1, .3, air(.9, r, [(0, 2400), (.3, 3300), (.9, 1700)], 1.0, [(0, 0), (.25, 1), (.9, 0)])))


@make('quake', HUGE)
def _(r, i):
    s = 1.35
    a = [(0, .3), (.06, 1), (.5, .7), (s, 0)]
    rumble = drive(unit(air(s, r, [(0, 120), (.2, 85), (s, 60)], 1.8, a, .004) * wobble(s, r, 11, .7)), 2.2)
    rocks = grains(s, r, 34, lambda q, u: (modes(np.array([1, 1.7, 2.6]) * q.uniform(260, 900), [1, .7, .4], [.06, .05, .03], .1, q) + .7 * burst(.1, q, 300, 2200, .008)) * q.uniform(.15, 1) ** 1.5 * (1 - .7 * u), lambda u: .05 + .9 * u)
    return space(lay((0, 1, thump(140, 36, .7, .17, .05, 2.6)), (0, .5, burst(.25, r, 250, 1800, .03)), (0, .95, rumble), (.03, .6, rocks), (.24, .5, thump(110, 38, .5, .1, .04, 2.2)), (0, .25, air(s, r, 480, 1.8, a) * wobble(s, r, 14, .8))), 'cave', .12, .1)


@make('roar', HUGE - .5)
def _(r, i):  # 사람의 기합: 으랴아아!
    s = 1.05
    f = [(0, 130), (.1, 175), (.35, 235), (.7, 205), (s, 120)]
    a = [(0, 0), (.04, .7), (.12, .6), (.2, 1), (.65, .85), (s, 0)]
    v = [(0, '으'), (.09, '으'), (.2, '아'), (.8, '아'), (s, '어')]
    main = cry(s, f, v, a, r, .13, .14, .25, .014, 1.08, 1.3)
    second = cry(s, [(t, q * .745) for t, q in f], v, a, r, .1, .15, .3, .014, 1.2, 1.3)
    return space(lay((0, 1, drive(unit(main), 1.8)), (.015, .55, drive(unit(second), 1.6)), (.16, .5, thump(140, 45, .5, .12)), (.12, .25, air(.8, r, [(0, 600), (.25, 1700), (.8, 600)], 1.5, [(0, 0), (.15, 1), (.8, 0)]))), 'hall', .2, .1)


def _splash(r, sec: float, size: float = 1.0) -> Arr:
    """물이 튄다: 덩어리 + 물거품 + 뒤늦게 떨어지는 방울."""
    k = 1 / size
    froth = grains(sec, r, int(60 * sec), lambda q, u: bubble(q.uniform(350, 1500) * k, q.uniform(.03, .08), q.uniform(.3, 1)) * q.uniform(.1, 1) ** 1.5 * (1 - .5 * u), lambda u: .04 + .9 * u ** 1.3)
    return lay((0, .8, air(sec, r, [(0, 700 * k), (.06, 1900 * k), (sec, 800 * k)], 2.1, [(0, 0), (.02, 1), (.12, .55), (sec, 0)])), (0, .7, froth), (0, .8, thump(210 * k, 70 * k, .3, .05 * size, .03)))


@make('water', HIT - 1)
def _(r, i):
    return space(lay((0, .4, air(.14, r, [(0, 500), (.14, 1500)], 1.3, [(0, 0), (.11, 1), (.14, 0)])), (.09, 1, _splash(r, .65))), 'room', .15, .05)


@make('wave', HUGE)
def _(r, i):  # 멀리서 밀려와 덮친다
    s = 1.5
    swell = air(s, r, [(0, 180), (.5, 480), (.62, 1300), (s, 380)], 2.4, [(0, .05), (.3, .4), (.58, .95), (.66, 1), (1.0, .5), (s, 0)], .01) * wobble(s, r, 9, .3)
    return space(lay((0, 1, swell), (.55, .85, thump(120, 36, .8, .2, .06, 2.4)), (.55, .7, _splash(r, .9, 1.5)), (0, .4, air(.8, r, 95, 1.4, [(0, 0), (.5, 1), (.8, .2)]))), 'cave', .12)[:int(1.58 * SR)]


@make('smoke', MID + 1)
def _(r, i):  # 펑
    s = .6
    return space(lay((0, 1, thump(230, 62, .25, .05, .02)), (0, .6, burst(.12, r, 300, 1800, .018, .002)), (.01, .6, air(s, r, [(0, 1700), (.15, 900), (s, 500)], 2.0, [(0, 0), (.03, 1), (.2, .5), (s, 0)]) * wobble(s, r, 16, .4))), 'room', .15, .05)


@make('holy', HIT)
def _(r, i):  # 하늘에서 빛기둥
    s = 1.35
    choir = sum(cry(s, [(0, hz(m) * .995), (.3, hz(m)), (s, hz(m))], [(0, '우'), (.35, '아'), (s, '아')], [(0, 0), (.25, .8), (.4, 1), (.8, .6), (s, 0)], r, .05, .03, 0, .004, .95) for m in (62, 69, 74, 81))
    fall = tone(glide(.3, [(0, hz(98)), (.3, hz(74))]), .3, (1, .3)) * env(.3, [(0, 0), (.22, 1), (.3, 0)])
    hit = lay((0, 1, thump(200, 55, .5, .11, .03, 2.0)), (0, .5, burst(.2, r, 500, 3000, .02)), (0, .7, beomjong('종', .8, r, tune=62, sec=1.1)), (0, .5, chime(86, .9, r, .8)))
    return space(lay((0, .5, choir), (0, .18, fall), (.27, 1, hit), (.27, .3, air(.7, r, [(0, 3000), (.7, 1200)], 1.6, [(0, 1), (.7, 0)])), (.35, .2, shine(.8, r, 14))), 'hall', .25)[:int(1.58 * SR)]


@make('curse', MID + 1)
def _(r, i):  # 낮은 웅얼거림과 어긋난 종
    s = 1.05
    mutter = sum(cry(s, [(0, f), (.5, f * .94), (s, f * .72)], [(0, '우'), (.18, '오'), (.34, '으'), (.52, '어'), (.7, '우'), (s, '오')], [(0, 0), (.08, 1), (.2, .5), (.28, 1), (.42, .5), (.5, 1), (.65, .6), (s, 0)], r, .22, .14, .3, .01, 1.25, 1.1) for f in (87, 92.5, 65))
    sick = modes([147, 208, 311, 392, 587], [1, .9, .6, .5, .3], [.9, .8, .6, .5, .3], s, r)
    return space(lay((0, 1, mutter), (0, .5, sick), (.05, .3, air(s - .05, r, [(0, 1500), (1.0, 400)], 1.0, [(0, 0), (.3, 1), (1.0, 0)])), (0, .5, thump(110, 50, .4, .1))), 'cave', .25, .15)


@make('venom', MID + .5)
def _(r, i):  # 부글부글, 치익
    s = .8
    boil = grains(s, r, 34, lambda q, u: bubble(q.uniform(190, 620), q.uniform(.04, .1), q.uniform(.5, 1.4)) * q.uniform(.2, 1), lambda u: .02 + .85 * u)
    sizzle = air(s, r, [(0, 2800), (s, 1900)], 1.3, [(0, 0), (.05, 1), (.3, .5), (s, 0)]) * wobble(s, r, 45, .6)
    return space(lay((0, .6, _swing(r, .1, 700, 1800)), (.04, 1, boil), (.04, .32, sizzle), (.04, .6, thump(170, 62, .22, .045))), 'room', .12, .04)


@make('shadow', MID)
def _(r, i):  # 거꾸로 빨려 들어 사라진다
    s = .5
    back = (air(s, r, [(0, 2400), (.12, 1100), (s, 300)], 1.7, [(0, 1), (.1, .5), (s, 0)]))[::-1]
    low = hum(s, [(0, 58), (.45, 140), (s, 150)], r, (1, .6, .4, .2), [(0, 0), (.45, 1), (s, 0)])
    return space(lay((0, .8, back), (0, .7, low), (.45, .8, thump(260, 60, .25, .045, .02)), (.45, .3, air(.25, r, [(0, 1600), (.25, 400)], 1.4, [(0, 1), (.25, 0)]))), 'cave', .2, .15)


@make('meteor', HUGE)
def _(r, i):
    d = .62
    t = T(d)
    whine = tone(glide(d, [(0, 1500), (d, 310)]) * (1 + .012 * np.sin(2 * np.pi * 23 * t)), d, (1, .4, .2)) * env(d, [(0, 0), (.1, .35), (.55, 1), (d, 0)])
    trail = air(d, r, [(0, 2600), (d, 600)], 1.6, [(0, 0), (.58, 1), (d, .4)]) * wobble(d, r, 20, .3)
    boom = lay((0, 1, thump(180, 34, .9, .22, .05, 2.8)), (0, .7, burst(.5, r, 250, 2400, .05, .001)), (.02, .55, _flame(r, .85, [(0, 1), (.3, .5), (.85, 0)], 300)),
               (.05, .35, grains(.8, r, 22, lambda q, u: burst(.05, q, 300, 1800, .008) * q.uniform(.2, 1) * (1 - .7 * u))))
    return space(lay((0, .28, whine), (0, .45, trail), (d - .03, 1, boom)), 'cave', .13)[:int(1.58 * SR)]


@make('drain', MID)
def _(r, i):  # 쭉쭉 빨아들인다
    s = .9
    t = T(s)
    gulp = .5 + .5 * np.sin(2 * np.pi * (6 * t + 2 * t ** 2) - 1.5)
    suck = mouth(noise(s, r), [(0, '우'), (.3, '오'), (.6, '우'), (s, '이')], 1.1, .8) * gulp
    tone_ = tone(glide(s, [(0, 150), (s, 330)]) * (1 + .1 * gulp), s, (1, .5, .3, .15)) * (.35 + .65 * gulp)
    return space(lay((0, .6, suck * env(s, [(0, 0), (.1, 1), (.7, .9), (s, 0)])), (0, .9, tone_ * env(s, [(0, 0), (.1, 1), (.7, .8), (s, 0)])), (.68, .4, chime(74, .4, r, .5, .01)), (.74, .35, chime(81, .4, r, .5, .01))), 'room', .2, .08)


# ───────────────────────── 보스 ─────────────────────────

@make('snort', MID + 1)
def _(r, i):  # 멧돼지 콧김: 크흥! 푸르르
    a = mouth(noise(.24, r) + 1.6 * throat(.24, [(0, 95), (.08, 120), (.24, 70)], r, .5, .4, .06), [(0, '으'), (.24, '우')], 1.25, 1.8) * env(.24, [(0, 0), (.02, 1), (.12, .7), (.24, 0)])
    t = T(.42)
    flap = (.5 + .5 * np.sin(2 * np.pi * (26 * t - 10 * t ** 2))) ** 1.5
    b = mouth(noise(.42, r) + 1.2 * throat(.42, [(0, 85), (.42, 55)], r, .5, .3, .05), [(0, '오'), (.42, '우')], 1.3, 1.8) * flap * env(.42, [(0, 0), (.03, 1), (.42, 0)])
    return lay((0, .9, lp(a, 3500, 1)), (.27, 1, lp(b, 3200, 1)), (0, .35, thump(120, 60, .2, .05)), (.27, .3, thump(105, 55, .25, .07)))


@make('rush', HUGE - 1)
def _(r, i):  # 두두두두 달려와 들이받는다
    ts = np.cumsum(np.r_[0, .115, .075, .105, .068, .092, .06, .08, .05])
    hoof = lay(*[(t, .35 + .075 * k, lay((0, 1, thump(150 * r.uniform(.92, 1.08), 58, .14, .03)), (0, .45, burst(.06, r, 300, 1800, .008)))) for k, t in enumerate(ts)])
    d = ts[-1] + .07
    return space(lay((0, .75, hoof), (0, .4, air(d, r, [(0, 350), (d, 1800)], 1.5, [(0, 0), (d - .03, 1), (d, .3)])), (.15, .3, air(d - .15, r, 90, 1.3, [(0, 0), (d - .18, 1), (d - .15, 0)])),
                     (d, 1, thump(220, 42, .5, .12, .04, 2.4)), (d, .6, burst(.2, r, 350, 2600, .018)), (d, .45, modes([190, 330, 560, 900], [1, .8, .5, .3], [.16, .11, .07, .04], .2, r))), 'room', .18, .08)


@make('squeak', MID - 1, 2)
def _(r, i):  # 찍찍
    def one(f, s):
        x = tone(glide(s, [(0, f * .8), (s * .3, f * 1.12), (s, f * .72)]) * (1 + .02 * np.sin(2 * np.pi * 70 * T(s))), s, (1, .45, .3, .12))
        return lay((0, 1, drive(x, 1.3) * env(s, [(0, 0), (.008, 1), (s * .6, .7), (s, 0)])), (0, .16, burst(s, r, 1500, 5000, s / 2, .004)))
    f = (1500, 1720)[i]
    return space(lay((0, .75, one(f, .075)), (.105, 1, one(f * 1.12, .11)), *(((.24, .6, one(f * .95, .06)),) if i else ())), 'room', .15, .05)


@make('foxcry', HIT - 1)
def _(r, i):  # 캥! 하고 길게 꺾이는 울음
    yip = cry(.13, [(0, 560), (.03, 980), (.13, 620)], [(0, '에'), (.05, '아'), (.13, '에')], [(0, 0), (.012, 1), (.07, .7), (.13, 0)], r, .3, .2, 0, .02, .72, 2.0)
    s = .72
    t = T(s)
    f = glide(s, [(0, 620), (.12, 1040), (.3, 960), (s, 470)]) * (1 + .03 * np.sin(2 * np.pi * 7.5 * t) * _smooth(t / .3))
    howl = mouth(tone(f, s, (1, .8, .6, .42, .3, .2, .12)) * (1 + .5 * lp(noise(s, r), 90, 1) * 9 * .4) + .18 * bp(noise(s, r), 700, 5000, 1), [(0, '에'), (.15, '아'), (.45, '아'), (s, '우')], .75, 1.8) * env(s, [(0, 0), (.05, 1), (.3, .85), (s, 0)])
    return space(lay((0, .75, yip), (.19, 1, howl)), 'cave', .3, .4)


@make('howl', HIT - .5)
def _(r, i):  # 아우우우: 한 마리가 부르면 멀리서 두 마리가 받는다
    def wolf(s, lo, hi):
        t = T(s)
        f = glide(s, [(0, lo), (.16 * s, hi * .93), (.34 * s, hi), (.74 * s, hi * .97), (s, lo * 1.2)]) * (1 + .013 * np.sin(2 * np.pi * 5.4 * t) * _smooth(t / (.5 * s)))
        body = tone(f, s, (1, .6, .34, .2, .11, .06)) + .06 * bp(noise(s, r), 500, 3200, 1)
        return mouth(body, [(0, '아'), (.13 * s, '오'), (.4 * s, '우'), (s, '우')], 1.0, 1.6) * env(s, [(0, 0), (.05, .8), (.3 * s, 1), (.72 * s, .8), (s, 0)])
    return space(lay((0, 1, wolf(1.25, 262, 523)), (.3, .42, wolf(1.05, 330, 659)), (.46, .32, wolf(.95, 196, 392))), 'cave', .3, .35)[:int(1.6 * SR)]


@make('laugh', HIT - .5)
def _(r, i):  # 껄껄껄껄
    parts = []
    for k, (t0, f, g) in enumerate(((0, 168, .8), (.19, 190, 1), (.365, 178, .95), (.53, 160, .85), (.69, 142, .75), (.85, 122, .62))):
        s = .17 if k < 5 else .3
        ha = cry(s, [(0, f * .9), (.04, f * 1.08), (s, f * .8)], [(0, '어'), (.05, '아'), (s, '어')], [(0, 0), (.022, 1), (s * .55, .7), (s, 0)], r, .12, .12, .3, .014, 1.22, 1.2)
        parts += [(t0, g, drive(unit(ha), 1.6)), (max(0, t0 - .012), .32 * g, mouth(burst(.05, r, 400, 3500, .012, .002), [(0, '크')], 1.1, 2))]
    return space(lay(*parts), 'hall', .22, .15)


@make('wrestle', HUGE - 1)
def _(r, i):  # 샅바를 잡아채 메다꽂는다
    grab = air(.2, r, [(0, 700), (.2, 1500)], 1.8, [(0, 0), (.03, 1), (.09, .3), (.14, .9), (.2, 0)]) * wobble(.2, r, 50, .6)
    heave = cry(.3, [(0, 120), (.12, 165), (.3, 130)], [(0, '으'), (.3, '어')], [(0, 0), (.05, 1), (.3, 0)], r, .2, .25, .3, .02, 1.25, 1.4)
    slam = lay((0, 1, thump(190, 38, .7, .16, .045, 2.6)), (0, .6, burst(.2, r, 250, 2000, .02)), (.01, .4, air(.5, r, [(0, 1500), (.5, 500)], 2, [(0, 1), (.12, .4), (.5, 0)])), (.12, .3, thump(120, 50, .3, .06)))
    return space(lay((0, .4, grab), (.08, .45, heave), (.24, .4, _swing(r, .3, 300, 1300)), (.48, 1, slam)), 'room', .2, .1)


@make('deong', HIT - .5)
def _(r, i):  # 덩: 북편과 채편을 함께 친다
    return space(lay((0, 1, janggu('덩', 1, r)), (0, .55, buk('둥', .9, r)[:int(.6 * SR)])), 'room', .16, .08)


@make('kung', HIT - .5)
def _(r, i):  # 쿵: 북편만 묵직하게
    return space(lay((0, 1, buk('둥', 1, r, size=1.3)[:int(.75 * SR)]), (0, .6, janggu('쿵', 1, r))), 'room', .16, .08)


@make('deok', HIT - 1)
def _(r, i):  # 덕: 채편을 짧게 튕긴다
    return space(lay((0, .4, janggu('따', .6, r)), (.05, 1, janggu('덕', 1, r)), (.05, .3, buk('딱', .8, r))), 'room', .16, .06)


@make('gong', HIT)
def _(r, i):  # 초승달 징
    s = 1.45
    return space(lay((0, 1, jing('징', 1, r, tune=50, sec=s)), (0, .45, burst(.2, r, 300, 2600, .02)), (0, .3, thump(180, 70, .25, .05))), 'hall', .2)[:int(1.55 * SR)]


@make('cicada', MID)
def _(r, i):  # 맴 맴 맴 매애앰
    s = 1.35
    t = T(s)
    # 배를 떨 때마다 짧게 끊긴 소리가 나고, 그것이 이어져 울음이 된다
    beat = (.5 + .5 * np.sin(2 * np.pi * 118 * t)) ** 3
    rasp = bp(noise(s, r), 2900, 4700, 2)
    ring = tone(glide(s, [(0, 3300), (.62, 3300), (.8, 3500), (s, 3050)]), s, (1, .18))
    swell = env(s, [(0, 0), (.05, 1), (.15, .2), (.2, 1), (.3, .2), (.35, 1), (.46, .25), (.54, 1), (1.0, .85), (s, 0)])
    return space(lay((0, 1, (unit(rasp) * .8 + unit(ring) * .55) * (.25 + .75 * beat) * swell)), 'cave', .16, .12)


@make('crackers', HUGE - 1)
def _(r, i):  # 종이 폭죽이 잇달아 터지고 색종이가 흩날린다
    one = lambda q: lay((0, 1, burst(.09, q, 500, 4800, .008)), (0, .8, thump(260, 80, .12, .03)), (.004, .35, air(.12, q, [(0, 2500), (.12, 900)], 1.6, [(0, 1), (.12, 0)])))
    shots = [(t0, g, one(r)) for t0, g in ((0, .75), (.075, .6), (.15, 1), (.23, .7), (.31, .95), (.37, .5), (.46, .8), (.56, .45))]
    return space(lay(*shots, (.3, .25, paper(.8, r, [(0, 0), (.1, 1), (.8, 0)]))), 'hall', .18, .15)


@make('hyena', HIT - .5)
def _(r, i):  # 히히히히: 잘게 올라가다가 숨이 꼴깍 넘어간다
    parts = []
    for k, (t0, f, g) in enumerate(((0, 430, .7), (.12, 520, .85), (.235, 610, 1), (.34, 700, .95), (.44, 780, .85), (.54, 690, .7), (.69, 960, .9))):
        s = .095 if k < 6 else .36
        hee = cry(s, [(0, f * .85), (.025, f * 1.15), (s * .5, f), (s, f * (.72 if k < 6 else .5))], [(0, '에'), (.02, '이'), (s, '에')], [(0, 0), (.012, 1), (s * .6, .7), (s, 0)], r, .07, .12, .1, .02, .85, 1.5)
        parts += [(t0, g, drive(unit(hee), 1.4)), (max(0, t0 - .01), .14 * g, burst(.04, r, 1500, 5000, .01, .002))]
    return space(lay(*parts), 'cave', .2, .2)


@make('belch', HUGE - 1)
def _(r, i):  # 꺼어억: 목이 덜덜 떨리며 가라앉고, 뒤에 거품이 끓는다
    s = 1.0
    croak = cry(s, [(0, 92), (.1, 124), (.45, 100), (.75, 84), (s, 58)], [(0, '크'), (.06, '어'), (.6, '아'), (s, '으')], [(0, 0), (.025, 1), (.6, .85), (.82, .6), (s, 0)], r, .03, .22, .5, .03, 1.45, 1.2) * (.3 + .7 * np.sin(np.pi * np.cumsum(glide(s, [(0, 26), (s, 13)])) / SR) ** 2)
    gurgle = grains(.7, r, 16, lambda q, u: bubble(q.uniform(180, 420), q.uniform(.05, .11), .9))
    return space(lay((0, 1, drive(unit(croak), 1.4)), (0, .35, thump(150, 60, .35, .09)), (.4, .2, gurgle)), 'room', .14, .15)


@make('toll', HUGE - 1)
def _(r, i):  # 범종 한 번. 통나무가 닿고 나서 맥놀이가 남는다
    s = 1.5
    bell = beomjong('종', 1, r, tune=50, sec=s)
    return fade(space(lay((0, 1, bell), (0, .35, thump(150, 62, .3, .06)), (0, .22, burst(.12, r, 200, 1400, .015))), 'hall', .22)[:int(1.55 * SR)], .001, .35)


@make('knock', HIT - 1)
def _(r, i):  # 똑, 똑또르: 속이 빈 나무
    def tok(f, g):
        body = modes(np.array([1, 1.62, 2.41, 3.3]) * f, [1, .5, .28, .15], [.13, .07, .045, .03], .2, r)
        return lay((0, 1, body), (0, .35, burst(.05, r, 500, 3000, .005)), (0, .3, thump(f * .6, f * .42, .1, .02)))
    hits = ((0, 1, 560), (.17, .7, 600), (.255, .5, 620), (.325, .35, 640))
    return space(lay(*((t0, g, tok(f, g)) for t0, g, f in hits)), 'hall', .2, .2)


@make('buzz', MID - 1)
def _(r, i):  # 앵, 애앵: 귓가로 다가왔다가 멀어진다
    s = 1.0
    t = T(s)
    wing = lambda f, k: bp(tone(glide(s, [(0, f), (.3, f * 1.12), (.55, f * .94), (.8, f * 1.15), (s, f * .9)]) * (1 + .012 * np.sin(2 * np.pi * 9 * t + k)), s, (1, .75, .6, .42, .3, .2, .12)), 420, 5000, 1)
    near = env(s, [(0, 0), (.08, .4), (.2, 1), (.46, .25), (.68, .7), (s, 0)])
    return space(lay((0, 1, wing(520, 0) * near), (0, .3, wing(612, 1.7) * near[::-1])), 'room', .1, .05)


@make('sob', HIT - 1)
def _(r, i):  # 흐엉, 흐엉, 흐어엉
    parts = []
    for t0, s, f, g in ((0, .34, 262, 1), (.4, .3, 232, .7), (.76, .68, 246, .72)):
        voice = cry(s, [(0, f * .8), (s * .18, f * 1.14), (s * .6, f), (s, f * .6)], [(0, '으'), (s * .2, '어'), (s * .7, '어'), (s, '우')], [(0, 0), (.03, 1), (s * .6, .75), (s, 0)], r, .16, .12, .12, .03, 1.2, 1.3)
        parts += [(t0 + .05, g, voice * (1 + .3 * np.sin(2 * np.pi * 7.5 * T(s)))), (t0, .2 * g, mouth(noise(.09, r), [(0, '으'), (.09, '이')], 1.1, 1.6) * env(.09, [(0, 0), (.05, 1), (.09, 0)]))]
    drip = grains(.9, r, 10, lambda q, u: bubble(q.uniform(500, 1300), q.uniform(.03, .07), .7))
    return space(lay(*parts, (.35, .16, drip)), 'cave', .16, .1)[:int(1.58 * SR)]


@make('yawn', MID + 1)
def _(r, i):  # 하아아암
    s = 1.35
    voice = cry(s, [(0, 105), (.35, 178), (.75, 150), (s, 78)], [(0, '으'), (.2, '아'), (.85, '아'), (1.1, '어'), (s, '우')], [(0, 0), (.25, .7), (.45, 1), (.9, .7), (1.15, .35), (s, 0)], r, .5, .1, .12, .012, 1.35, 1.3)
    breath = air(s, r, [(0, 900), (.4, 1500), (s, 500)], 1.8, [(0, 0), (.3, 1), (.8, .6), (s, 0)])
    return space(lay((0, 1, voice), (0, .3, breath)), 'cave', .18, .12)[:int(1.56 * SR)]


@make('scrub', MID)
def _(r, i):  # 쓱싹쓱싹, 뽀득
    ends = ((1500, 2500), (2300, 1400))
    strokes = [(k * .105, .7 + .3 * (k % 2), air(.11, r, [(0, ends[k % 2][0]), (.11, ends[k % 2][1])], .9, [(0, 0), (.025, 1), (.08, .7), (.11, 0)]) * wobble(.11, r, 90, .5)) for k in range(6)]
    foam = grains(.7, r, 22, lambda q, u: bubble(q.uniform(700, 1900), q.uniform(.02, .05), .8) * q.uniform(.2, 1))
    return space(lay(*strokes, (.05, .3, foam), (.66, .35, chime(93, .3, r, .5))), 'room', .14, .06)


@make('snip', HIT - 2)
def _(r, i):  # 싹둑, 싹둑
    def cut(f):
        scrape = air(.09, r, [(0, 2600), (.09, 4600)], .8, [(0, 0), (.02, .6), (.08, 1), (.09, 0)])
        clack = lay((0, 1, steel(f, .16, r, .1, .6)), (0, .6, burst(.04, r, 1200, 5000, .004)), (0, .35, thump(300, 120, .08, .015)))
        return lay((0, .5, scrape), (.075, 1, clack))
    return space(lay((0, 1, cut(1420)), (.3, .8, cut(1250))), 'room', .12, .05)


@make('stamp', HIT - .5)
def _(r, i):  # 도장을 꽝 찍는다
    block = modes(np.array([1, 1.7, 2.6]) * 210, [1, .6, .3], [.09, .06, .04], .16, r)
    return space(lay((0, 1, thump(190, 58, .28, .06)), (0, .7, block), (0, .5, burst(.06, r, 400, 2600, .008)), (.02, .35, paper(.22, r, [(0, 0), (.02, 1), (.1, .4), (.22, 0)], 1900, 20)),
                     (.16, .22, chime(86, .5, r, .7)), (.22, .2, chime(93, .5, r, .7))), 'room', .16, .1)


@make('cane', HIT - .5, 2)
def _(r, i):  # 휙, 찰싹
    f = (520, 600)[i]
    snap = lay((0, 1, burst(.07, r, 900, 5200, .007)), (0, .7, modes(np.array([1, 1.9, 3.1]) * f, [1, .5, .3], [.05, .03, .02], .1, r)), (0, .4, thump(260, 110, .1, .02)))
    return space(lay((0, .5, _swing(r, .15, 900, 3400)), (.13, 1, snap)), 'room', .16, .06)


@make('mud', HIT - 1)
def _(r, i):  # 철퍼덕
    suck = grains(.5, r, 14, lambda q, u: bubble(q.uniform(120, 380), q.uniform(.05, .12), q.uniform(.3, .9)) * q.uniform(.3, 1), lambda u: .15 + .8 * u)
    slap = lay((0, 1, burst(.1, r, 180, 1500, .022, .001)), (0, .9, thump(160, 55, .22, .05)), (.01, .5, air(.28, r, [(0, 900), (.28, 350)], 1.6, [(0, 1), (.28, 0)])))
    return space(lay((0, .3, _swing(r, .12, 400, 1200)), (.1, 1, slap), (.12, .55, suck)), 'room', .12, .05)


@make('spin', MID + 1)
def _(r, i):  # 팽이가 웅웅 돌다가 딱 부딪힌다
    s = .62
    flutter = .6 + .4 * np.sin(2 * np.pi * np.cumsum(glide(s, [(0, 14), (.5, 30), (s, 16)])) / SR)
    whir = tone(glide(s, [(0, 150), (.2, 300), (.5, 340), (s, 180)]), s, (1, .5, .35, .2, .1)) * flutter * env(s, [(0, 0), (.1, 1), (.5, .9), (s, 0)])
    hiss = air(s, r, [(0, 900), (.5, 2200), (s, 900)], 1.4, [(0, 0), (.2, 1), (.5, .8), (s, 0)]) * flutter
    hit = lay((0, 1, modes(np.array([1, 1.7, 2.8]) * 480, [1, .6, .3], [.08, .05, .03], .14, r)), (0, .5, burst(.05, r, 600, 3500, .006)), (0, .5, thump(220, 90, .12, .025)))
    return space(lay((0, .7, whir), (0, .3, hiss), (.46, 1, hit)), 'room', .15, .06)


@make('mill', MID + 1)
def _(r, i):  # 물레가 삐걱대며 돌다가 덜컹 멈춘다
    s = .75
    water = air(s, r, [(0, 900), (s, 600)], 1.8, [(0, 0), (.15, 1), (.6, .7), (s, 0)]) * wobble(s, r, 12, .5)
    stop = lay((0, 1, thump(170, 60, .25, .05)), (0, .6, modes(np.array([1, 1.6, 2.5]) * 240, [1, .6, .4], [.1, .07, .04], .18, r)), (0, .4, burst(.06, r, 300, 1800, .01)))
    return space(lay((0, .7, creak(s, r, [(0, 26), (.3, 44), (s, 18)])), (0, .3, water), (s - .06, 1, stop)), 'room', .16, .08)


@make('coins', MID + .5)
def _(r, i):  # 금 나와라 뚝딱: 와르르
    s = 1.25
    many = grains(s, r, 46, lambda q, u: coin(q.choice([1480, 1660, 1760, 1980, 2220, 2350]) * q.uniform(.98, 1.02), .24, q) * q.uniform(.25, 1) * (1 - .55 * u), lambda u: u ** 1.35 * .95)
    knock = lambda f: modes(np.array([1, 1.6, 2.7]) * f, [1, .7, .35], [.07, .05, .03], .1, r) + .4 * burst(.1, r, 500, 2500, .005)
    heap = air(s, r, 1100, 2.0, [(0, 0), (.15, 1), (.5, .5), (s, 0)]) * wobble(s, r, 40, .5)
    return space(lay((0, .75, knock(430)), (.11, 1, knock(510)), (.2, .95, many), (.2, .22, heap), (.22, .5, thump(150, 65, .3, .07))), 'room', .12)[:int(1.5 * SR)]


@make('name', MID + 1)
def _(r, i):  # 저승 까마귀가 세 글자를 부른다
    s = 1.2
    f = [(0, 104), (.25, 98), (.32, 110), (.55, 100), (.62, 92), (s, 66)]
    v = [(0, '이'), (.12, '어'), (.28, '으'), (.36, '우'), (.55, '오'), (.64, '아'), (s, '어')]
    a = [(0, 0), (.04, 1), (.2, .7), (.27, .03), (.34, 1), (.5, .7), (.57, .03), (.65, 1), (.85, .75), (s, 0)]
    low = cry(s, f, v, a, r, .15, .15, .2, .012, 1.12)
    whisper = mouth(noise(s, r), v, 1.0, 1.0) * pts(s, a)
    return space(lay((0, 1, low), (.012, .35, whisper), (0, .35, cry(s, [(t, q * 1.498) for t, q in f], v, a, r, .3, .1, 0, .015, 1.1)), (0, .4, beomjong('종', .6, r, tune=45, sec=1.3))), 'temple', .18, .35)[:int(1.58 * SR)]


@make('chain', HIT - 1.5)
def _(r, i):  # 포승줄이 날아와 조인다
    link = lambda q: steel(q.uniform(900, 1700), .14, q, .12, .6) + .6 * burst(.14, q, 700, 3500, .003)
    fly = grains(.42, r, 17, lambda q, u: link(q) * q.uniform(.3, .9), lambda u: u)
    lock = lay((0, 1, steel(610, .4, r, .32, .7)), (0, .9, thump(230, 80, .2, .04)), (0, .7, burst(.05, r, 700, 3500, .006)), (.05, .4, link(r)), (.1, .25, link(r)))
    return space(lay((0, .55, fly), (0, .35, _swing(r, .42, 500, 1900)), (.42, 1, lock)), 'room', .2, .08)


@make('wail', MID + .5)
def _(r, i):  # 접동새의 곡소리: 아이고오
    s = 1.3
    t = T(s)
    f0 = [(0, 370), (.12, 470), (.3, 440), (.42, 520), (.62, 495), (s, 290)]
    v = [(0, '아'), (.2, '아'), (.3, '이'), (.42, '이'), (.52, '오'), (s, '우')]
    a = [(0, 0), (.08, .9), (.28, .7), (.36, 1), (.55, .8), (.64, 1), (1.0, .6), (s, 0)]
    vib = 1 + .035 * np.sin(2 * np.pi * 5.6 * t) * _smooth((t - .45) / .25)
    src = tone(glide(s, f0) * vib, s, (1, .85, .6, .42, .3, .22, .15, .1)) * (1 - .25 * _smooth((t - .6) / .2) * (.5 + .5 * np.sin(2 * np.pi * 5.6 * t)))
    main = mouth(src + .22 * noise(s, r), v, .9, 1.2) * pts(s, a)
    ghost = mouth(tone(glide(s, f0) * 1.012, s, (1, .7, .5, .3, .2, .1)) + .5 * noise(s, r), v, .9, 1.4) * pts(s, a)
    return space(lay((0, 1, main), (.06, .4, ghost)), 'temple', .4, .3)[:int(1.58 * SR)]


@make('hiss', HIT - 1)
def _(r, i):  # 이무기: 목 깊은 데서 끓다가 쉬이익
    s = .95
    his = air(s, r, [(0, 1500), (.25, 2700), (.7, 2400), (s, 1400)], 1.7, [(0, 0), (.12, .5), (.3, 1), (.6, .7), (s, 0)]) * wobble(s, r, 35, .3)
    deep = cry(s, [(0, 62), (.3, 78), (s, 48)], [(0, '오'), (.3, '어'), (s, '우')], [(0, 0), (.08, 1), (.5, .7), (s, 0)], r, .4, .5, .45, .05, 1.5, 1.5)
    return space(lay((0, .6, his), (0, 1, deep), (0, .3, air(s, r, 600, 1.5, [(0, 0), (.2, 1), (s, 0)]) * wobble(s, r, 24, .7))), 'cave', .18, .2)


@make('orb', MID)
def _(r, i):  # 여의주에 빛이 찬다: 유리 문지르는 소리
    s = 1.4
    t = T(s)
    y = np.zeros(len(t))
    for k, m in enumerate((62, 69, 74, 81, 86)):
        on = _smooth((t - k * .17) / .3)
        y += on * (tone(hz(m), s, (1, .2, .1)) + .8 * tone(hz(m) + 2.2 + k, s)) * (.95, .8, .7, .6, .45)[k]
    a = env(s, [(0, .2), (1.1, 1), (1.25, .9), (s, 0)])
    return space(lay((0, 1, y * a), (0, .25, air(s, r, [(0, 600), (1.2, 2800), (s, 2800)], 1.0, [(0, 0), (1.15, 1), (s, 0)])), (.3, .25, shine(1.0, r, 16, (81, 86, 91, 93), lambda u: u ** .7))), 'hall', .2, .12)


@make('orb_break', HUGE - 1)
def _(r, i):  # 쨍그랑
    shard = lambda q, u: modes(np.array([1, 1.58, 2.37, 3.3]) * q.uniform(950, 2300), [1, .7, .4, .2], np.array([.22, .15, .1, .06]) * q.uniform(.5, 1.2), .3, q) * q.uniform(.15, 1) * (1 - .5 * u) + .2 * burst(.3, q, 900, 3800, .003)
    glass = grains(.85, r, 40, shard, lambda u: u ** 2.2)
    sag = hum(.6, [(0, hz(74)), (.6, hz(50))], r, (1, .4, .2), [(0, 1), (.6, 0)])
    return space(lay((0, .9, burst(.08, r, 600, 4000, .009)), (0, 1, thump(260, 48, .5, .1, .03, 2.2)), (0, .75, glass), (0, .3, sag), (0, .5, modes([620, 1010, 1640], [1, .8, .6], [.12, .09, .06], .2, r))), 'hall', .2, .1)


@make('iron', HIT)
def _(r, i):  # 쇠를 우그러뜨려 삼킨다
    s = .62
    n = int(s * SR)
    bend = signal.fftconvolve(creak(s, r, [(0, 46), (.3, 88), (s, 60)], (240, 610, 1120, 1750, 2600)), steel(290, .35, r, .3, .8))[:n] * env(s, [(0, .2), (.2, 1), (.4, .6), (s, 0)])
    crush = lambda f: lay((0, .8, steel(f, .3, r, .2, .78)), (0, .9, thump(210, 62, .24, .05, .025, 2.2)), (0, .7, burst(.1, r, 450, 3000, .012)), (.02, .4, grains(.14, r, 14, lambda q, u: burst(.02, q, 600, 3000, .003) * q.uniform(.3, 1))))
    gulp = tone(glide(.24, [(0, 150), (.08, 72), (.24, 125)]), .24, (1, .6, .35, .2)) * env(.24, [(0, 0), (.03, 1), (.1, .5), (.16, .9), (.24, 0)])
    return space(lay((0, .6, bend), (.42, 1, crush(390)), (.68, .85, crush(330)), (1.02, .9, gulp), (1.02, .2, burst(.2, r, 150, 700, .05, .01))), 'cave', .15, .15)


@make('bigroar', HUGE + .5)
def _(r, i):  # 불가살이: 몸집 큰 짐승 셋과 쇠가 한꺼번에 운다
    s = 1.45
    f = [(0, 58), (.15, 82), (.45, 96), (.9, 74), (s, 40)]
    a = [(0, 0), (.05, .7), (.25, 1), (.8, .85), (s, 0)]
    v = [(0, '우'), (.18, '어'), (.4, '아'), (.9, '어'), (s, '우')]
    big = sum(cry(s, [(t, q * d) for t, q in f], v, a, r, .2, .2, .4, .018, z, 1.4) for d, z in ((1, 1.65), (1.51, 1.4), (2.24, 1.2)))
    scream = mouth(tone(glide(s, [(0, 310), (.3, 560), (.9, 470), (s, 240)]) * wobble(s, r, 40, .03), s, (1, .8, .6, .5, .4, .3)) * wobble(s, r, 60, .6), [(0, '어'), (.4, '아'), (s, '어')], 1.1, 2) * pts(s, a)
    metal = steel(185, s, r, 1.3, .85) * env(s, [(0, .2), (.4, 1), (s, 0)]) * wobble(s, r, 30, .6)
    sub = thump(95, 36, 1.2, .4, .15, 2.0)
    return space(lay((0, 1, drive(unit(big) * (1 - .35 * (.5 + .5 * np.sin(2 * np.pi * 27 * T(s) + 2 * wobble(s, r, 5, 1)))), 1.9)), (0, .22, scream), (0, .28, metal), (.03, .55, sub), (0, .3, air(s, r, [(0, 300), (.4, 900), (s, 250)], 2.2, a) * wobble(s, r, 22, .5))), 'cave', .15)[:int(1.6 * SR)]


@make('glitch', MID, 2)
def _(r, i):  # 데이터가 지워진다: 같은 토막이 튀고 해상도가 무너진다
    s = .55
    src = lay((0, 1, tone(glide(s, [(0, 620), (s, 180)]), s, (1, .5, .4, .3, .2))), (0, .6, noise(s, r)), (0, .5, throat(s, [(0, 140), (s, 90)], r, .4)))
    out, at = [], 0
    while sum(map(len, out)) < s * SR:
        n = int(r.choice([.018, .027, .036, .05]) * SR)
        at = int(r.integers(0, len(src) - n))
        hold = int(r.choice([5, 9, 14, 22]))
        piece = np.repeat(src[at:at + n:hold], hold)[:n]
        piece = np.round(piece * 5) / 5
        out += [fade(piece, .0008, .0015)] * int(r.integers(1, 5)) + ([np.zeros(int(.02 * SR))] if r.random() < .4 else [])
    y = np.concatenate(out)[:int(s * SR)] * env(s, [(0, 1), (.4, .8), (s, .5)])
    return lay((0, 1, eq(lp(y, 4500, 2), 'pk', 3600, -5)), (0, .6, thump(180, 70, .15, .035)), (s - .005, .35, burst(.03, r, 400, 2500, .005)))


@make('bossname', HUGE)
def _(r, i):  # 이름이 화면에 내리찍힌다
    boom = lay((0, 1, buk('둥', 1, r, size=1.6)), (0, .9, thump(130, 36, 1.0, .25, .05, 2.4)), (0, .5, jing('징', 1, r, tune=38, sec=1.5)), (0, .45, burst(.25, r, 250, 2000, .025)), (0, .2, steel(294, 1.0, r, .9, .8)))
    return space(lay((0, .3, air(.24, r, [(0, 300), (.22, 2200), (.24, 1500)], 1.5, [(0, 0), (.21, 1), (.24, 0)])), (.2, 1, boom[:int(1.35 * SR)]), (.24, .35, ajaeng(38, .9, .9, '*', r)[:int(1.25 * SR)]), (.24, .22, ajaeng(45, .9, .8, '*', r)[:int(1.25 * SR)])), 'temple', .14)[:int(1.6 * SR)]


@make('rewind', MID)
def _(r, i):  # 찌르르륵, 딸깍: 필름이 되감기다 멈춘다
    s = .6
    chop = .5 + .5 * np.sign(np.sin(2 * np.pi * np.cumsum(glide(s, [(0, 20), (.5, 48), (s, 56)])) / SR))
    whirr = tone(glide(s, [(0, 235), (.45, 1175), (s, 1470)]), s, (1, .5, .32, .2, .1)) * (.35 + .65 * lp(chop, 900, 1))
    reel = air(s, r, [(0, 900), (s, 3400)], 1.2, [(0, 0), (.1, .5), (.5, 1), (s, 0)]) * (.4 + .6 * lp(chop, 900, 1))
    stop = lay((0, 1, burst(.05, r, 600, 3500, .005)), (0, .7, modes(np.array([1, 1.7, 2.6]) * 590, [1, .6, .3], [.06, .04, .03], .1, r)), (0, .4, thump(230, 100, .09, .02)))
    return space(lay((0, .6, whirr * env(s, [(0, 0), (.06, 1), (.52, .9), (s, 0)])), (0, .4, reel), (s - .02, 1, stop)), 'room', .12, .05)


@make('alarm', MID - 1)
def _(r, i):  # 따르르릉: 자명종의 종 둘을 망치가 번갈아 친다
    ring = [(k * .042, .7 + .3 * (k % 2), steel((1175, 1470)[k % 2], .3, r, .2, .6)) for k in range(12)]
    rattle = [(k * .042, .25, burst(.03, r, 700, 3000, .004)) for k in range(12)]
    return space(lay(*ring, *rattle, (0, .3, thump(260, 110, .1, .02))), 'room', .14, .12)


@make('boing', HIT - 2)
def _(r, i):  # 띠요옹, 딱: 용수철이 튕겨 나가 문다
    s = .52
    t = T(s)
    f = 247 * (1 + .5 * np.exp(-t / .17) * np.sin(2 * np.pi * 14 * t + .5)) * (1 + .35 * t)
    coil = drive(tone(f, s, (1, .75, .5, .34, .22, .14, .08)), 1.4) * env(s, [(0, 0), (.004, 1), (.22, .55), (s, 0)])
    twang = steel(620, .3, r, .2, .7) * env(.3, [(0, 1), (.3, 0)])
    snap = lay((0, 1, burst(.05, r, 800, 4200, .005)), (0, .8, modes(np.array([1, 1.6, 2.5]) * 700, [1, .6, .3], [.05, .035, .02], .1, r)), (0, .5, thump(280, 110, .1, .02)))
    return space(lay((0, .55, coil), (0, .2, twang), (.2, 1.3, snap)), 'room', .15, .06)


@make('gears', MID, 2)
def _(r, i):  # 끼릭끼릭, 철컥: 톱니가 맞물려 돌다 걸린다
    pitch = (1, 1.12)[i]
    tooth = lambda f: lay((0, 1, steel(f * pitch, .1, r, .055, .7)), (0, .55, burst(.03, r, 1100, 4800, .003)))
    ticks = [(k * .05, .5 + .06 * k, tooth((820, 940)[k % 2])) for k in range(8)]
    lock = lay((0, 1, steel(490 * pitch, .24, r, .16, .7)), (0, .7, thump(240, 90, .14, .03)), (0, .5, burst(.05, r, 500, 3000, .006)))
    return space(lay(*ticks, (0, .3, creak(.42, r, [(0, 38), (.42, 72)], (420, 760, 1240, 1900))), (.43, 1, lock)), 'room', .12, .05)


@make('horn', HIT - .5)
def _(r, i):  # 뿌우우: 볏을 울려 무리를 부른다
    s = 1.05
    f = glide(s, [(0, 122), (.09, 147), (.75, 147), (s, 118)]) * (1 + .008 * np.sin(2 * np.pi * 5.2 * T(s)))
    a = env(s, [(0, 0), (.07, 1), (.7, .85), (.85, .6), (s, 0)])
    low = tone(f, s, (1, .95, .85, .7, .55, .42, .3, .2, .13, .08))
    high = tone(f * 1.5, s, (1, .7, .45, .25, .12))
    lips = bp(noise(s, r), 300, 2600, 1) * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(f) / SR)) ** 2
    return space(lay((0, 1, drive(unit(low), 1.5) * a), (0, .4, high * a), (0, .12, lips * a), (0, .25, thump(150, 70, .25, .06))), 'cave', .24, .2)


@make('magnet', MID + 1)
def _(r, i):  # 우우웅, 철컥: 쇠붙이가 끌려가 들러붙는다
    s = .56
    beat = .55 + .45 * np.sin(2 * np.pi * np.cumsum(glide(s, [(0, 9), (s, 36)])) / SR)
    field = tone(glide(s, [(0, 98), (s, 196)]), s, (1, .8, .62, .45, .32, .22, .14)) * beat * env(s, [(0, 0), (.12, .5), (s - .03, 1), (s, 0)])
    bits = grains(s, r, 15, lambda q, u: steel(q.uniform(900, 2300), .08, q, .045, .5) * q.uniform(.2, .8) * (.35 + .65 * u), lambda u: u ** .6)
    clank = lay((0, 1, steel(440, .4, r, .3, .75)), (0, .9, thump(230, 80, .2, .04)), (0, .7, burst(.06, r, 500, 3200, .007)), (.05, .35, steel(620, .2, r, .12, .6)))
    return space(lay((0, .6, field), (0, .35, bits), (s - .02, 1, clank)), 'room', .16, .08)


@make('snowslide', HUGE - .5)
def _(r, i):  # 우르르르, 쏴아: 산에 쌓인 눈이 한꺼번에 무너져 내린다
    s = 1.5
    chunk = lambda: thump(170 * r.uniform(.8, 1.25), 55, .3, .08, .03, 2.0)
    rumble = lay(*[(t0, g, chunk()) for t0, g in ((0, .35), (.1, .45), (.2, .55), (.29, .7), (.37, .8), (.46, 1), (.56, .95), (.68, .8), (.83, .6), (1.0, .4))])
    pour = air(s, r, [(0, 350), (.5, 1100), (1.0, 850), (s, 400)], 2.4, [(0, 0), (.42, .8), (.55, 1), (1.05, .55), (s, 0)]) * wobble(s, r, 17, .45)
    powder = air(s, r, [(0, 2200), (.55, 4200), (s, 2300)], 1.2, [(0, 0), (.45, .6), (.65, 1), (s, 0)])
    return fade(space(lay((0, .9, rumble), (0, 1, pour), (0, .35, powder)), 'cave', .16)[:int(1.58 * SR)], .001, .35)


@make('slide', HIT - 1.5)
def _(r, i):  # 스르르륵, 퍽: 배로 얼음을 지쳐 와 부딪힌다
    s = .34
    ice = air(s, r, [(0, 1500), (s, 4000)], 1.0, [(0, 0), (.06, .5), (.3, 1), (s, .2)]) * wobble(s, r, 70, .35)
    sing = tone(glide(s, [(0, 740), (s, 1470)]), s, (1, .3, .1)) * env(s, [(0, 0), (.1, .4), (.3, 1), (s, 0)])
    hit = lay((0, 1, thump(230, 80, .24, .05)), (0, .7, burst(.09, r, 400, 2800, .014)), (.01, .3, grains(.28, r, 14, lambda q, u: modes(np.array([1, 2.3]) * q.uniform(1600, 3600), [1, .4], [.03, .015], .05, q) * q.uniform(.2, 1) * (1 - .7 * u))))
    return space(lay((0, .7, ice), (0, .1, sing), (s - .02, 1, hit)), 'room', .14, .06)


@make('glint', MID - 1)
def _(r, i):  # 반짝: 거울이 번쩍이고 별이 하나 켜진다
    spark = air(.16, r, [(0, 2600), (.16, 5200)], .9, [(0, 0), (.02, 1), (.16, 0)])
    return space(lay((0, 1, chime(81, .7, r, .8, .002)), (.05, .8, chime(86, .7, r, .8, .002)), (0, .25, spark), (.08, .25, shine(.5, r, 7, (91, 93, 98)))), 'hall', .22, .15)


@make('whale', MID + 1)
def _(r, i):  # 우우웅, 우우이: 모래 밑에서 고래가 길게 운다
    s = 1.4
    f = glide(s, [(0, 147), (.28, 196), (.58, 165), (.78, 262), (1.08, 392), (s, 294)]) * (1 + .013 * np.sin(2 * np.pi * 4.7 * T(s)))
    a = env(s, [(0, 0), (.13, .9), (.46, .8), (.58, .4), (.85, 1), (1.15, .8), (s, 0)])
    body = tone(f, s, (1, .55, .3, .18, .1, .05)) + .3 * tone(f * 2.02, s, (1, .35))
    breath = air(s, r, 520, 1.8, [(0, 0), (.2, 1), (.6, .5), (.9, 1), (s, 0)])
    return space(lay((0, 1, body * a), (.07, .3, tone(f * .5, s, (1, .6, .4, .2)) * a), (0, .14, breath)), 'cave', .45, .15)[:int(1.56 * SR)]


@make('starfall', HUGE - 1)
def _(r, i):  # 또로로롱, 쾅: 별 일곱이 잇달아 쏟아진다
    fall = [(k * .082, .6 + .07 * k, chime(m, .5, r, .8, .002)) for k, m in enumerate((93, 91, 86, 81, 79, 74, 69))]
    streak = air(.62, r, [(0, 4600), (.62, 900)], 1.1, [(0, 0), (.5, 1), (.62, 0)])
    hit = lay((0, 1, thump(240, 60, .5, .11, .04, 2.2)), (0, .6, burst(.16, r, 500, 3800, .016)), (.02, .5, shine(.75, r, 16, (81, 86, 91, 93), lambda u: u ** 1.6)))
    return space(lay(*fall, (0, .3, streak), (.6, 1, hit)), 'hall', .2, .1)[:int(1.58 * SR)]


@make('paste', MID - 1)
def _(r, i):  # 딸깍, 딸깍, 뾱: 베껴서 붙인다
    click = lambda f: lay((0, 1, burst(.03, r, 1000, 4800, .003)), (0, .7, modes(np.array([1, 2.1]) * f, [1, .4], [.03, .02], .05, r)))
    return space(lay((.012, .9, click(880)), (.11, .9, click(990)), (.24, 1, bubble(420, .13, 1.3)), (.25, .35, thump(240, 130, .1, .02)), (.27, .3, chime(86, .35, r, .5))), 'room', .12, .06)


@make('crumple', MID + 1)
def _(r, i):  # 와작, 구깃구깃: 빳빳한 종이가 한꺼번에 구겨진다
    s = .62
    fold = lambda q, u: lay((0, 1, burst(.05, q, 900, 5200, q.uniform(.002, .007))), (0, .4, modes(np.array([1, 1.7, 2.6]) * q.uniform(700, 1500), [1, .5, .3], [.02, .014, .01], .05, q))) * q.uniform(.25, 1) * (1 - .55 * u)
    sheet = paper(s, r, [(0, 0), (.03, 1), (.16, .6), (.27, .95), (.42, .4), (s, 0)], [(0, 2300), (.2, 1500), (s, 1100)])
    return space(lay((0, 1, sheet), (0, .8, grains(s, r, 46, fold, lambda u: u ** 1.4)), (0, .35, thump(210, 90, .14, .03))), 'room', .12, .05)


@make('bark', HIT - 1.5, 2)
def _(r, i):  # 멍!: 속에 든 작은 강아지가 짖는다
    def yap(s, f):
        voice = cry(s, [(0, f * .72), (s * .22, f * 1.16), (s * .55, f), (s, f * .58)], [(0, '으'), (s * .2, '어'), (s * .6, '어'), (s, '으')], [(0, 0), (.01, 1), (s * .55, .75), (s, 0)], r, .1, .14, .12, .014, .82, 1.7)
        return lay((0, 1, drive(unit(voice), 1.5)), (0, .22, burst(.03, r, 500, 3000, .006)), (0, .3, thump(260, 130, .08, .02)))
    f = (420, 470)[i]
    return space(lay((0, 1, yap(.17, f)), *(((.21, .8, yap(.13, f * 1.12)),) if i else ())), 'room', .16, .06)


@make('cupcall', HIT - 1.5)
def _(r, i):  # 여보오오: 종이컵 속에서 부르는 소리가 실을 타고 떤다
    s = .66
    t = T(s)
    voice = cry(s, [(0, 262), (.12, 330), (.24, 294), (.42, 440), (s, 392)], [(0, '이'), (.05, '어'), (.2, '오'), (.42, '오'), (s, '오')], [(0, 0), (.03, 1), (.17, .5), (.24, 1), (.5, .85), (s, 0)], r, .05, .1, .06, .012, .95, 1.5)
    cup = eq(eq(bp(voice, 520, 2300, 2), 'pk', 880, 9, 2.2), 'pk', 1750, 6, 2.5)
    thread = tone(glide(s, [(0, 196), (s, 220)]), s, (1, .5, .4, .25, .2, .12)) * (.5 + .5 * np.sin(2 * np.pi * 31 * t)) * env(s, [(0, 0), (.1, .6), (.45, 1), (s, 0)])
    return space(lay((0, 1, drive(unit(cup), 1.6)), (0, .2, thread), (0, .18, burst(.03, r, 900, 3600, .004))), 'room', .1, .05)


@make('sweep', HIT)
def _(r, i):  # 싸아악, 착: 싸리비가 마당을 크게 쓸고 지나간다
    s = .5
    twigs = air(s, r, [(0, 1400), (.2, 3400), (s, 1700)], 1.3, [(0, 0), (.05, .5), (.2, 1), (.34, .6), (s, 0)]) * wobble(s, r, 95, .55)
    grit = grains(s, r, 30, lambda q, u: burst(.03, q, 900, 4200, .004) * q.uniform(.2, 1), lambda u: .1 + .7 * u)
    cut = lay((0, 1, _swing(r, .22, 900, 3600)), (.1, .6, steel(1180, .3, r, .2, .6)), (.1, .8, thump(210, 70, .22, .05)))
    return space(lay((0, .8, twigs), (0, .3, grit), (.13, 1, cut)), 'hall', .16, .08)


@make('neigh', HIT - .5)
def _(r, i):  # 히이이잉: 높이 치솟았다가 떨며 내려온다
    s = 1.05
    t = T(s)
    f = glide(s, [(0, 420), (.12, 1080), (.4, 940), (.8, 560), (s, 330)]) * (1 + (.035 + .05 * t) * np.sin(2 * np.pi * 12 * t) * _smooth(t / .12))
    voice = mouth(tone(f, s, (1, .85, .7, .5, .36, .24, .15)) + .22 * bp(noise(s, r), 800, 5200, 1), [(0, '에'), (.12, '이'), (.6, '이'), (s, '으')], 1.05, 1.7) * env(s, [(0, 0), (.04, 1), (.4, .9), (.85, .5), (s, 0)])
    flap = .55 + .45 * np.sin(2 * np.pi * 12 * t + 1)
    return space(lay((0, 1, drive(unit(voice * flap), 1.3)), (.82, .3, mouth(noise(.3, r), [(0, '으'), (.3, '우')], 1.3, 1.8) * env(.3, [(0, 0), (.03, 1), (.3, 0)]))), 'cave', .2, .14)


@make('bleat', HIT - 1.5)
def _(r, i):  # 매애애애
    s = .82
    t = T(s)
    voice = cry(s, [(0, 250), (.06, 318), (.5, 300), (s, 236)], [(0, '으'), (.07, '에'), (.6, '에'), (s, '으')], [(0, 0), (.04, 1), (.55, .8), (s, 0)], r, .1, .16, .1, .02, 1.05, 1.5)
    return space(lay((0, 1, drive(unit(voice * (.45 + .55 * (.5 + .5 * np.sin(2 * np.pi * 9.5 * t)) ** .8)), 1.3))), 'room', .16, .08)


@make('yut', HIT - .5)
def _(r, i):  # 휙 던져 올려 넷이 멍석에 달그락 떨어진다
    def stick(f):
        return lay((0, 1, modes(np.array([1, 1.74, 2.63, 3.7]) * f, [1, .55, .3, .16], [.1, .06, .04, .025], .16, r)), (0, .4, burst(.04, r, 700, 4200, .004)), (0, .3, thump(f * .5, f * .3, .09, .02)))
    toss = air(.3, r, [(0, 500), (.3, 1700)], 1.4, [(0, 0), (.08, 1), (.3, 0)])
    falls = ((.42, 1, 640), (.485, .85, 760), (.56, .9, 590), (.6, .7, 820), (.7, .4, 700), (.77, .28, 780))
    return space(lay((0, .3, toss), *((t0, g, stick(f)) for t0, g, f in falls)), 'room', .18, .1)


@make('hiccup', MID)
def _(r, i):  # 딸꾹
    a = cry(.07, [(0, 300), (.07, 420)], [(0, '으'), (.07, '아')], [(0, 0), (.008, 1), (.07, .2)], r, .05, .1, .05, .02, .75, 1.4)
    b = cry(.14, [(0, 560), (.05, 760), (.14, 520)], [(0, '이'), (.04, '우'), (.14, '으')], [(0, 0), (.006, 1), (.08, .5), (.14, 0)], r, .05, .1, .05, .02, .7, 1.4)
    return space(lay((0, .5, a), (.12, 1, b), (.12, .3, bubble(620, .08, .9))), 'room', .14, .06)


@make('catspit', HIT - 1)
def _(r, i):  # 하악!
    s = .5
    spit = mouth(noise(s, r), [(0, '크'), (.05, '아'), (s, '으')], .8, 1.8) * env(s, [(0, 0), (.012, 1), (.16, .8), (s, 0)]) * wobble(s, r, 45, .35)
    low = cry(s, [(0, 330), (.08, 420), (s, 240)], [(0, '으'), (.08, '아'), (s, '으')], [(0, 0), (.03, 1), (.3, .6), (s, 0)], r, .35, .4, .3, .03, .8, 1.6)
    return space(lay((0, 1, spit), (.02, .55, low), (0, .3, burst(.05, r, 1500, 6000, .006))), 'room', .14, .06)


@make('monkey', HIT - 1.5)
def _(r, i):  # 끽, 끼끼끽!: 재주꾼이 약을 올린다
    def ook(s, f):
        return cry(s, [(0, f * .7), (s * .3, f * 1.3), (s, f * .85)], [(0, '우'), (s * .3, '이'), (s, '이')], [(0, 0), (.008, 1), (s * .6, .7), (s, 0)], r, .22, .2, .12, .02, .8, 1.6)
    shouts = ((0, .75, .11, 520), (.17, 1, .08, 700), (.26, .95, .08, 760), (.35, .9, .14, 640))
    return space(lay(*((t0, g, drive(unit(ook(s, f)), 1.5)) for t0, g, s, f in shouts)), 'room', .16, .06)


def cock(r, notes, clear: float) -> Arr:
    """닭 울음. notes = [(시작, 길이, 음 높이 곡선, 모음 곡선)...]. clear가 1이면 맑고 0이면 다 쉬었다."""
    def note(s, f, shapes):
        rasp = 1 - clear
        voice = cry(s, f, shapes, [(0, 0), (.02, 1), (s * .75, .9), (s, 0)], r, .08 + .55 * rasp, .06 + .5 * rasp, .3 * rasp, .008 + .03 * rasp, .78, 1.3 + .6 * rasp)
        return drive(unit(voice), 1.2 + .5 * rasp) + rasp * .5 * unit(air(s, r, [(0, 1500), (s * .4, 2700), (s, 1300)], 1.2, [(0, 0), (.03, 1), (s, 0)])) * wobble(s, r, 60, .5)
    return lay(*((t0, g, note(s, f, shapes)) for t0, g, s, f, shapes in notes))


@make('hoarse', HIT - .5)
def _(r, i):  # 꼬……끼익, 켁: 목이 쉬어 끝까지 나오지 않는다
    song = cock(r, ((0, .7, .16, [(0, 420), (.06, 560), (.16, 500)], [(0, '오'), (.16, '오')]), (.2, 1, .34, [(0, 560), (.08, 820), (.2, 760), (.34, 420)], [(0, '이'), (.2, '이'), (.34, '으')])), .15)
    cough = cry(.1, [(0, 300), (.1, 190)], [(0, '어'), (.1, '으')], [(0, 0), (.006, 1), (.1, 0)], r, .5, .5, .2, .03, .8, 1.8)
    return space(lay((0, 1, song), (.6, .5, cough)), 'hall', .16, .1)


@make('crow', HIT)
def _(r, i):  # 꼬…… 꼬끼오오: 처음에는 쉬었다가 점점 맑아진다
    first = cock(r, ((0, 1, .17, [(0, 400), (.06, 540), (.17, 460)], [(0, '오'), (.17, '오')]),), .2)
    song = cock(r, ((0, .7, .12, [(0, 480), (.05, 620), (.12, 580)], [(0, '오'), (.12, '오')]),
                    (.14, .85, .14, [(0, 640), (.05, 880), (.14, 840)], [(0, '이'), (.14, '이')]),
                    (.29, 1, .74, [(0, 800), (.1, 1010), (.45, 960), (.74, 560)], [(0, '이'), (.12, '오'), (.6, '오'), (.74, '우')])), .92)
    return space(lay((0, .5, first), (.3, 1, song)), 'hall', .24, .2)


@make('oink', HIT - 1.5)
def _(r, i):  # 꿀, 꿀꿀: 코로 울리는 소리
    def snort(s, f):
        nose = mouth(throat(s, [(0, f * 1.3), (s * .3, f), (s, f * .8)], r, .5, .5, .03) + .5 * bp(noise(s, r), 300, 2600, 1), [(0, '우'), (s * .4, '우'), (s, '으')], 1.15, 1.5)
        return eq(nose * env(s, [(0, 0), (.012, 1), (s * .6, .8), (s, 0)]), 'pk', 1050, 5, 1.6)
    return space(lay((0, .8, drive(unit(snort(.16, 118)), 1.7)), (.22, 1, drive(unit(snort(.11, 142)), 1.7)), (.35, .9, drive(unit(snort(.18, 126)), 1.7))), 'room', .14, .06)


@make('moo', HIT - 1)
def _(r, i):  # 음머어어: 배에서 울려 올라와 길게 늘어진다
    s = 1.0
    voice = cry(s, [(0, 128), (.14, 176), (.5, 168), (s, 112)], [(0, '으'), (.14, '어'), (.6, '어'), (s, '우')], [(0, 0), (.09, .8), (.3, 1), (.7, .7), (s, 0)], r, .06, .22, .16, .012, 1.35, 1.4)
    return space(lay((0, 1, drive(unit(voice), 1.6)), (0, .25, thump(120, 80, .3, .08))), 'cave', .16, .12)


@make('cowbell', HIT - 1.5)
def _(r, i):  # 딸랑, 딸랑: 놋쇠 워낭이 두 번 흔들린다
    ring = lambda f, sec: lay((0, 1, modes(np.array([1, 1.51, 2.32, 3.18, 4.4]) * f, [1, .7, .45, .3, .16], [.22, .16, .1, .06, .04], sec, r)), (0, .3, burst(.02, r, 1400, 6000, .002)))
    return space(lay((0, .85, ring(1180, .4)), (.13, 1, ring(1260, .5)), (.3, .55, ring(1180, .4))), 'room', .16, .08)


@make('pot', HIT)
def _(r, i):  # 와장창: 질그릇이 깨져 조각이 흩어진다
    shard = lambda q, u: modes(np.array([1, 1.83, 2.9, 4.1]) * q.uniform(900, 2300), [1, .6, .35, .2], [.05, .03, .02, .012], .09, q) * q.uniform(.25, 1) * (1 - .6 * u)
    crack = lay((0, 1, burst(.06, r, 700, 5200, .008)), (0, .7, modes([420, 760, 1240, 1900], [1, .7, .5, .3], [.06, .045, .03, .02], .14, r)), (0, .6, thump(230, 90, .16, .03)))
    return space(lay((0, 1, crack), (.03, .8, grains(.55, r, 34, shard, lambda u: u ** 1.7))), 'room', .14, .06)


@make('sizzle', HIT - 1)
def _(r, i):  # 치이익, 지글지글: 반죽이 번철에 닿는다
    s = .85
    oil = air(s, r, [(0, 5200), (.12, 3900), (s, 3000)], 1.7, [(0, 0), (.012, 1), (.16, .55), (.6, .32), (s, 0)]) * wobble(s, r, 110, .5)
    pop = lambda q, u: burst(.02, q, 1100, 6000, q.uniform(.001, .004)) * q.uniform(.15, 1) ** 1.6 * (1 - .5 * u)
    return space(lay((0, 1, oil), (0, .75, grains(s, r, 70, pop)), (0, .5, thump(190, 90, .14, .03)), (0, .3, burst(.05, r, 500, 2600, .008))), 'room', .1, .05)


@make('lots', HIT - 2)
def _(r, i):  # 달그락달그락, 딱: 통을 흔들어 막대 하나를 뽑는다
    stick = lambda q, u: modes(np.array([1, 2.3, 3.9]) * q.uniform(1050, 1900), [1, .5, .25], [.035, .02, .012], .07, q) * q.uniform(.3, 1)
    shakes = [(t0, g, lay((0, 1, grains(.09, r, 9, stick)), (0, .35, modes([290, 520, 840], [1, .6, .3], [.05, .035, .025], .12, r)))) for t0, g in ((0, .7), (.11, .8), (.22, .9), (.33, 1))]
    pull = lay((0, 1, modes(np.array([1, 2.6, 4.4]) * 980, [1, .5, .3], [.12, .06, .03], .2, r)), (0, .5, burst(.03, r, 900, 5000, .004)))
    return space(lay(*shakes, (.52, .9, pull)), 'room', .16, .08)


@make('sift', MID)
def _(r, i):  # 사락사락, 좌르르: 조리로 쌀을 인다
    s = .6
    rice = lambda q, u: burst(.018, q, 1800, 7000, q.uniform(.001, .003)) * q.uniform(.2, 1)
    swish = air(s, r, [(0, 2100), (.14, 3400), (.3, 2200), (.44, 3600), (s, 2000)], 1.4, [(0, 0), (.08, 1), (.2, .35), (.36, 1), (s, 0)])
    return space(lay((0, .6, swish), (0, 1, grains(s, r, 90, rice, lambda u: (u + .12 * np.sin(4 * np.pi * u)) % 1))), 'room', .12, .06)


# ───────────────────────── 마무리 ─────────────────────────

def heard(x: Arr, win: float = .2) -> float:
    """귀에 들리는 크기: K 가중을 건 뒤 가장 큰 0.2초의 세기(dB)."""
    y = hp(eq(np.pad(x, (0, int(win * SR))), 'hs', 1500, 4.0, .707), 38)
    n = int(win * SR)
    c = np.cumsum(np.r_[0, y ** 2])
    return -.69 + 10 * np.log10((c[n:] - c[:-n]).max() / n + 1e-12)


def phone_loss(x: Arr) -> float:
    """300Hz 아래가 없을 때 작아지는 정도(dB)."""
    return heard(x) - heard(hp(x, 300, 4))


def finish(x: Arr, level: float, ceil: float = -3.6) -> Arr:
    """끝의 빈 곳을 자르고, 크기를 맞추고, 최고값을 누른다."""
    x = hp(x, 32)
    top = np.abs(x).max()
    x = x[:min(np.nonzero(np.abs(x) > top * .0022)[0][-1] + 1, int(LONGEST * SR))]
    x = fade(x, .0005, min(.12, len(x) / SR * .25))
    room = 6.0 if level >= HUGE - 1 else 4.5
    for _ in range(10):  # 휴대폰 스피커(300Hz 아래가 없다)에서 너무 작아지는 소리는 저음을 덜어 낸다
        if phone_loss(x) <= room:
            break
        x = eq(x, 'ls', 140, -1.2, .7)
    c = 10 ** (ceil / 20)
    for _ in range(4):  # 누르고 나면 조금 작아지므로 다시 맞춘다
        x = x * 10 ** ((level - heard(x)) / 20)
        if np.abs(x).max() > c:  # 뾰족한 끝은 둥글려서 때리는 힘을 남긴다
            x = drive(x / (1.6 * c), 1.0) * np.tanh(1.0) * 1.6 * c
        x = limit(x, ceil)
    return x


def build() -> dict[str, Arr]:
    return {k: fn(rng_of('효과음', k), i) for k, (fn, i, *_) in SOUNDS.items()}


def decoded(folder: str, table: dict) -> dict[str, Arr]:
    """mp3를 다시 풀어 소리마다 잘라 낸다."""
    x = read(os.path.join(folder, 'sfx.mp3'))[0]
    return {k: x[int(t * SR):int((t + d) * SR)] for k, (t, d, _) in table.items()}


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    raw = build()
    ceil = dict.fromkeys(raw, -3.6)
    made = {k: finish(x, SOUNDS[k][2]) for k, x in raw.items()}
    for _ in range(6):  # 압축하면 최고값이 솟는다. 다시 풀어 재서 넘친 소리만 더 누른다
        table = export_sfx(made, out, {k: v[3] for k, v in SOUNDS.items()})
        back = decoded(out, table)
        over = {k: 20 * np.log10(np.abs(y).max()) + 3.05 for k, y in back.items()}
        over = {k: v for k, v in over.items() if v > 0}
        if not over:
            break
        for k, v in over.items():
            ceil[k] -= v + .1
            made[k] = finish(raw[k], SOUNDS[k][2], ceil[k])
    else:
        raise RuntimeError(f'최고값이 -3dBFS를 넘는 소리: {over}')
    for k, y in back.items():
        print(f'{k:12} {len(y) / SR:.2f}초 {heard(y):6.1f}dB(목표 {SOUNDS[k][2]}) 최고 {20 * np.log10(np.abs(y).max()):.1f}dBFS 휴대폰에서 -{max(0, phone_loss(y)):.1f}dB')
    print(f'{len(table)}개, 소리만 {sum(v[1] for v in table.values()):.1f}초')
