"""섭종전야 소리 공방: 국악기 합성, 악보 문법, 믹서, 내보내기. numpy·scipy·ffmpeg만 쓴다(그림은 matplotlib).

■ 곡 하나 만들기 (song_<이름>.py)

    from kit import Song, A, B

    s = Song('town', bpm=80, meter='12/8', key='D', mode='장', loop=(3, 22), lufs=-17, seed=11)
    #   bpm = 한 박(12/8·6/8·9/8은 점4분, 4/4·3/4은 4분)의 빠르기. loop=(첫 마디, 끝 마디), 마디는 1부터.
    #   앞쪽 1~2마디는 처음 한 번만 도는 도입부. 도입부가 없으면 loop=(1, 20). 한 번만 도는 곡은 loop=None

    dae = s.track('대금', vol=0, pan=0.1, rev=0.35)
    dae.play(3, A[1] + A[2] + A[3] + A[4], vel=0.6)            # 셋째 마디부터 주제 A의 앞 네 마디
    gaya = s.track('가야금', vol=-4, pan=-0.3, rev=0.25)
    gaya.play(3, "1,(3) 5,(2) 1(1) 5,(6) | 6,,(3) 3,(3) 6,(6)", vel=0.45)
    jang = s.track('장구', vol=-8)
    jang.beat(3, '굿거리', times=8, vel=0.4)                    # 이름난 장단
    jang.beat(11, '덩..쿵.따쿵.기쿵..', times=4)                # 글자로 직접: 한 글자가 8분음표 하나

    s.lint()                      # 마디 길이, 반음 충돌, 악기 구성, 음역을 글자로 점검
    s.export()                    # mp3와 <이름>.json을 쓰고 음량·최고값·이음매를 잰다
    s.draw('/tmp/.../town.png')   # 파형·스펙트로그램·악보 그림

  시험할 때는 s.export('/tmp/내폴더')로 다른 곳에 쓴다. 믹스만 보려면 x = s.mix()  (2×표본, 음량 맞추기 전)

  export가 찍는 값 읽기: LUFS는 목표 ±0.2, dBTP는 -1.5 이하. 이음매 '건너뜀'은 3 아래면 튀지 않는다('어긋남dB'은 mp3 오차 포함이라 -15 아래면 충분).
    '4마디씩 LUFS'가 다 같으면 오르내림이 없는 곡, '가장 많이 누른 dB'가 4를 넘으면 북·장구나 베이스가 너무 큰 것.
    대역%에서 2500 위가 0.5 아래면 답답하다(air=5나 양금·피리로 연다). start는 앞 여운이 가신 조용한 틈에 저절로 놓인다(마디 첫머리가 아니어도 정상)
  악기 난수는 seed와 줄 이름, 적은 차례로 정해진다. 줄이나 play 순서를 바꾸면 흔들림이 조금 달라진다

■ 가락 문법    음도 옥타브표 주법 (길이)      예) "5,(3) 1(2) 2(1) 3~(3) | 2/(2) 쉼(1)"
  음도     1~7. mode='장'은 장음계, '단'은 자연단음계(5음은 1 3 4 5 7. b3 b7이라 적어도 같다). #4 b2처럼 반음 표시 가능
  옥타브   ,=아래  '=위  (겹쳐 쓴다: 1,, 5''). oct=0에서 '1'은 가운데 옥타브(key='D'면 D4)
  길이     8분음표 개수, 소수 가능. 생략하면 1.  쉼표는 쉼(3) 또는 -(3)
  화음     1,+5,+1(3)  차례로 살짝 흘려 뜯는다
  앞꾸밈음 {2}3(2)  {12}3(2)
  주법     ~ 농현(깊은 떨림)   / 아래에서 밀어 올려 들어감   \\ 꺾는 음(위에서 꺾여 내려옴)   _ 끝을 흘려 내림
           (꺾는 음을 쓸 때는 r"2\\(3)"처럼 글 앞에 r을 붙인다)
           . 짧게 끊음   * 강세   = 앞 음에서 혀·활을 바꾸지 않고 이음   % 굴림(잘게 되풀이해 침)
  셈여림   [pp] [p] [mp] [mf] [f] [ff] 를 끼워 넣으면 그 뒤부터 vel에 곱한다. vel=(0.4, 0.8)은 점점 세게
  |        마디 금. 여기서 길이가 안 맞으면 바로 오류가 난다

■ 장단 문법    한 글자 = step(기본 8분음표 1개). 띄어쓰기와 | 는 무시, 쉼은 . 또는 -
  장구 덩(양쪽) 쿵(궁편) 덕(채편) 따(여린 채편) 기(기덕) 더(더러러러) 딱(변죽)
  북   둥(가운데) 두(여리게) 딱(테)      징 징 웅(여리게)      꽹과리 갱(열림) 지(여리게) 캣(막음)
  방울 랑(한 번 흔듦) 찰(짧게)           박 박                 범종 종
  글자 뒤 !는 세게, ?는 여리게.  이름난 장단: 굿거리 자진모리 휘모리 세마치 (JANGDAN)

■ 악기 (소리 나는 음역의 권장 범위. D4=62)
  뜯고 치는 것: 가야금 D2~D6, 거문고 D2~D4, 쇠거문고(찌그러진 것, 화음은 1도+5도만) D2~A3, 양금 D3~E6, 베이스 G1~D3
  이어지는 것 : 대금 A3~E6, 해금 G3~D6, 아쟁 A1~D4, 피리 A3~F5, 태평소 A4~D6. 쉼표가 나올 때까지 한 호흡으로 이어진다
  깔리는 것   : 패드 G2~D5 (화음으로 길게)
  치는 것     : 장구 북 큰북 징 꽹과리 방울 박 범종. 징·범종은 track(..., tune=38)로 음높이(미디)를 조에 맞춘다
  track(..., ring=초)는 뜯는 악기의 여운(기본값 악기마다 다름). 화음이 바뀔 때 번지면 줄인다
  모든 악기는 vol=0에서 비슷한 크기로 들리게 맞춰 두었다. 가락 0, 반주 -5, 장구 -8, 패드 -12쯤에서 시작한다

  악기 소리 살펴보기: python3 kit.py preview /tmp/내폴더 대금 장구  → 악기마다 wav와 그림(이름을 빼면 전부)

■ 효과음 만들기: 악기 함수를 바로 부른다 → 모노 float 배열
    from kit import *
    x = gayageum(62, 0.8, 0.7, '~');  y = janggu('덩', 0.8);  z = line('대금', [(0, .4, 69, .7, ''), (.4, .8, 74, .8, '~')])
  재료: noise, tone, sweep, bp/lp/hp, env, mixin, drive, modes, reverb, limit, warp. 여러 소리를 한 파일로 묶기: export_sfx({'이름': 배열})
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import tempfile
import zlib
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from scipy import ndimage, signal

SR = 44100
HOP = 64  # 느린 곡선(음높이·세기)의 간격
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/assets/audio')
# 곡마다 도는 구간. 게임은 music.json 하나만 읽으므로 배포본에 넣지 않는다
LOOPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'loops')
Arr = np.ndarray


# ───────────────────────── 재료 ─────────────────────────

def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def rng_of(*keys) -> np.random.Generator:
    """글자·숫자로 고정 시드 난수를 만든다."""
    return np.random.default_rng(zlib.crc32('|'.join(map(str, keys)).encode()))


def _sos(kind: str, fc, order: int = 2):
    return signal.butter(order, np.clip(np.asarray(fc, float), 10, SR * 0.49), kind, fs=SR, output='sos')


def lp(x: Arr, f: float, order: int = 2) -> Arr:
    return signal.sosfilt(_sos('low', f, order), x)


def hp(x: Arr, f: float, order: int = 2) -> Arr:
    return signal.sosfilt(_sos('high', f, order), x)


def bp(x: Arr, f1: float, f2: float, order: int = 2) -> Arr:
    return signal.sosfilt(_sos('band', (f1, f2), order), x)


def eq(x: Arr, kind: str, f: float, gain: float = 0.0, q: float = 0.8) -> Arr:
    """kind: pk(종 모양) ls(낮은 선반) hs(높은 선반) hp lp. gain은 dB."""
    if kind == 'hp':
        return hp(x, f)
    if kind == 'lp':
        return lp(x, f)
    a, w = 10 ** (gain / 40), 2 * np.pi * f / SR
    c, al = np.cos(w), np.sin(w) / (2 * q)
    if kind == 'pk':
        b_, a_ = [1 + al * a, -2 * c, 1 - al * a], [1 + al / a, -2 * c, 1 - al / a]
    elif kind in ('ls', 'hs'):
        s = 1 if kind == 'ls' else -1
        r = 2 * np.sqrt(a) * al
        b_ = [a * ((a + 1) - s * (a - 1) * c + r), s * 2 * a * ((a - 1) - s * (a + 1) * c), a * ((a + 1) - s * (a - 1) * c - r)]
        a_ = [(a + 1) + s * (a - 1) * c + r, -s * 2 * ((a - 1) + s * (a + 1) * c), (a + 1) + s * (a - 1) * c - r]
    else:
        raise ValueError(f'모르는 이퀄라이저: {kind}')
    return signal.lfilter(np.array(b_) / a_[0], np.array(a_) / a_[0], x)


def noise(sec: float, rng: np.random.Generator) -> Arr:
    return rng.standard_normal(int(sec * SR))


def loop_noise(sec: float, rng: np.random.Generator, f1: float, f2: float) -> Arr:
    """끝과 처음이 이어지는 잡음(바람 따위). 되풀이 구간 길이로 만들어 Track.bed에 준다."""
    n = int(round(sec * SR))
    f = np.fft.rfftfreq(n, 1 / SR)
    mag = np.exp(-0.5 * (np.log(np.maximum(f, 1) / np.sqrt(f1 * f2)) / (0.5 * np.log(f2 / f1))) ** 2) / np.sqrt(np.maximum(f, 1))
    x = np.fft.irfft(mag * np.exp(2j * np.pi * rng.random(len(f))), n)
    return x / np.sqrt(np.mean(x ** 2)) * 0.1


def env(sec: float, points: list[tuple[float, float]], curve: float = 1.0) -> Arr:
    """(초, 값)을 잇는 곡선. curve>1이면 뒤가 더 빨리 잦아든다."""
    t = np.arange(int(sec * SR)) / SR
    return np.interp(t, [p[0] for p in points], [p[1] for p in points]) ** curve


def tone(freq, sec: float, harm: tuple = (1.0,)) -> Arr:
    """freq는 숫자나 배열(미끄러지는 음). harm은 배음 세기."""
    n = int(sec * SR)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(freq, n)) / SR
    return sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))


def sweep(f1: float, f2: float, sec: float, power: float = 1.0) -> Arr:
    """f1에서 f2로 가는 주파수 곡선. tone이나 warp에 쓴다."""
    u = np.linspace(0, 1, int(sec * SR)) ** power
    return f1 * (f2 / f1) ** u


def mixin(*parts: tuple[float, Arr]) -> Arr:
    """(시작 초, 소리)를 겹친다."""
    n = max(int(t * SR) + len(x) for t, x in parts)
    y = np.zeros(n)
    for t, x in parts:
        i = int(t * SR)
        y[i:i + len(x)] += x
    return y


def drive(x: Arr, amount: float, bias: float = 0.0) -> Arr:
    """찌그러뜨리기. 네 배로 늘려서 해야 쇳소리가 안 섞인다."""
    u = signal.resample_poly(x, 4, 1) * amount + bias
    y = signal.resample_poly(np.tanh(u) - np.tanh(bias), 1, 4)[:len(x)]
    return y / np.tanh(amount)


def fade(x: Arr, a: float = 0.002, r: float = 0.02) -> Arr:
    y = x.copy()
    na, nr = min(int(a * SR), len(y)), min(int(r * SR), len(y))
    if na:
        y[:na] *= np.linspace(0, 1, na)
    if nr:
        y[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return y


def warp(x: Arr, cents: Arr) -> Arr:
    """음높이를 cents 곡선대로 휜다(줄을 누르고 놓는 농현). x는 결과보다 조금 길어야 한다."""
    pos = np.cumsum(2 ** (cents / 1200))
    return ndimage.map_coordinates(x, [pos - pos[0]], order=3, mode='constant')


def modes(freqs, amps, t60s, sec: float, rng, glide: float = 0.0, tau: float = 0.03, rise: float = 0.0) -> Arr:
    """울림 하나하나를 더한다. glide는 맞은 순간 높아지는 비율, rise는 높은 울림이 늦게 피어나는 시간."""
    t = np.arange(int(sec * SR)) / SR
    tt = t + glide * tau * (1 - np.exp(-t / tau))
    y = np.zeros(len(t))
    for i, (f, a, d) in enumerate(zip(freqs, amps, t60s)):
        if f > SR * 0.45:
            continue
        e = np.exp(-6.9 * t / d)
        if rise:
            e = e * (1 - np.exp(-t / (rise * i / len(freqs) + 0.0015)))
        y += a * np.sin(2 * np.pi * f * tt + rng.uniform(0, 2 * np.pi)) * e
    return y


def _smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def _drift(n: int, rate: float, rng, cr: float = SR / HOP) -> Arr:
    """rate(Hz)보다 느리게 흔들리는 크기 1의 잡음."""
    sig = cr / (2 * np.pi * rate)
    step = max(1.0, sig / 4)  # 느린 흔들림은 성글게 만들어 잇는다
    s = sig / step
    m, pad = int(n / step) + 2, int(4 * s) + 4
    x = ndimage.gaussian_filter1d(rng.standard_normal(m + 2 * pad), s)[pad:pad + m] * np.sqrt(2 * np.sqrt(np.pi) * s)
    return x[:n] if step == 1.0 else np.interp(np.arange(n) / step, np.arange(m), x)


# ───────────────────────── 줄을 뜯는 악기 ─────────────────────────

@lru_cache(None)
def _body(name: str) -> Arr:
    """울림통. (주파수, 세기, 길이) 울림의 합 + 곧장 나가는 소리."""
    table = {
        '가야금': (2.6, [(98, .5), (176, .9), (247, .8), (338, 1.), (463, .8), (611, .7), (840, .6), (1130, .5), (1560, .4), (2150, .3), (2900, .18)], 13),
        '거문고': (2.2, [(82, .7), (139, 1.), (205, .9), (291, .8), (404, .7), (560, .6), (760, .45), (1080, .3), (1500, .2), (2200, .1)], 10),
    }
    direct, ms, q = table[name]
    r = rng_of('body', name)
    t = np.arange(int(0.12 * SR)) / SR
    ir = np.zeros(len(t))
    for f, a in ms:
        ir += a * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-np.pi * f / q * t) * f / 60000 * 4
    ir[0] += direct
    return ir


def _string(f0: float, sec: float, exc: Arr, t1: float, th: float, stiff: float = 0.0) -> Arr:
    """다듬은 카플러스-스트롱. 한 바퀴마다 걸리는 거르개를 원하는 여운(기음 t1초, 3kHz th초)에서 거꾸로 설계해
    음높이가 정확하고 높은 배음이 먼저 자연스럽게 사라진다."""
    period = SR / f0
    taps = 49 if period > 70 else 25
    mid = taps // 2
    k = 512
    f = np.arange(k + 1) * SR / 2 / k
    rate = 1 / t1 + (1 / th - 1 / t1) * (np.minimum(f, 12000) / 3000) ** 1.6
    mag = np.exp(-6.9 * rate / f0)
    nn = f / f0
    nn = nn / np.sqrt(1 + stiff * nn ** 2)  # 뻣뻣한 줄은 높은 배음이 조금 높다
    whole = int(period - mid)
    extra = np.where(f > 0, SR * nn / np.maximum(f, 1e-9), period) - whole
    h = np.fft.irfft(mag * np.exp(-2j * np.pi * f / SR * extra))[:taps] * np.kaiser(taps, 5)
    top = np.abs(np.fft.rfft(h, 4096)).max()
    if top > mag[0]:
        h *= mag[0] / top
    n = int(sec * SR)
    x = np.zeros(n)
    x[:min(len(exc), n)] = exc[:n]
    if whole < 100:
        a = np.zeros(whole + taps)
        a[0] = 1
        a[whole:] -= h
        return signal.lfilter([1.0], a, x)
    y = np.zeros(n + whole + taps)  # 낮은 줄은 한 바퀴씩 묶어 계산하는 편이 훨씬 빠르다
    o = whole + taps - 1
    for i in range(0, n, whole):
        b = min(whole, n - i)
        y[o + i:o + i + b] = x[i:i + b] + np.convolve(y[i:i + b + taps - 1], h, 'valid')
    return y[o:o + n]


def _pluck_exc(f0: float, vel: float, rng, pos: float, bright: float, grain: float) -> Arr:
    """뜯는 순간. 뜯은 자리에 따라 빗살처럼 빠지는 배음 + 손가락 결."""
    period = SR / f0
    n = int(period * 3 + 400)
    e = np.zeros(n)
    e[4] = 1
    d = pos * period
    i, fr = int(d), d % 1
    e[4 + i] -= 1 - fr
    e[5 + i] -= fr
    m = int(period)
    e[4:4 + m] += grain * rng.standard_normal(m) * np.hanning(m) / np.sqrt(m) * 2
    fc = bright * (0.45 + 0.9 * vel) * (f0 / 220) ** 0.25
    a = np.exp(-2 * np.pi * min(fc, 16000) / SR)
    e = signal.lfilter([1 - a], [1, -a], e)
    b = np.exp(-2 * np.pi * min(f0 * 1.6, 3000) / SR)  # 줄이 받침을 미는 힘은 1/n로 준다
    return signal.lfilter([1 - b], [1, -b], e)


def _bend(n: int, dur: float, vel: float, art: str, rng, deep: float, bend: float, auto: float) -> Arr:
    """뜯는 악기의 음높이 곡선(cents). 농현은 줄을 눌러 올리므로 위쪽으로 더 흔들린다."""
    t = np.arange(0, n, HOP) / SR
    c = 14 * vel * np.exp(-t / 0.045) + rng.normal(0, 1.5)
    depth = deep if '~' in art else (auto if dur > 0.75 else 0)
    if depth:
        rate = rng.uniform(4.3, 5.2) * (1 + 0.05 * _drift(len(t), 0.8, rng))
        ph = 2 * np.pi * np.cumsum(rate) * HOP / SR
        start = 0.12 if '~' in art else 0.3
        g = _smooth((t - start) / 0.25) * np.exp(-np.maximum(t - start, 0) / 1.8)
        c += depth * g * (np.sin(ph) + 0.2) * (1 + 0.15 * _drift(len(t), 1.5, rng))
    if '/' in art:
        c -= bend * 100 * (1 - _smooth((t - 0.05) / min(0.14, dur * 0.4)))
    if '\\' in art:
        c += bend * 100 * (1 - _smooth((t - min(0.13, dur * 0.3)) / 0.07))
    if '_' in art:
        c -= bend * 100 * _smooth((t - dur * 0.6) / (dur * 0.4))
    return np.interp(np.arange(n), np.arange(len(t)) * HOP, c)


def _plucked(kind: str, m: float, dur: float, vel: float, art: str, rng, ring: float, raw: bool = False) -> Arr:
    p = {
        '가야금': dict(t1=5.2, th=0.58, pos=0.17, bright=6000, grain=0.10, deep=48, auto=9),
        '거문고': dict(t1=3.6, th=0.24, pos=0.11, bright=3300, grain=0.16, deep=75, auto=12),
    }[kind]
    f0 = hz(m)
    if '.' in art:
        dur, ring = min(dur * 0.45, 0.16), 0.05
    if '*' in art:
        vel = min(1.0, vel * 1.25)
    sec = dur + ring
    n = int(sec * SR)
    span = sec * 1.16 + 0.05
    t1 = p['t1'] * (220 / f0) ** 0.45
    th = p['th'] * (0.75 + 0.5 * vel) * (f0 / 220) ** 0.15
    pos = p['pos'] * rng.uniform(0.85, 1.15)
    exc = _pluck_exc(f0, vel, rng, pos, p['bright'], p['grain'])
    # 줄은 위아래·좌우로 따로 떤다: 하나는 크고 빨리, 하나는 작고 오래. 살짝 어긋나 맥놀이가 생긴다
    y = _string(f0 * 2 ** (rng.uniform(0.2, 0.7) / 1200), span, exc, t1 * 0.55, th, 1.5e-5)
    y += 0.38 * _string(f0 * 2 ** (-rng.uniform(0.4, 1.1) / 1200), span, exc, t1 * 1.4, th * 1.5, 1.5e-5)
    y = warp(y, _bend(n, dur, vel, art, rng, p['deep'], 1.5 if '\\' in art else 2.0, p['auto']))
    y /= np.sqrt(np.mean(y[:int(0.25 * SR)] ** 2)) + 1e-9
    k = int(0.03 * SR)
    tick = np.zeros(n)
    if kind == '가야금':  # 살이 줄을 스치는 소리
        tick[:k] = (bp(rng.standard_normal(k), 500, 2600) * np.exp(-np.arange(k) / (0.004 * SR)) * 0.7)[:n]
    else:  # 술대가 줄을 치고 대모에 부딪는 소리
        tick[:k] = (bp(rng.standard_normal(k), 900, 3600) * np.exp(-np.arange(k) / (0.0025 * SR)) * 1.5)[:n]
        kn = modes([168, 297, 520, 890], [1, .7, .5, .3], [.09, .07, .05, .03], min(0.12, sec), rng)
        tick[:len(kn)] += kn * 0.9
    y += tick * (0.4 + 0.9 * vel)
    if raw:
        return y
    y = signal.fftconvolve(y, _body(kind))[:n]
    end = np.ones(n)
    r = int(min(ring, 0.5) * SR)
    if r:
        end[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return fade(y * end, 0.0008, 0.01) * vel ** 1.3


@lru_cache(None)
def _even(kind: str, m: float) -> float:
    """울림통 때문에 음마다 크기가 6dB까지 다르다. 들리는 크기를 재서 고르게 하는 배율(본디 차이의 20%는 남긴다)."""
    x = _plucked(kind, m, .5, .6, '', rng_of('고르게', m), .2) * _LV[kind]
    return 10 ** (.8 * (-25 - loudness(np.resize(x, 2 * SR))[0]) / 20)


def gayageum(m: float, dur: float = 1.0, vel: float = 0.7, art: str = '', rng=None, ring: float = 0.9) -> Arr:
    x = _plucked('가야금', m, dur, vel, art, rng or rng_of('가', m), ring) * _LV['가야금']
    return .22 * np.tanh(x * _even('가야금', m) / .22)  # 뜯는 순간의 뾰족한 끝만 둥글린다. 안 그러면 한계기가 다른 악기까지 누른다


def geomungo(m: float, dur: float = 1.0, vel: float = 0.7, art: str = '', rng=None, ring: float = 0.6) -> Arr:
    return _plucked('거문고', m, dur, vel, art, rng or rng_of('거', m), ring) * _LV['거문고'] * _even('거문고', m)


def fuzz_geomungo(ms, dur: float = 0.5, vel: float = 0.8, art: str = '', rng=None, ring: float = 0.08) -> Arr:
    """보스용. 여러 음을 함께 찌그러뜨려야 두꺼워진다(1도+5도+8도만)."""
    rng = rng or rng_of('쇠', ms)
    ms = [ms] if np.isscalar(ms) else list(ms)
    short = '.' in art
    d = min(dur, 0.11) if short else dur
    art = art.replace('.', '')
    x = sum(_plucked('거문고', m, d, 0.6 + 0.4 * vel, art, rng, ring, raw=True) * (0.9 ** i) for i, m in enumerate(ms))
    n = len(x)
    x = hp(x, 90)
    e = np.sqrt(ndimage.uniform_filter1d(x ** 2, int(.03 * SR)) + 1e-9)
    x *= (np.maximum(e, e.max() * .02) / e.max()) ** -.55  # 잦아드는 만큼 밀어 올려 늘임
    x = drive(eq(x, 'pk', 750, 5, 0.7), 0.9 + 1.0 * vel, 0.18)
    x = drive(hp(x, 70), 1.3)
    x = lp(eq(eq(x, 'pk', 420, -3, 1.0), 'pk', 1700, 4, 0.9), 3600, 4)  # 울림통 대신 스피커 통
    r = max(int((0.03 if short else 0.07) * SR), 1)
    return fade(hp(x, 60), 0.001, min(r / SR, n / SR)) * vel ** 0.8 * _LV['쇠거문고']


def yanggeum(m: float, dur: float = 1.0, vel: float = 0.7, art: str = '', rng=None, ring: float = 1.4) -> Arr:
    """쇠줄 세 가닥을 대나무 채로 친다."""
    rng = rng or rng_of('양', m)
    if '.' in art:
        dur, ring = 0.08, 0.12
    f0, sec = hz(m), dur + ring
    fs, am, td = [], [], []
    top = int(min(11000 / f0, 26))
    pos = rng.uniform(0.09, 0.12)
    fc = 1300 + 3700 * vel
    for cents, lv in ((rng.normal(0, .6), 1), (rng.uniform(1.5, 3), .8), (-rng.uniform(1.5, 3), .8)):
        for n in range(1, top + 1):
            f = n * f0 * np.sqrt(1 + 2.2e-4 * n * n) * 2 ** (cents / 1200)
            fs.append(f)
            am.append(lv * np.sin(np.pi * n * pos) / n ** 0.55 / (1 + (f / fc) ** 2) * rng.uniform(.75, 1.2))
            td.append(4.2 * (293 / f0) ** 0.4 / (1 + 0.16 * n ** 1.3) * rng.uniform(.8, 1.2))
    y = modes(fs, am, td, sec, rng)
    k = int(0.02 * SR)
    y[:k] += bp(rng.standard_normal(k), 1500, 5000) * np.exp(-np.arange(k) / (0.0018 * SR)) * 0.25 * vel
    y[:int(.08 * SR)] += modes([420, 760], [.12, .08], [.05, .04], .08, rng)
    r = min(ring, 0.5)
    return fade(y, 0.0006, r) * vel ** 1.2 * _LV['양금']


def bass(m: float, dur: float = 0.5, vel: float = 0.7, art: str = '', rng=None, ring: float = 0.06) -> Arr:
    """둥근 베이스. 작은 스피커에서도 들리게 2·3배음을 남긴다."""
    if '.' in art:
        dur = min(dur * 0.55, 0.16)
    n = int((dur + ring) * SR)
    t = np.arange(n) / SR
    c = 40 * np.exp(-t / 0.018)
    if '/' in art:
        c = c - 200 * (1 - _smooth(t / 0.09))
    ph = 2 * np.pi * np.cumsum(hz(m) * 2 ** (c / 1200)) / SR
    b = np.exp(-t / (0.10 + 0.12 * vel))
    y = np.sin(ph) + (0.32 + 0.35 * vel * b) * np.sin(2 * ph + .3) + (0.10 + 0.4 * vel * b) * np.sin(3 * ph + 1) + 0.18 * vel * b * np.sin(4 * ph) + 0.10 * vel * b * np.sin(5 * ph)
    y = np.tanh(y * 0.9) * (0.75 * np.exp(-t / 1.6) + 0.25 * np.exp(-t / 0.12))
    return fade(y, 0.004, max(ring, 0.03)) * vel ** 1.1 * _LV['베이스']


# ───────────────────────── 이어지는 악기(관·활) ─────────────────────────

@dataclass(frozen=True)
class Voice:
    attack: float
    release: float
    glide: float          # 음과 음 사이를 미끄러지는 시간
    rate: float           # 떨림 빠르기
    depth: float          # 저절로 생기는 떨림 폭(cents)
    deep: float           # ~ 를 붙였을 때
    am: float             # 떨림이 세기에 주는 영향
    wander: float         # 음높이가 헤매는 폭(cents)
    dip: float            # 음을 새로 불거나 활을 바꿀 때 꺼지는 정도
    tilt: tuple           # (여릴 때, 셀 때) 배음이 줄어드는 기울기
    top: float            # 배음 위 끝(Hz)
    shimmer: float        # 배음마다 따로 흔들리는 정도
    breath: float         # 숨·활 소리
    air: tuple            # 숨·활 소리 대역
    form: tuple           # 울림통 모양 (Hz, dB)...
    even: float = 1.0     # 짝수 배음


VOICES = {
    '대금': Voice(.055, .11, .045, 4.7, 27, 52, .17, 5, .34, (2.2, 1.3), 11000, .10, .070, (600, 3600),
                ((100, -4), (300, 0), (900, 1), (1700, -1), (2800, -2), (4200, -7), (7000, -14), (12000, -30))),
    '해금': Voice(.050, .09, .085, 5.1, 26, 56, .10, 6, .30, (1.35, .92), 11000, .16, .050, (900, 6000),
                ((100, -14), (260, -5), (480, 1), (760, 5), (1050, 1), (1450, 5), (2000, -2), (2700, 0), (3600, -8), (5500, -13), (9000, -24), (14000, -40))),
    '아쟁': Voice(.095, .16, .10, 4.4, 20, 62, .12, 8, .35, (1.30, .95), 7000, .20, .100, (300, 3800),
                ((40, -10), (90, 0), (180, 4), (300, 1), (430, 5), (700, 0), (1100, 2), (1700, -5), (2600, -8), (4000, -16), (7000, -30))),
    '피리': Voice(.030, .07, .050, 5.2, 16, 50, .13, 6, .38, (1.35, .80), 10000, .09, .030, (1200, 6000),
                ((100, -6), (300, 0), (650, 2), (950, 5), (1300, 1), (1900, 3), (2600, -3), (3600, -9), (5500, -16), (9000, -28), (14000, -45)), .62),
    '태평소': Voice(.022, .06, .055, 5.6, 18, 48, .09, 8, .42, (1.05, .50), 12000, .08, .022, (2000, 7000),
                 ((100, -16), (400, -6), (800, 1), (1200, 5), (1700, 2), (2400, 3), (3200, -2), (4500, -8), (7000, -14), (10000, -24), (15000, -45)), .95),
}


@lru_cache(None)
def _form(name: str) -> Arr:
    pts = VOICES[name].form
    f = np.concatenate([[0], np.geomspace(30, 21000, 120), [SR / 2]])
    db = np.interp(np.log(np.maximum(f, 1)), np.log([p[0] for p in pts]), [p[1] for p in pts])
    r = rng_of('form', name)  # 나무통의 잔잔한 울퉁불퉁함
    db += ndimage.gaussian_filter1d(r.standard_normal(len(f)), 1.2) * 2.2 * (f > 250)
    k = np.arange(1025) * SR / 2048
    knots = np.geomspace(60, 22050, 26)  # 배음의 위상을 조금씩 흩뜨려야 뾰족한 전자음이 되지 않는다
    delay = np.interp(np.log(np.maximum(k, 60)), np.log(knots), r.uniform(0, .0045, 26) * np.linspace(1, .25, 26))
    ph = -2 * np.pi * np.cumsum(delay) * SR / 2048 - np.pi * np.arange(1025) * .5
    h = np.fft.irfft(np.interp(k, f, 10 ** (db / 20)) * np.exp(1j * ph), 2048)
    return h * np.hanning(4096)[2048:]


def _harm(f: Arr, amp_of, top: float, n: int) -> tuple[Arr, Arr]:
    """배음 합. f와 amp_of(k)는 HOP 간격 곡선. 삼각함수 점화식이라 빠르다."""
    x, xc = np.arange(n), np.arange(len(f)) * HOP
    fa = np.interp(x, xc, f)
    th = 2 * np.pi * np.cumsum(fa) / SR
    c2, s0, s1 = 2 * np.cos(th), np.zeros(n), np.sin(th)
    y = np.zeros(n)
    for k in range(1, int(top / f.min()) + 1):
        a = amp_of(k)
        if a is not None:
            y += s1 * np.interp(x, xc, a * _smooth((top - k * f) / (0.15 * top)))
        s0, s1 = s1, c2 * s1 - s0
    return y, th


def line(name: str, notes: list, rng=None) -> Arr:
    """한 호흡. notes = [(시작초, 길이초, 미디음, 세기, 주법)...]. 사이가 벌어지면 숨을 끊고, 붙으면 이어 분다."""
    v = VOICES[name]
    rng = rng or rng_of(name, notes)
    tail = v.release * 2.5 + 0.08
    n = int((notes[-1][0] + notes[-1][1] + tail) * SR)
    nc = n // HOP + 2
    t = np.arange(nc) * HOP / SR
    pitch, amp, cents, puff = np.full(nc, float(notes[0][2])), np.zeros(nc), np.zeros(nc), np.zeros(nc)
    vib = np.zeros(nc)
    prev_end, prev_m = -9.0, notes[0][2]
    for i, (t0, d, m, vel, art) in enumerate(notes):
        full = d
        if '.' in art:
            d = max(d * 0.5, 0.07)
        t1 = t0 + d
        joined = t0 - prev_end < 0.03
        nxt = i + 1 < len(notes) and '.' not in art and notes[i + 1][0] - t1 < 0.03
        # 음높이
        if joined:
            g = v.glide * (1.6 if '=' in art or '/' in art else 1) * (0.8 + 0.05 * abs(m - prev_m)) * rng.uniform(.85, 1.2)
            g = min(g, d * 0.6)
            pitch = np.where(t >= t0 - 0.3 * g, prev_m + (m - prev_m) * _smooth((t - t0 + 0.3 * g) / g), pitch)
        else:
            pitch[t >= t0 - 0.03] = m
        on = (t >= t0 - 0.02) & (t < t0 + full + (0 if nxt else tail))
        u = t - t0
        if not joined:
            cents -= on * rng.uniform(15, 35) * np.exp(-np.maximum(u, 0) / 0.035)
        if '/' in art:
            cents -= on * 200 * (1 - _smooth(u / min(0.16, d * 0.45)))
        if '\\' in art:
            cents += on * 150 * (1 - _smooth((u - min(0.14, d * 0.3)) / 0.075))
        if '_' in art:
            cents -= on * 220 * _smooth((u - d * 0.72) / (d * 0.28))
        # 떨림: 짧은 음은 거의 떨지 않고, 긴 음은 조금 있다가 피어난다
        deep = '~' in art
        depth = (v.deep if deep else v.depth * _smooth((d - 0.25) / 0.7)) * rng.uniform(.8, 1.2)
        if depth > 1 and d > 0.15:
            delay = min(0.08 if deep else 0.22, d * 0.25)
            rate = v.rate * rng.uniform(.92, 1.08) * (1 + 0.10 * np.clip(u / d, 0, 1) + 0.05 * _drift(nc, 0.9, rng))
            ph = 2 * np.pi * np.cumsum(rate * (u > delay)) * HOP / SR
            grow = _smooth((u - delay) / min(0.5, d * 0.5)) * (1 - 0.55 * _smooth((u - d * 0.8) / (d * 0.3)))
            w = on * grow * (np.sin(ph) + 0.12 * np.sin(2 * ph + 1)) * (1 + 0.18 * _drift(nc, 1.2, rng))
            cents += w * depth
            vib += w * min(depth / 40, 1.2)
        # 세기
        shape = np.interp(u / d, [0, .12, .4, .8, 1], [.92, .95, 1, .9, .80 if not nxt else .88])
        if d < 0.4:
            shape = np.interp(u / d, [0, .3, 1], [1, .97, .88])
        lv = vel * shape * (1 + (0.3 * np.exp(-np.maximum(u, 0) / 0.09) if '*' in art else 0))
        att = v.attack * (1.5 - 0.8 * vel) * (0.6 if '*' in art or '.' in art else 1)
        if joined:
            dip = 0 if '=' in art else v.dip * (0.5 if '/' in art else 1) * rng.uniform(.6, 1.2)
            gate = 1 - dip * np.exp(-0.5 * (u / 0.016) ** 2)
            here = t >= t0
            amp = np.where(here, lv, amp) * np.where(np.abs(u) < 0.08, gate, 1)
        else:
            amp = np.where(t >= t0 - 0.005, lv * _smooth((u + 0.005) / att), amp)
        if '=' not in art:
            puff += np.where(u >= 0, vel * np.exp(-np.maximum(u, 0) / 0.028), 0) * (0.35 if joined else 1.0) * (1.6 if '*' in art else 1)
        if not nxt:
            amp = np.where(t >= t1, vel * shape[min(int(t1 * SR / HOP), nc - 1)] * np.exp(-np.maximum(t - t1, 0) / (v.release * 0.45)) * (1 - _smooth((t - t1) / (tail - 0.02))), amp)
        prev_end, prev_m = t0 + full if nxt or '.' not in art else t1, m
    amp = ndimage.gaussian_filter1d(amp, 0.004 * SR / HOP)
    cents += v.wander * 0.6 * _drift(nc, 1.6, rng) + v.wander * 0.25 * _drift(nc, 14, rng) + 6 * (amp - 0.6)
    f = 440 * 2 ** ((pitch - 69) / 12 + cents / 1200)
    amp = amp * (1 + v.am * vib) * (1 + 0.05 * _drift(nc, 3, rng))
    b = np.clip(amp, 0, 1.1)
    p = v.tilt[0] + (v.tilt[1] - v.tilt[0]) * b ** 0.8
    if name == '아쟁':  # 개나리 활대의 거친 결
        amp = amp * (1 + 0.10 * _drift(nc, 22, rng))

    reg = np.clip((pitch - 62) / 24, -0.5, 1)
    flute = {1: 1.0, 2: .62, 3: .50, 4: .30, 5: .22, 6: .14, 7: .11}

    def amp_of(k):
        g = k ** -p
        if name == '대금':
            g = g * flute.get(k, .08) * k ** 1.25 * (1 + (0.5 - reg) * (k == 2))
        elif k % 2 == 0:
            g = g * v.even
        return amp * g * (1 + v.shimmer * _drift(nc, 4 + k * 0.4, rng))

    y, th = _harm(f, amp_of, v.top, n)
    y = signal.fftconvolve(y, _form(name))[500:500 + n]
    x, xc = np.arange(n), np.arange(nc) * HOP
    a_a, a_p = np.interp(x, xc, amp), np.interp(x, xc, puff)
    w = rng.standard_normal(n)
    if name == '대금':
        # 음 둘레에 붙은 숨 + 넓은 바람 소리 + 세게 불 때 떠는 청
        near = lp(rng.standard_normal(n), 90, 1) * 14
        y += y * near * 0.045
        wide = lp(bp(w, *v.air, 1), 6500) + 0.8 * lp(near * np.sin(2 * th), 6000) * 0.25
        y += wide * v.breath * (0.55 * a_a ** 0.7 + 1.5 * a_p + 0.10 * (a_a > 0.02))
        y += np.sin(3 * th) * a_p * 0.10  # 불어 넣는 순간 위 배음이 먼저 선다
        cheong = np.interp(x, xc, np.clip(amp - 0.52, 0, 1) ** 1.3)
        buzz = np.maximum(np.sin(th), 0) ** 10 * (1 + 0.5 * near)
        y += bp(buzz, 1900, 5200, 1) * cheong * 0.55
    else:
        # 활 소리는 줄이 미끄러지는 순간마다 묻어난다
        saw = (th / (2 * np.pi)) % 1
        grain = 0.35 + 1.3 * np.exp(-saw * 5)
        y += bp(w, *v.air, 1) * grain * v.breath * (a_a + 1.4 * a_p)
        if name in ('해금', '아쟁'):
            y += y * lp(rng.standard_normal(n), 140, 1) * 9 * (0.035 if name == '해금' else 0.05)
        else:  # 겹서가 터지는 첫소리
            y += bp(w, 700, 3000, 1) * a_p * 0.12 + y * lp(rng.standard_normal(n), 170, 1) * 0.28
    return fade(y, 0.002, 0.03) * _LV[name]


def _solo(name):
    def play(m: float, dur: float = 1.0, vel: float = 0.7, art: str = '', rng=None) -> Arr:
        return line(name, [(0.0, dur, m, vel, art)], rng or rng_of(name, m))
    play.__doc__ = f'{name} 한 음. 가락은 line("{name}", [...])으로 이어야 자연스럽다.'
    return play


daegeum, haegeum, ajaeng, piri, taepyeongso = (_solo(k) for k in ('대금', '해금', '아쟁', '피리', '태평소'))


def pad(ms, dur: float = 4.0, vel: float = 0.6, art: str = '', rng=None, soft: float = 1.0) -> Arr:
    """부드러운 패드. 어긋난 세 겹이 천천히 밝아졌다 어두워진다."""
    rng = rng or rng_of('패', ms, dur)
    ms = [ms] if np.isscalar(ms) else list(ms)
    at, rel = min(1.1 * soft, dur * 0.4), 1.3 * soft
    n = int((dur + rel) * SR)
    nc = n // HOP + 2
    t = np.arange(nc) * HOP / SR
    e = _smooth(t / at) * (1 - _smooth((t - dur) / rel))
    y = np.zeros(n)
    for m in ms:
        for det in (-5, 0.5, 6):
            f = hz(m) * 2 ** ((det + rng.normal(0, 1) + 2.5 * _drift(nc, 0.35, rng)) / 1200)
            cut = 950 + 700 * vel + 380 * _drift(nc, 0.25, rng)
            y += _harm(f, lambda k: e / k ** 1.15 / (1 + (k * hz(m) / np.maximum(cut, 200)) ** 3) * (1 + .2 * _drift(nc, .5, rng)), 3500, n)[0] * rng.choice([-1, 1])
    y += bp(rng.standard_normal(n), 500, 2200, 1) * np.interp(np.arange(n), np.arange(nc) * HOP, e) * 0.02 * len(ms)
    return fade(hp(y, 110), 0.01, 0.05) / len(ms) ** 0.6 * vel * _LV['패드']


# ───────────────────────── 치는 악기 ─────────────────────────

_SKIN = np.array([1, 1.51, 1.98, 2.27, 2.44, 2.91, 3.38, 3.91, 4.45])


def _thud(sec: float, rng, f1: float, f2: float, tau: float) -> Arr:
    x = noise(sec, rng)
    return bp(x, f1, f2, 1) * np.exp(-np.arange(len(x)) / (tau * SR))


def _tame(y: Arr, k: float = .42) -> Arr:
    """맞는 순간의 뾰족한 끝을 둥글린다. 그래야 다른 악기를 밀어내지 않고 크게 들린다."""
    c = np.abs(y).max() * k + 1e-9
    return drive(y / c, 1.0) * np.tanh(1.0) * c


def janggu(stroke: str = '덩', vel: float = 0.7, rng=None, unit: float = 0.25) -> Arr:
    """덩(양쪽) 쿵·궁편 덕·채편 따(여리게) 기(기덕) 더(더러러러) 딱(변죽). unit은 8분음표 길이(초)."""
    rng = rng or rng_of('장구', stroke)
    stroke = {'궁편': '쿵', '채편': '덕'}.get(stroke, stroke)

    def gung(a):  # 두꺼운 소가죽을 손바닥이나 궁채로
        f = 96 * rng.uniform(.985, 1.015)
        d = .42 * np.array([1, .55, .5, .4, .35, .28, .2, .15, .12])
        am = np.array([.85, .8, .6, .5, .36, .28, .2, .14, .1]) * rng.uniform(.8, 1.2, 9) * (1, *[.5 + a * .6] * 8)
        y = modes(f * _SKIN, am, d, .5, rng, glide=.10 + .16 * a, tau=.035)
        y += _thud(.5, rng, 200, 1300 + 1200 * a, .010) * 1.6 * a + 0.40 * modes([212, 330, 505], [1, .8, .5], [.17, .12, .08], .5, rng)
        return y * a ** 1.2 * 1.05

    def chae(a, far=False):  # 얇은 말가죽을 대나무 열채로
        f = 342 * rng.uniform(.985, 1.02)
        d = .17 * np.array([1, .8, .7, .6, .5, .42, .35, .3, .25])
        am = np.array([.75, .9, .6, .5, .5, .38, .3, .22, .16]) * rng.uniform(.75, 1.25, 9)
        y = modes(f * _SKIN, am, d, .22, rng, glide=.05, tau=.012) * .7
        y += modes([1240, 1830, 2570, 3300], [.5, .55, .4, .22], [.045, .035, .028, .02], .22, rng) * (.3 + .8 * a)  # 열채가 가죽을 때리는 딱 소리
        y += _thud(.22, rng, 1100, 4200, .006) * 2.0 * (.4 + .8 * a)
        y += _thud(.22, rng, 500, 2400, .018) * .55
        if far:
            y = modes([610, 1130, 1720, 2600], [.8, .7, .5, .25], [.05, .045, .035, .02], .22, rng) + _thud(.22, rng, 1200, 4500, .003)
        return y * a ** 1.2 * .72

    if stroke == '덩':
        y = mixin((0, gung(vel)), (rng.uniform(.001, .006), chae(vel * .9)))
    elif stroke == '쿵':
        y = gung(vel)
    elif stroke == '덕':
        y = chae(vel)
    elif stroke == '따':
        y = chae(vel * .55)
    elif stroke == '기':
        g = min(.055, unit * .3)
        y = mixin((0, chae(vel * .42)), (g, chae(vel)))
    elif stroke == '더':  # 채를 튕겨 굴린다: 점점 잦고 여리게
        gaps = np.array([1.1, 1.0, .92, .86]) * min(unit * .92, .30) / 4
        ts = np.concatenate([[0], np.cumsum(gaps)[:3]])
        y = mixin(*[(tt, chae(vel * lv * rng.uniform(.9, 1.1))) for tt, lv in zip(ts, (.72, .5, .46, .42))])
    elif stroke == '딱':
        y = chae(vel, far=True)
    else:
        raise ValueError(f'장구에 없는 글자: {stroke}')
    return fade(_tame(y), .0003, .02) * _LV['장구']


def buk(stroke: str = '둥', vel: float = 0.7, rng=None, unit: float = 0.25, size: float = 1.0) -> Arr:
    """소리북. size=1.6이면 보스용 큰북."""
    rng = rng or rng_of('북', stroke)
    if stroke == '딱':  # 나무 테
        y = modes([420, 690, 1080, 1610, 2300], [.8, 1, .7, .4, .2], [.07, .06, .05, .04, .03], .2, rng) + _thud(.2, rng, 800, 3500, .004) * .8
        return fade(y * .55, .0003, .02) * vel ** 1.2 * _LV['북']
    if stroke not in ('둥', '두'):
        raise ValueError(f'북에 없는 글자: {stroke}')
    a = vel * (.55 if stroke == '두' else 1)
    f, L = 88 / size * rng.uniform(.99, 1.01), .62 * size ** .7
    sec = L * 1.25
    d = L * np.array([1, .6, .55, .42, .4, .3, .22, .18, .14])
    am = np.array([.9, .8, .7, .6, .5, .4, .3, .2, .14]) * rng.uniform(.85, 1.15, 9) * (1, *[.45 + a * .7] * 8)
    y = modes(f * _SKIN, am, d, sec, rng, glide=.2 + .28 * a, tau=.028 * size)
    y += _thud(sec, rng, 160, 1000 + 1500 * a, .012 * size) * 2.2 * a
    y += .55 * modes([156, 238, 371, 566], [1, .9, .7, .4], [.2, .16, .12, .08], sec, rng)  # 통 울림
    y = _tame(y, .36)  # 작은 스피커에서도 들릴 윗소리가 생긴다
    return fade(y, .0004, .05) * a ** 1.1 * _LV['북' if size < 1.3 else '큰북']


def jing(stroke: str = '징', vel: float = 0.7, rng=None, unit: float = 0.25, tune: float = 50, sec: float = 5.0) -> Arr:
    """징. 맞은 뒤에 소리가 부풀고 물결치다가 끝이 살짝 올라간다."""
    rng = rng or rng_of('징', tune)
    a = vel * (.6 if stroke == '웅' else 1)
    f0 = hz(tune)
    ratio = np.array([1, 1.505, 2.0, 2.52, 2.98, 3.61, 4.17, 4.93, 5.66, 6.7, 7.9, 9.3, 11.1])
    am = np.array([1, .34, .85, .42, .6, .42, .36, .3, .24, .18, .13, .09, .05]) * (1, *[.35 + .9 * a] * 12)
    td = np.array([1, .75, .85, .6, .6, .45, .4, .32, .27, .22, .18, .14, .1]) * sec * 1.5
    fs = np.concatenate([f0 * ratio, f0 * ratio[:7] + rng.uniform(1.2, 2.8, 7)])
    y = modes(fs, np.concatenate([am, am[:7] * .42]), np.concatenate([td, td[:7]]), sec, rng, rise=.20 - .06 * a)
    t = np.arange(len(y)) / SR
    y = warp(np.concatenate([y, np.zeros(4000)]), -26 * np.exp(-t / .35) + 14 * _smooth(t / sec))
    y += _thud(sec, rng, 120, 700, .03) * .5 * a
    return fade(y, .003, sec * .35) * a ** 1.2 * _LV['징']


def kkwaenggwari(stroke: str = '갱', vel: float = 0.7, rng=None, unit: float = 0.25) -> Arr:
    rng = rng or rng_of('꽹', stroke)
    if stroke not in ('갱', '지', '캣'):
        raise ValueError(f'꽹과리에 없는 글자: {stroke}')
    a = vel * (.5 if stroke == '지' else 1)
    L = {'갱': .85, '지': .30, '캣': .075}[stroke]
    plate = rng_of('꽹과리판')  # 두드려 만든 놋쇠판: 고르지 않은 울림이 빽빽하다
    ratio = np.concatenate([[1, 1.47, 1.93, 2.38], np.sort(plate.uniform(2.6, 9.0, 20))])
    n = len(ratio)
    fs = 742 * rng.uniform(.994, 1.006) * ratio
    am = np.concatenate([[.7, 1, .9, .75], .62 / (ratio[4:] / 2.6) ** 1.1 * plate.uniform(.5, 1.3, n - 4)]) * rng.uniform(.75, 1.25, n)
    am[2:] *= .5 + .6 * a
    td = L * ratio ** -.75
    sec = L + .06
    fs2, am2, td2 = np.concatenate([fs, fs[:5] + rng.uniform(4, 11, 5)]), np.concatenate([am, am[:5] * .5]), np.concatenate([td, td[:5]])
    y = modes(fs2, am2, td2, sec, rng, glide=-.022 * a, tau=.05) * .45
    y += _thud(sec, rng, 1200, 6000, .005) * 1.2 * a
    return fade(y, .0004, min(.04, L * .4)) * a ** 1.2 * _LV['꽹과리']


def bangul(stroke: str = '랑', vel: float = 0.7, rng=None, unit: float = 0.25) -> Arr:
    """무당 방울. 작은 방울 일곱이 저마다 부딪는다."""
    rng = rng or rng_of('방울', stroke)
    count, span = (14, .34) if stroke == '랑' else (5, .06)
    bells = np.geomspace(1600, 2900, 7) * rng_of('방울통').uniform(.96, 1.04, 7)
    parts = []
    for i in range(count):
        t0 = span * (i / count) ** 1.25 + rng.uniform(0, .012)
        f = bells[rng.integers(7)]
        lv = rng.uniform(.35, 1) * (1 - .5 * i / count)
        parts.append((t0, modes([f, f * 1.72, f * 2.61], [lv, lv * .35, lv * .14], [.34, .2, .11], .4, rng) + _thud(.4, rng, 2500, 7000, .0012) * lv * .25))
    return fade(mixin(*parts), .001, .08) * vel ** 1.2 * _LV['방울']


def bak(stroke: str = '박', vel: float = 0.7, rng=None, unit: float = 0.25) -> Arr:
    """박. 나무쪽 여섯이 차르륵 닫힌다."""
    rng = rng or rng_of('박')
    parts, t0 = [], 0.0
    for i in range(6):
        lv = (.25, .3, .4, .5, .7, 1.0)[i]
        r = rng.uniform(.95, 1.06)
        parts.append((t0, lv * (modes(np.array([780, 1290, 2050, 2980]) * r, [1, .9, .5, .22], [.07, .055, .04, .025], .16, rng) + _thud(.16, rng, 700, 4000, .003))))
        t0 += rng.uniform(.007, .011)
    return fade(mixin(*parts), .0003, .03) * vel ** 1.2 * _LV['박']


def beomjong(stroke: str = '종', vel: float = 0.7, rng=None, unit: float = 0.25, tune: float = 38, sec: float = 10.0) -> Arr:
    """범종. 거의 같은 두 음이 겹쳐 느리게 숨 쉬는 맥놀이가 핵심이다."""
    rng = rng or rng_of('범종', tune)
    f0 = hz(tune)
    ratio = np.array([1, 1.58, 2.0, 2.63, 3.52, 4.41, 5.73, 7.2, 8.9, 10.9, 13.2])
    am = np.array([1, .34, .6, .95, .65, .62, .5, .38, .26, .17, .1])
    td = sec * np.array([1.5, .7, 1.0, 1.1, .6, .45, .3, .22, .16, .12, .08])
    beat = np.array([.38, .7, .5, .62, 1.1, 1.4, 1.9, 2.4, 3, 3.6, 4])
    y = modes(np.concatenate([f0 * ratio, f0 * ratio + beat]), np.concatenate([am, am * .72]), np.concatenate([td, td * .95]), sec, rng, rise=.02)
    y += modes(f0 * np.array([6.1, 9.7, 14.3, 19.0]), [.5, .45, .3, .15], [.35, .25, .18, .1], sec, rng) * vel
    y += _thud(sec, rng, 90, 500, .025) * .8
    return fade(y, .002, sec * .5) * vel ** 1.2 * _LV['범종']


# vol=0에서 비슷하게 들리도록 잰 보정값. 악기 소리를 고치면 `python3 kit.py calibrate`로 다시 재서 바꾼다
_LV = ({'가야금': 0.0478, '거문고': 0.053, '쇠거문고': 0.1879, '양금': 0.2624, '베이스': 0.375, '대금': 0.16, '해금': 0.1442, '아쟁': 0.1528, '피리': 0.1734, '태평소': 0.1493, '패드': 0.1256, '장구': 0.8299, '북': 0.7834, '큰북': 0.8017, '꽹과리': 0.4831, '징': 0.1858, '방울': 0.1754, '박': 0.3882, '범종': 0.2037})

PLUCK = {'가야금': gayageum, '거문고': geomungo, '양금': yanggeum, '베이스': bass}
CHORD = {'쇠거문고': fuzz_geomungo, '패드': pad}
DRUM = {'장구': janggu, '북': buk, '큰북': lambda s, v, r, u: buk(s, v, r, u, size=1.6), '징': jing, '꽹과리': kkwaenggwari, '방울': bangul, '박': bak, '범종': beomjong}
RANGE = {'가야금': (38, 86), '거문고': (36, 62), '쇠거문고': (36, 57), '양금': (50, 88), '베이스': (31, 50), '대금': (57, 88), '해금': (55, 86),
         '아쟁': (33, 62), '피리': (57, 79), '태평소': (67, 86), '패드': (43, 76)}
JANGDAN = {'굿거리': '덩.기쿵.더쿵.기쿵.더', '자진모리': '덩..쿵..쿵.덕쿵..', '휘모리': '덩.덕덕쿵덕쿵.', '세마치': '덩..덩.덕쿵.덕'}


# ───────────────────────── 악보 ─────────────────────────

# 주제가. A[1]~A[8], B[1]~B[8]. 이어 붙일 때는 A[1] + A[2]
_THEME_A = ("5,(3) 1(2) 2(1) 3(3) 2(2) 1(1)", "2(3) 3(2) 2(1) 1(3) 6,(3)", "5,(3) 6,(2) 1(1) 2(3) 3(3)", "2(9) 쉼(3)",
            "5(3) 5(2) 3(1) 2(3) 3(2) 5(1)", "6(3) 5(2) 3(1) 2(3) 1(3)", "6,(3) 1(2) 2(1) 3(2) 2(1) 1(2) 6,(1)", "1(9) 쉼(3)")
_THEME_B = ("5(3) 6(2) 1'(1) 1'(3) 6(2) 5(1)", "6(3) 5(2) 3(1) 5(6)", "5(3) 6(2) 1'(1) 2'(3) 1'(2) 6(1)", "5(9) 쉼(3)",
            "1'(3) 1'(2) 6(1) 5(3) 3(2) 5(1)", "6(3) 5(2) 3(1) 2(3) 3(2) 2(1)", "1(3) 2(2) 3(1) 2(3) 6,(2) 2(1)", "1(9) 쉼(3)")
A = {i + 1: s + ' | ' for i, s in enumerate(_THEME_A)}
B = {i + 1: s + ' | ' for i, s in enumerate(_THEME_B)}

_DEG = {'장': (0, 2, 4, 5, 7, 9, 11), '단': (0, 2, 3, 5, 7, 8, 10)}
_KEY = {'C': 60, 'D': 62, 'E': 64, 'F': 65, 'G': 67, 'A': 69, 'B': 71}
_DYN = {'pp': .45, 'p': .62, 'mp': .8, 'mf': 1.0, 'f': 1.2, 'ff': 1.4}
_NOTE = re.compile(r"[#b]?[1-7][,']*")
_TOKEN = re.compile(r"""\s*(?: (?P<bar>\|) | \[(?P<dyn>[pmf]+)\] | (?P<rest>쉼|-)(?:\((?P<rlen>[\d.]+)\))?
    | (?:\{(?P<grace>[^}]*)\})? (?P<notes>[#b]?[1-7][,']*(?:\+[#b]?[1-7][,']*)*) (?P<art>[~/\\_.*=%]*) (?:\((?P<len>[\d.]+)\))? )""", re.X)


@dataclass
class Note:
    pos: float                  # 악보 처음부터의 8분음표 수
    dur: float
    pitch: list
    vel: float
    art: str
    grace: list = field(default_factory=list)


def key_midi(key: str) -> int:
    """'D' 'Bb' 'F#' 또는 옥타브를 붙인 'A3'."""
    m = re.fullmatch(r'([A-G])([#b]?)(\d?)', key)
    if not m:
        raise ValueError(f'모르는 조: {key}')
    v = _KEY[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
    return v + (int(m[3]) - 4) * 12 if m[3] else v


def degree(tok: str, base: int, mode: str) -> int:
    acc, body = (tok[0], tok[1:]) if tok[0] in '#b' else ('', tok)
    d = int(body[0])
    v = _DEG[mode][d - 1] + (acc == '#')
    if acc == 'b' and not (mode == '단' and d in (3, 6, 7)):  # 단조의 b3은 그냥 3
        v -= 1
    return base + v + 12 * (body.count("'") - body.count(','))


def parse(score: str, base: int = 62, mode: str = '장', bar: float = 0, start: float = 0) -> tuple[list[Note], float]:
    """가락 글을 음 목록으로. (음 목록, 전체 길이)를 돌려준다."""
    out, pos, i, dyn, last_bar = [], 0.0, 0, 1.0, 0.0
    score = score.rstrip()
    while i < len(score):
        m = _TOKEN.match(score, i)
        if not m or m.end() == i:
            raise ValueError(f'악보를 읽지 못했습니다: "{score[i:i + 20]}"')
        i = m.end()
        if m['bar']:
            if bar and abs((start + pos) % bar) > 1e-6 and abs((start + pos) % bar - bar) > 1e-6:
                raise ValueError(f'마디 길이가 {bar}이 아닙니다: {pos - last_bar:g} (… {score[max(0, i - 40):i]})')
            last_bar = pos
        elif m['dyn']:
            dyn = _DYN[m['dyn']]
        elif m['rest']:
            pos += float(m['rlen'] or 1)
        else:
            d = float(m['len'] or 1)
            ps = [degree(x, base, mode) for x in m['notes'].split('+')]
            gr = [degree(x, base, mode) for x in _NOTE.findall(m['grace'] or '')]
            out.append(Note(pos, d, ps, dyn, m['art'] or '', gr))
            pos += d
    return out, pos


def strokes(pattern: str) -> list[tuple[str, float]]:
    """장단 글을 (글자, 세기) 목록으로. 쉼은 ('', 0)."""
    out = []
    for ch in JANGDAN.get(pattern, pattern):
        if ch in ' |\n':
            continue
        if ch in '!?':
            out[-1] = (out[-1][0], out[-1][1] * (1.3 if ch == '!' else .6))
        else:
            out.append(('', 0) if ch in '.-' else (ch, 1.0))
    return out


# ───────────────────────── 곡과 믹서 ─────────────────────────

METER = {'12/8': (12, 3), '9/8': (9, 3), '6/8': (6, 3), '4/4': (8, 2), '3/4': (6, 2), '2/4': (4, 2)}
_AUTO_EQ = {  # 악기마다 필요 없는 아래쪽을 비워 뒤엉키지 않게 한다
    '가야금': [('hp', 90), ('hs', 2000, 6)], '거문고': [('hp', 55), ('hs', 1500, 6)], '쇠거문고': [('hp', 75)], '양금': [('hp', 180)], '베이스': [('hp', 34), ('lp', 3000)],
    '대금': [('hp', 160)], '해금': [('hp', 190)], '아쟁': [('hp', 50)], '피리': [('hp', 180)], '태평소': [('hp', 300), ('pk', 3400, -3, 1)],
    '패드': [('hp', 150), ('pk', 320, -3, .7)], '장구': [('hp', 65)], '북': [('hp', 42)], '큰북': [('hp', 34)], '징': [('hp', 80)],
    '꽹과리': [('hp', 400), ('pk', 3600, -3, 1)], '방울': [('hp', 900)], '박': [('hp', 300)], '범종': [('hp', 45)],
}


@dataclass
class Event:
    at: int          # 표본
    x: Arr
    gain: float
    loop: bool       # 되풀이 구간에 들어가는가
    pitch: int = -1  # 뜯는 악기의 줄 번호 대신 쓰는 미디 음높이


class Track:
    """악기 하나의 줄. song.track(...)으로 만든다."""

    def __init__(self, song: 'Song', inst: str, name: str, vol: float, pan: float, rev: float, wide: float, echo: float, eqs: list, comp: float, ring, tune, human: float):
        self.song, self.inst, self.name = song, inst, name
        self.vol, self.pan, self.rev, self.wide, self.echo, self.eqs, self.comp = vol, pan, rev, wide, echo, eqs, comp
        self.ring, self.tune, self.human = ring, tune, human
        self.events: list[Event] = []
        self.beds: list[Arr] = []
        self.notes: list[tuple] = []  # (시작초, 길이초, 미디, 세기, 마디) — 점검과 그림용
        self.hits: list[tuple] = []
        self.count = 0

    def _rng(self):
        self.count += 1
        return rng_of(self.song.seed, self.name, self.count)

    def _put(self, sec: float, x: Arr, gain: float, home: float, pitch: int = -1):
        if self.song.loop and home > self.song.time(self.song.loop[1] * self.song.bar) - 1e-6:
            raise ValueError(f'{self.name}: 되풀이 끝({self.song.loop[1]}마디) 뒤에 소리가 있습니다. 마디 수나 times를 확인하십시오')
        self.events.append(Event(max(0, int(round(sec * SR))), x.astype(np.float32), gain, self.song.in_loop(home), pitch))

    def play(self, bar: float, score: str, vel=0.65, oct: int = 0, db: float = 0.0, pos: float = 0.0, art: str = '', strum: float = 0.014) -> 'Track':
        """bar째 마디(1부터)의 pos번째 8분음표(0부터)에서 가락을 시작한다. art는 모든 음에 덧붙일 주법."""
        s = self.song
        if self.inst in DRUM:
            raise ValueError(f'{self.inst}은 beat로 적습니다')
        notes, length = parse(score, s.base + 12 * oct, s.mode, s.bar, pos)
        if not notes:
            return self
        u0 = (bar - 1) * s.bar + pos
        v0, v1 = (vel, vel) if np.isscalar(vel) else vel
        rng, gain = self._rng(), 10 ** (db / 20)
        evs = []
        for nt in notes:
            u = u0 + nt.pos
            a, b = s.time(u), s.time(u + nt.dur)
            v = (v0 + (v1 - v0) * nt.pos / max(length, 1)) * nt.vel * s.accent(u, .10 if self.inst in VOICES else .17)
            v = float(np.clip(v * (1 + rng.normal(0, .05) * self.human), .05, 1))
            jit = float(np.clip(rng.normal(0, .0065), -.016, .016)) * self.human
            evs.append([a + jit, b - a, nt.pitch, v, nt.art + art, nt.grace, s.time(u)])
            for p in nt.pitch:
                self.notes.append((a, b - a, p, v, int(u // s.bar) + 1))
        if self.inst in VOICES:
            self._lines(evs, gain, rng)
            return self
        for a, d, ps, v, ar, gr, home in evs:
            for i, g in enumerate(gr):
                gt = .075 * (len(gr) - i)
                self._put(a - gt, self._note(g, .08, v * .6, '', self._rng()), gain, home, g)
            if self.inst in CHORD:
                self._put(a, CHORD[self.inst](ps if len(ps) > 1 else ps[0], d, v, ar, self._rng()), gain, home)
            elif '%' in ar:  # 굴림: 점점 여리게, 고르지 않게
                k = max(2, int(round(d / .085)))
                for j in range(k):
                    lv = v * (.55 + .45 * abs(np.cos(j * .9))) * (1 - .25 * j / k)
                    self._put(a + d * j / k + rng.normal(0, .003), self._note(ps[j % len(ps)], d / k, lv, '', self._rng()), gain, home, ps[j % len(ps)])
            else:
                for i, p in enumerate(ps):
                    self._put(a + i * strum, self._note(p, d, v * (.93 ** i), ar, self._rng()), gain * (.85 if len(ps) > 1 else 1), home, p)
        return self

    def damped(self, e: Event) -> Arr:
        """같은 줄을 다시 뜯으면 앞 소리는 거기서 멎는다. 되풀이로 돌아온 첫 음도 끝에 남은 울림을 끊는다."""
        if self.inst not in ('가야금', '거문고') or e.pitch < 0:
            return e.x
        near = int(.03 * SR)  # 두 가락이 한 줄에서 겹친 것은 끊지 않는다
        L = self.song.loop_len if self.song.loop else 0
        again = [q.at + off - e.at for q in self.events if q.pitch == e.pitch for off in ((0, L) if e.loop and q.loop else (0,))]
        n = min((g for g in again if g > near), default=len(e.x)) + int(.004 * SR)
        return e.x if n >= len(e.x) else fade(e.x[:n], 0, .018)

    def _note(self, p, d, v, ar, rng):
        kw = {} if self.ring is None else {'ring': self.ring}
        return PLUCK[self.inst](p, d, v, ar, rng, **kw)

    def _lines(self, evs, gain, rng):
        """쉼표에서 끊어 한 호흡씩 만든다. 앞꾸밈음은 제 음의 앞을 조금 떼어 쓴다."""
        cur, homes = [], []

        def flush():
            if cur:
                o = cur[0][0]
                self._put(o, line(self.inst, [(t - o, d, p, v, a) for t, d, p, v, a in cur], self._rng()), gain, homes[0])
            cur.clear()
            homes.clear()

        for i, (a, d, ps, v, ar, gr, home) in enumerate(evs):
            if len(ps) > 1:
                raise ValueError(f'{self.inst}은 한 번에 한 음만 냅니다. 줄을 하나 더 만드십시오')
            nx = evs[i + 1] if i + 1 < len(evs) else None
            joined = nx is not None and abs(nx[6] - home - d) < .004
            end = nx[0] if joined else a + d * .97
            if cur and home - homes[-1] > 1e-6 and a - (cur[-1][0] + cur[-1][1]) > .03:
                flush()
            for g in gr:
                q = min(.072, (end - a) * .3 / len(gr))
                cur.append((a, q, g, v * .85, '='))
                homes.append(home)
                a += q
            k = max(2, int(round((end - a) / .10))) if '%' in ar else 1
            for j in range(k):
                q = (end - a) / k
                cur.append((a + j * q, q, ps[0], v * (1 if j == 0 else .8), ar.replace('%', '')))
                homes.append(home)
        flush()

    def beat(self, bar: float, pattern: str, vel: float = 0.65, times: int = 1, step: float = 1.0, pos: float = 0.0, db: float = 0.0, vary: float = 1.0) -> 'Track':
        """장단을 times번 되풀이한다. step은 한 글자의 8분음표 수(0.5면 16분). vary는 되풀이마다 세기가 달라지는 정도."""
        s = self.song
        if self.inst not in DRUM:
            raise ValueError(f'{self.inst}은 play로 적습니다')
        cells = strokes(pattern)
        rng, gain = self._rng(), 10 ** (db / 20)
        kw = {} if self.tune is None else {'tune': self.tune}
        u0 = (bar - 1) * s.bar + pos
        for r in range(times):
            swell = 1 + .05 * vary * rng.normal()
            for i, (ch, lv) in enumerate(cells):
                if not ch:
                    continue
                u = u0 + (r * len(cells) + i) * step
                v = float(np.clip(vel * lv * swell * s.accent(u, .14) * (1 + rng.normal(0, .06) * vary), .04, 1))
                t = s.time(u)
                j = float(np.clip(rng.normal(0, .005), -.012, .012)) * self.human
                self._put(t + j, DRUM[self.inst](ch, v, self._rng(), s.unit_at(u) * step, **kw), gain, t)
                self.hits.append((t, ch, v, int(u // s.bar) + 1))
        return self

    def add(self, bar: float, x: Arr, pos: float = 0.0, db: float = 0.0) -> 'Track':
        """직접 만든 소리를 그 자리에 놓는다."""
        t = self.song.time((bar - 1) * self.song.bar + pos)
        self._put(t, x, 10 ** (db / 20), t)
        return self

    def bed(self, x: Arr, db: float = 0.0) -> 'Track':
        """되풀이 구간 길이의 이어지는 소리(loop_noise)를 곡 내내 깐다."""
        if len(x) != self.song.loop_len:
            raise ValueError(f'깔개 길이는 정확히 {self.song.loop_len}표본(song.loop_sec초)이어야 합니다')
        self.beds.append(x * 10 ** (db / 20))
        return self


class Song:
    def __init__(self, name: str, bpm: float, meter: str = '12/8', key: str = 'D', mode: str = '장', loop: tuple | None = (1, 16), lufs: float = -17,
                 reverb: str = 'hall', seed: int = 1, tail: float = 3.0, echo: tuple = (3, .35), warm: float = 0.35, glue: float = 1.0, air: float = 3.0):
        """echo=(8분음표 수, 되먹임). warm은 살짝 눌린 테이프 느낌, glue는 전체 압축의 세기(0이면 끔), air는 3kHz 위를 여는 dB. tail은 한 번만 도는 곡의 여운(초)."""
        self.name, self.bpm, self.meter, self.base, self.mode = name, bpm, meter, key_midi(key), mode
        self.bar, self.beat_len = METER[meter]
        self.loop, self.lufs, self.space, self.seed, self.tail, self.echo_set, self.warm, self.glue, self.air = loop, lufs, reverb, seed, tail, echo, warm, glue, air
        self.tempi: dict[int, tuple[float, float]] = {}
        self.tracks: list[Track] = []
        self._bars = np.array([0.0])
        self.info: dict = {}

    # 시간 ─ 마디마다 빠르기를 따로 가질 수 있다
    def tempo(self, first: int, last: int, start: float, end: float | None = None) -> 'Song':
        """first~last 마디의 빠르기를 start에서 end(bpm)까지 천천히 바꾼다. 가락을 적기 전에 부른다."""
        if self.tracks and any(t.events for t in self.tracks):
            raise ValueError('tempo는 play·beat보다 먼저 부르십시오')
        end = start if end is None else end
        k = last - first + 1
        for i in range(k):
            self.tempi[first + i] = (start + (end - start) * i / k, start + (end - start) * (i + 1) / k)
        self._bars = np.array([0.0])
        return self

    def _bar_sec(self, b: int) -> float:
        p, q = self.tempi.get(b, (self.bpm, self.bpm))
        return self.bar / self.beat_len * 60 * 2 / (p + q)

    def time(self, u: float) -> float:
        """곡 처음부터 센 8분음표 수 → 초."""
        b = int(np.floor(u / self.bar + 1e-9))
        if b < 0:
            return u / self.bar * self._bar_sec(1)
        while len(self._bars) <= b + 1:
            self._bars = np.append(self._bars, self._bars[-1] + self._bar_sec(len(self._bars)))
        fr = u / self.bar - b
        p, q = self.tempi.get(b + 1, (self.bpm, self.bpm))
        if p != q:  # 마디 안에서도 매끄럽게
            fr = fr * (1 + (q - p) / (p + q) * (1 - fr))
        return float(self._bars[b] + fr * self._bar_sec(b + 1))

    def unit_at(self, u: float) -> float:
        return self.time(u + 1) - self.time(u)

    def accent(self, u: float, amount: float) -> float:
        """마디 첫 박은 세게, 박 사이는 여리게."""
        x = u % self.bar
        if x < 1e-6:
            return 1.0
        if abs(x - self.bar / 2) < 1e-6 and self.bar != 6:
            return 1 - amount * .35
        return 1 - amount * (.5 if x % self.beat_len < 1e-6 else 1.0)

    def in_loop(self, t: float) -> bool:
        return self.loop is not None and self.loop_from - 1e-6 <= t < self.time(self.loop[1] * self.bar) - 1e-6

    @property
    def loop_from(self) -> float:
        return self.time((self.loop[0] - 1) * self.bar)

    @property
    def loop_len(self) -> int:
        # 64의 배수로 맞춰야 압축기의 칸이 두 바퀴에서 똑같이 놓인다
        return int(round((self.time(self.loop[1] * self.bar) - self.loop_from) * SR / 64)) * 64

    @property
    def loop_sec(self) -> float:
        return self.loop_len / SR

    def track(self, inst: str, vol: float = 0.0, pan: float = 0.0, rev: float = 0.22, wide: float | None = None, echo: float = 0.0, eq: list | None = None,
              comp: float = 0.0, ring: float | None = None, tune: float | None = None, name: str | None = None, human: float = 1.0) -> Track:
        """vol dB, pan -1(왼)~1(오른), rev·echo 0~1 보내기, wide 0~1 넓이, eq [('pk',800,-2,1),...], comp 0~1 눌러 고르게."""
        if inst not in {**PLUCK, **CHORD, **VOICES, **DRUM}:
            raise ValueError(f'없는 악기: {inst}')
        nm = name or f'{inst}{1 + sum(t.inst == inst for t in self.tracks)}'
        t = Track(self, inst, nm, vol, pan, rev, .7 if wide is None and inst == '패드' else (wide or 0), echo, _AUTO_EQ[inst] + (eq or []), comp, ring, tune, human)
        self.tracks.append(t)
        return t

    # 섞기
    def mix(self, only: list[str] | None = None) -> Arr:
        """도입부 + 되풀이 두 번을 섞은 스테레오(음량 맞추기 전). only로 몇 줄만 들어 볼 수 있다."""
        if self.loop:
            total = int(self.loop_from * SR) + 2 * self.loop_len + 2 * SR
        else:
            total = max(e.at + len(e.x) for t in self.tracks for e in t.events) + int(self.tail * SR)
        dry, wet, ech = np.zeros((2, total)), np.zeros((2, total)), np.zeros(total)
        self.levels = {}
        for t in self.tracks:
            if only and t.name not in only and t.inst not in only:
                continue
            x = np.zeros(total)
            for e in t.events:
                ex = t.damped(e)
                for off in ((0, self.loop_len, 2 * self.loop_len) if e.loop else (0,)):
                    a = e.at + off
                    b = min(a + len(ex), total)
                    if b > a:
                        x[a:b] += ex[:b - a] * e.gain
            for bed in t.beds:
                x += np.tile(bed, total // len(bed) + 2)[-int(self.loop_from * SR) % len(bed):][:total]
            for q in t.eqs:
                x = eq(x, *q)
            if t.comp:
                x = compress(x[None], -20, 1 + 3 * t.comp, .006, .12)[0]
            x *= 10 ** (t.vol / 20)
            self.levels[t.name] = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
            th = (t.pan + 1) * np.pi / 4
            st = np.stack([x * np.cos(th), x * np.sin(th)]) * np.sqrt(2)
            if t.wide:  # 가운데 소리는 그대로 두고 양옆에만 다른 소리를 얹어 모노에서도 안 변한다
                side = signal.fftconvolve(x, _decor())[:total] * t.wide * .8
                st += np.stack([side, -side])
            dry += st
            wet += st * t.rev
            ech += x * t.echo
        if ech.any():
            wet_e = self._echo(ech)
            dry += wet_e
            wet += wet_e * .35
        out = dry + reverb(wet, self.space)
        return out

    def _echo(self, x: Arr) -> Arr:
        gap, fb = self.echo_set
        d = int(self.time(gap) * SR)
        out, cur = np.zeros((2, len(x))), hp(lp(x, 2600, 1), 250, 1)
        for i in range(1, 9):
            g = fb ** i
            if i * d >= len(x) or g < .01:
                break
            s = np.concatenate([np.zeros(i * d), cur[:-i * d]]) * g
            out[i % 2] += s
            out[1 - i % 2] += s * .35
            cur = lp(cur, 3200, 1)
        return out

    def render(self) -> tuple[Arr, int, int]:
        """다 만든 소리와 (되풀이 시작, 끝) 표본. 음량까지 맞춘다."""
        x = self.mix()
        x = eq(hp(x, 28), 'hs', 3000, self.air, .7)
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * .1
        if self.glue:
            x = compress(x, -21, 1 + .8 * self.glue, .025, .22)
        if self.warm:
            x = np.stack([drive(c * 1.4, .25 + self.warm * .8) for c in x])
        s = e = 0
        if self.loop:
            x, s, e = self._seam(x)
        x = x * 10 ** ((self.lufs - loudness(x)[0]) / 20)
        for _ in range(3):  # 한계기가 깎는 만큼 다시 올린다
            x_out = limit(x, -2.1)
            gap = self.lufs - loudness(x_out)[0]
            if abs(gap) < .1:
                break
            x = x * 10 ** (gap / 20)
        x_out = limit(x, -2.1)
        self.info['squash'] = 20 * np.log10(np.abs(x).max() / np.abs(x_out).max())
        if self.loop:
            x_out = self._stitch(x_out, s, e)
        else:
            x_out = fade2(x_out, 0, .6)
        return x_out, s, e

    def _seam(self, x: Arr) -> tuple[Arr, int, int]:
        """앞에서 넘어온 여운이 가신 자리를 찾아 되풀이 시작점으로 삼는다. 거기서는 첫 바퀴와 둘째 바퀴가 똑같다."""
        L, a = self.loop_len, int(self.loop_from * SR)
        diff = x[:, a:a + L] - x[:, a + L:a + 2 * L]
        w = SR // 4
        k = L // w
        d = np.sqrt((diff[:, :k * w].reshape(2, k, w) ** 2).mean((0, 2)))
        ref = np.sqrt(np.mean(x[:, a:a + L] ** 2))
        bad = np.nonzero(d > ref * 10 ** (-54 / 20))[0]
        s = a + (bad[-1] + 3 if len(bad) else 2) * w
        if s > a + L * .6:
            raise ValueError('여운이 되풀이 구간의 절반을 넘습니다. 끝 마디의 긴 소리를 줄이십시오')
        # 그 뒤 4초 안에서 가장 조용한 틈에 두면 mp3의 오차까지 숨는다
        loud = ndimage.uniform_filter1d((x[:, s:s + 4 * SR] ** 2).sum(0), int(.06 * SR))[int(.05 * SR):-int(.05 * SR)]
        s += int(.05 * SR) + int(np.argmin(loud))
        self.info['seam_wait'] = (s - a) / SR
        return x[:, :s + L + SR + 4096], s, s + L

    @staticmethod
    def _stitch(x: Arr, s: int, e: int) -> Arr:
        w = min(int(.25 * SR), s)
        u = np.cos(np.linspace(0, np.pi / 2, w)) ** 2
        y = x[:, :e + SR].copy()
        y[:, e - w:e] = y[:, e - w:e] * u + y[:, s - w:s] * (1 - u)
        y[:, e:] = y[:, s:s + SR]
        return y

    def export(self, out: str | None = None) -> dict:
        """<이름>.mp3와 <이름>.json을 쓰고 잰 값을 돌려준다."""
        out = out or OUT
        os.makedirs(out, exist_ok=True)
        x, s, e = self.render()
        path = os.path.join(out, self.name + '.mp3')
        for ceil in (-2.1, -2.8, -3.6):  # mp3로 바꾸면 크기가 조금 줄고 최고값은 튄다
            write_mp3(path, limit(x, ceil))
            I, tp = loudness(path)
            if abs(self.lufs - I) > .15:
                x = x * 10 ** ((self.lufs - I) / 20)
                write_mp3(path, limit(x, ceil))
                I, tp = loudness(path)
            if tp <= -1.5:
                break
        meta = {'start': round(s / SR, 6), 'end': round(e / SR, 6)}
        loops = LOOPS if out == OUT else out
        os.makedirs(loops, exist_ok=True)
        _write_json(os.path.join(loops, self.name + '.json'), meta)
        self.path = path
        r = report(path, meta)
        r['여운 대기'] = round(self.info.get('seam_wait', 0), 2)
        r['4마디씩 LUFS'] = self.shape(x)
        r['가장 많이 누른 dB'] = round(self.info['squash'], 1)
        print(self.name, json.dumps(r, ensure_ascii=False), flush=True)
        return r

    # 점검
    def shape(self, x: Arr) -> list[float]:
        """네 마디씩 잰 크기. 곡의 오르내림이 있는지 본다(다 같으면 지루하다)."""
        end, out, b = x.shape[1] / SR, [], 0
        while self.time(b * self.bar) + 1 < end:
            a, z = self.time(b * self.bar), min(self.time((b + 4) * self.bar), end)
            if z - a >= 1:
                out.append(loudness(x[:, int(a * SR):int(z * SR)])[0])
            b += 4
        return out

    def lint(self) -> list[str]:
        """악보를 따져 고칠 만한 것을 알려 준다."""
        out = []
        for t in self.tracks:
            if not t.notes:
                continue
            ps = [n[2] for n in t.notes]
            lo, hi = RANGE[t.inst]
            tag = '' if lo <= min(ps) and max(ps) <= hi else '  <- 권장 음역 밖'
            out.append(f'{t.name}: 음 {len(ps)}개, 음역 {_nm(min(ps))}~{_nm(max(ps))}{tag}')
        alln = sorted((n[0], n[0] + n[1], n[2], t.name, n[4]) for t in self.tracks for n in t.notes)
        clash = {}
        for i, a in enumerate(alln):
            for b in alln[i + 1:]:
                if b[0] >= a[1]:
                    continue
                over = min(a[1], b[1]) - max(a[0], b[0])
                iv = abs(a[2] - b[2])
                if over > .12 and iv % 12 in (1, 11):
                    k = (b[4], a[3], b[3], _nm(a[2]), _nm(b[2]))
                    clash[k] = clash.get(k, 0) + over
        out += [f'반음 충돌 {k[0]}마디: {k[1]} {k[3]} × {k[2]} {k[4]} ({v:.2f}초)' for k, v in sorted(clash.items())]
        if not clash:
            out.append('반음 충돌 없음')
        last = max([n[4] for t in self.tracks for n in t.notes] + [h[3] for t in self.tracks for h in t.hits] + [1])
        for b in range(1, last + 1, 4):
            on = [t.name for t in self.tracks if any(b <= n[4] < b + 4 for n in t.notes) or any(b <= h[3] < b + 4 for h in t.hits)]
            out.append(f'{b:>3}~{b + 3}마디: ' + ' '.join(on))
        if self.loop:
            out.append(f'되풀이 {self.loop_sec:.1f}초, 도입부 {self.loop_from:.1f}초')
            if not 60 <= self.loop_sec <= 100:
                out.append('되풀이 길이가 60~100초를 벗어났습니다')
        print('\n'.join(out), flush=True)
        return out

    def draw(self, png: str):
        """위에서부터 파형, 스펙트로그램, 악보. export 뒤에 부른다."""
        draw(getattr(self, 'path', None) or self.render()[0], png, title=self.name, song=self)


# ───────────────────────── 소리 다듬기 ─────────────────────────

@lru_cache(None)
def _decor() -> Arr:
    """크기는 그대로, 위상만 흩뜨리는 짧은 거르개."""
    n = 1024
    r = rng_of('넓게')
    h = np.fft.irfft(np.exp(1j * np.cumsum(r.normal(0, .9, n // 2 + 1))), n) * np.exp(-np.arange(n) / 260)
    return h / np.sqrt(np.sum(h ** 2))


# 이름: (전체 여운 초, 고음 여운 비율, 첫 반사까지 초, 세기, 밝기 Hz)
SPACES = {'room': (.75, .55, .008, .9, 6500), 'hall': (2.0, .42, .022, .8, 5200), 'field': (1.3, .5, .035, .55, 6000),
          'cave': (2.7, .28, .030, .95, 3200), 'temple': (3.8, .30, .040, .95, 3600), 'void': (4.8, .40, .060, 1.0, 4800)}


@lru_cache(None)
def _ir(space: str) -> Arr:
    rt, hi, pre, lv, br = SPACES[space]
    r = rng_of('잔향', space)
    n = int((rt * 1.15 + pre) * SR)
    t = np.arange(n) / SR
    y = np.zeros((2, n))
    for lo_, up, k in ((150, 400, 1.0), (400, 1000, 1.0), (1000, 2500, .5 + .5 * hi), (2500, 6000, hi), (6000, 12000, hi * .6)):
        x = np.stack([bp(r.standard_normal(n), lo_, up, 2) for _ in range(2)])
        g = 1 / np.sqrt(np.mean(x ** 2)) / (1 + (lo_ / br) ** 2) * (up / lo_) ** .1
        y += x * np.exp(-6.9 * t / (rt * k)) * g
    y *= 1 - np.exp(-t / .018)
    y = np.concatenate([np.zeros((2, int(pre * SR))), y], 1)[:, :n]
    for i in range(9):  # 첫 반사 몇 개가 방의 크기를 알려 준다
        a = int((pre * .5 + pre * 2.2 * r.random() + .004 * i) * SR)
        y[i % 2, a] += r.uniform(6, 14) * (.8 ** i)
        y[1 - i % 2, a + int(r.integers(8, 40))] += r.uniform(2, 6) * (.8 ** i)
    y = np.stack([lp(c, br * 1.6, 1) for c in y])
    y *= np.clip((n - np.arange(n)) / (.15 * SR), 0, 1)
    return y / np.sqrt(np.sum(y ** 2) / 2) * lv


def reverb(x: Arr, space: str = 'hall') -> Arr:
    """모노나 스테레오에 잔향만 돌려준다(원래 소리는 안 섞임). 길이는 그대로."""
    st = np.stack([x, x]) if x.ndim == 1 else x
    ir = _ir(space)
    m = st * .8 + st[::-1] * .2
    return np.stack([signal.oaconvolve(hp(m[c], 140, 1), ir[c])[:x.shape[-1]] for c in range(2)])


def compress(x: Arr, thr: float, ratio: float, att: float, rel: float) -> Arr:
    """부드러운 압축. thr은 dB. 32표본마다 세기를 따라간다."""
    h = 32
    n = x.shape[-1]
    k = n // h + 1
    p = np.zeros(k)
    pw = (x ** 2).mean(0)
    m = pw[:n // h * h].reshape(-1, h).mean(1)
    p[:len(m)] = m
    db = 10 * np.log10(ndimage.uniform_filter1d(p, 15) + 1e-10)
    over = db - thr
    knee = 8.0
    want = np.where(over > knee / 2, over, np.where(over < -knee / 2, 0, (over + knee / 2) ** 2 / (2 * knee))) * (1 / ratio - 1)
    ca, cr = np.exp(-h / SR / att), np.exp(-h / SR / rel)
    g, cur = np.empty(k), 0.0
    for i, w in enumerate(want.tolist()):
        c = ca if w < cur else cr
        cur = c * cur + (1 - c) * w
        g[i] = cur
    return x * 10 ** (np.interp(np.arange(n), np.arange(k) * h + h / 2, g) / 20)


def limit(x: Arr, ceil: float = -2.1) -> Arr:
    """미리 보고 누르는 한계기. 표본 사이 최고값(4배)까지 본다. ceil은 dBTP."""
    c = 10 ** (ceil / 20)
    one = x.ndim == 1
    st = x[None] if one else x
    n = st.shape[-1]
    pk = np.max([np.abs(signal.resample_poly(ch, 4, 1))[:4 * n].reshape(n, 4).max(1) for ch in st], 0)
    if pk.max() <= c:
        return x
    w = int(.012 * SR) | 1
    g = ndimage.minimum_filter1d(np.minimum(1, c / np.maximum(pk, 1e-9)), 2 * w + 1)
    slow = ndimage.minimum_filter1d(g, int(.05 * SR))
    slow = ndimage.uniform_filter1d(ndimage.uniform_filter1d(slow, int(.024 * SR)), int(.024 * SR))
    win = np.hanning(w + 2)[1:-1]
    g = np.minimum(signal.fftconvolve(np.pad(g, w // 2, mode='edge'), win / win.sum(), 'valid'), slow)
    y = st * g
    return y[0] if one else y


def fade2(x: Arr, a: float, r: float) -> Arr:
    return np.stack([fade(c, a, r) for c in x])


# ───────────────────────── 내보내기와 재기 ─────────────────────────

def _ff(args: list[str], data: bytes | None = None) -> subprocess.CompletedProcess:
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-y', *args] if data is None else ['ffmpeg', '-hide_banner', '-y', *args], input=data, capture_output=True, timeout=300)
    if p.returncode:
        raise RuntimeError(p.stderr.decode()[-800:])
    return p


def _raw(x: Arr) -> tuple[list[str], bytes]:
    st = x[None] if x.ndim == 1 else x
    return ['-f', 'f32le', '-ar', str(SR), '-ac', str(len(st)), '-i', 'pipe:0'], st.T.astype('<f4').tobytes()


def _atomic(path: str, write):
    """여럿이 동시에 써도 반쪽 파일이 보이지 않게 옆에 쓰고 바꿔 끼운다."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix='.' + os.path.basename(path), suffix=os.path.splitext(path)[1])
    os.close(fd)
    write(tmp)
    os.chmod(tmp, 0o664)
    os.replace(tmp, path)


def _write_json(path: str, obj):
    def w(tmp):
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False)
    _atomic(path, w)


def write_mp3(path: str, x: Arr, kbps: int = 96):
    a, d = _raw(x)
    _atomic(path, lambda tmp: _ff([*a, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-map_metadata', '-1', tmp], d))


def write_wav(path: str, x: Arr):
    a, d = _raw(x)
    _ff([*a, '-c:a', 'pcm_s16le', path], d)


def read(path: str) -> Arr:
    """소리 파일 → (채널, 표본)."""
    ch = int(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=channels', '-of', 'csv=p=0', path], capture_output=True, text=True, check=True, timeout=60).stdout.split()[0].strip(','))
    p = _ff(['-i', path, '-f', 'f32le', '-ar', str(SR), 'pipe:1'])
    return np.frombuffer(p.stdout, '<f4').reshape(-1, ch).T.astype(float)


def loudness(src) -> tuple[float, float]:
    """(통합 LUFS, 참값 최고 dBTP). 배열이나 파일 경로."""
    args, d = (['-i', src], None) if isinstance(src, str) else _raw(src)
    e = _ff([*args, '-af', 'ebur128=peak=true', '-f', 'null', '-'], d).stderr.decode()
    tail = e[e.rindex('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+|-inf|nan)', tail)[1]), float(re.search(r'Peak:\s+(-?[\d.]+|-inf)', tail)[1])


def seam(x: Arr, s: int, e: int) -> dict:
    """이음매 검사. 끝에서 처음으로 건너뛸 때 튀는 정도(평소 표본 변화의 몇 배)와 앞뒤 50ms의 어긋남(dB)."""
    w = int(.05 * SR)
    jump = np.abs(x[:, s] - x[:, e - 1]).max()
    around = np.abs(np.diff(np.concatenate([x[:, e - w:e], x[:, s:s + w]], 1), axis=1))
    a, b = x[:, s - w:s + w], x[:, e - w:e + w]
    err = np.sqrt(np.mean((a - b) ** 2)) / (np.sqrt(np.mean(a ** 2)) + 1e-9)
    return {'건너뜀': round(float(jump / (np.sqrt(np.mean(around ** 2)) + 1e-9)), 2), '어긋남dB': round(float(20 * np.log10(err + 1e-9)), 1)}


BANDS = ((20, 80), (80, 250), (250, 800), (800, 2500), (2500, 5000), (5000, 16000))


def bands(x: Arr) -> dict:
    """대역마다 차지하는 몫(%)."""
    f, p = signal.welch(x.mean(0) if x.ndim == 2 else x, SR, nperseg=8192)
    tot = p.sum()
    return {f'{a}-{b}': round(float(p[(f >= a) & (f < b)].sum() / tot * 100), 1) for a, b in BANDS}


def report(path: str, meta: dict | None = None) -> dict:
    """만든 파일을 다시 풀어서 잰다."""
    x = read(path)
    I, tp = loudness(path)
    r = {'길이': round(x.shape[1] / SR, 2), 'LUFS': I, 'dBTP': tp, '대역%': bands(x), 'KB': os.path.getsize(path) // 1024}
    if len(x) == 2:
        r['모노상관'] = round(float(np.corrcoef(x)[0, 1]), 2)
    if meta and meta['end']:
        s, e = round(meta['start'] * SR), round(meta['end'] * SR)
        r['되풀이'] = [meta['start'], meta['end'], round(meta['end'] - meta['start'], 3)]
        r['이음매'] = seam(x, s, e)
    return r


def peak_of(x: Arr) -> float:
    """가장 크게 들리는 순간(초). 게임이 이 순간을 맞는 순간에 맞춘다."""
    w = int(.012 * SR)
    return float(np.argmax(np.convolve(x ** 2, np.ones(w) / w, 'same')) / SR)


def export_sfx(sounds: dict[str, Arr], out: str | None = None, names: dict[str, str] | None = None, gap: float = 0.2) -> dict:
    """소리마다 모노 배열을 받아 sfx.mp3와 sfx.json을 쓴다. 최고값은 -3dBFS 안쪽으로 누른다.

    sfx.json은 부르는 이름마다 변주를 [자리, 길이, 가장 큰 순간]으로 늘어놓은 것이다. 이름을 나눠 갖는 변주가 있으면 names에 소리마다 부르는 이름을 준다.
    """
    out = out or OUT
    os.makedirs(out, exist_ok=True)
    parts, table, t = [np.zeros(int(gap * SR))], {}, int(gap * SR)
    for k, x in sounds.items():
        x = limit(fade(np.asarray(x, float), .0005, .01), -3.6)
        table[k] = [round(t / SR, 4), round(len(x) / SR, 4)]
        parts += [x, np.zeros(int(gap * SR))]
        t += len(x) + int(gap * SR)
    write_mp3(os.path.join(out, 'sfx.mp3'), np.concatenate(parts), 64)
    back = read(os.path.join(out, 'sfx.mp3'))[0]  # 압축하면 가장 큰 순간이 옮겨 가기도 해서, 게임이 실제로 트는 소리에서 잰다
    for at in table.values():
        at.append(round(peak_of(back[int(at[0] * SR):int((at[0] + at[1]) * SR)]), 3))
    takes: dict[str, list] = {}
    for k, at in table.items():
        takes.setdefault(names[k] if names else k, []).append(at)
    _write_json(os.path.join(out, 'sfx.json'), takes)
    return table


def merge_music(out: str | None = None) -> dict:
    """곡마다 쓴 <이름>.json을 music.json으로 합친다."""
    out = out or OUT
    table = {}
    for p in sorted(glob.glob(os.path.join(LOOPS if out == OUT else out, '*.json'))):
        k = os.path.splitext(os.path.basename(p))[0]
        if k in ('music', 'sfx'):
            continue
        with open(p, encoding='utf-8') as f:
            m = json.load(f)
        if set(m) != {'start', 'end'}:
            raise ValueError(f'{p}: start와 end만 있어야 합니다')
        if not os.path.exists(os.path.join(out, k + '.mp3')):
            raise FileNotFoundError(f'{k}.mp3가 없습니다')
        table[k] = m
    _write_json(os.path.join(out, 'music.json'), table)
    return table


def pitch_of(x: Arr, lo: float = 60, hi: float = 1600, hop: float = .01) -> tuple[Arr, Arr]:
    """음높이 추적(자기상관). (시각, 미디 음높이) — 소리가 없거나 흐리면 nan."""
    x = x.mean(0) if x.ndim == 2 else x
    w, h = int(max(.046, 3 / lo) * SR), int(hop * SR)
    ts, out = [], []
    ref = np.sqrt(np.mean(x ** 2))
    for i in range(0, len(x) - 2 * w, h):
        a = x[i:i + 2 * w] - x[i:i + 2 * w].mean()
        ts.append((i + w) / SR)
        if np.sqrt(np.mean(a ** 2)) < ref * .05:
            out.append(np.nan)
            continue
        f = np.fft.rfft(a[:w], 4 * w)
        r = np.fft.irfft(np.conj(f) * np.fft.rfft(a, 4 * w))[:w]
        c = np.concatenate([[0], np.cumsum(a ** 2)])
        nsdf = 2 * r / (c[w] + c[w:2 * w] - c[:w] + 1e-9)
        p0, p1 = int(SR / hi), min(int(SR / lo), w - 2)
        seg = nsdf[p0:p1]
        pk = np.nonzero((seg[1:-1] > seg[:-2]) & (seg[1:-1] >= seg[2:]))[0] + 1
        if not len(pk) or seg[pk].max() < .6:
            out.append(np.nan)
            continue
        k = pk[np.nonzero(seg[pk] > .9 * seg[pk].max())[0][0]] + p0
        y0, y1, y2 = nsdf[k - 1:k + 2]
        k = k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2)
        out.append(69 + 12 * np.log2(SR / k / 440))
    return np.array(ts), np.array(out)


_NAMES = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')


def _nm(m: float) -> str:
    return f'{_NAMES[int(round(m)) % 12]}{int(round(m)) // 12 - 1}'


def draw(src, png: str, title: str = '', song: Song | None = None, pitch: bool = False, span: tuple | None = None):
    """파형·스펙트로그램(·악보·음높이) 그림. src는 배열이나 파일. span=(초, 초)로 일부만."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    if any(f.name == 'NanumGothicCoding' for f in font_manager.fontManager.ttflist):
        plt.rcParams['font.family'] = 'NanumGothicCoding'
    plt.rcParams['axes.unicode_minus'] = False
    x = read(src) if isinstance(src, str) else (src[None] if src.ndim == 1 else src)
    t0, t1 = span or (0, x.shape[1] / SR)
    x = x[:, int(t0 * SR):int(t1 * SR)]
    m = x.mean(0)
    rows = 3 if song else 2
    fig, ax = plt.subplots(rows, 1, figsize=(15, 3.6 * rows), sharex=True, constrained_layout=True, gridspec_kw={'height_ratios': [1, 3, 3][:rows]})
    k = max(1, len(m) // 6000)
    c = m[:len(m) // k * k].reshape(-1, k)
    ax[0].fill_between(t0 + np.arange(len(c)) * k / SR, c.min(1), c.max(1), lw=0)
    ax[0].set_title(title)
    nfft = 4096
    f, _, p = signal.spectrogram(np.pad(m, nfft // 2), SR, nperseg=nfft, noverlap=nfft - max(64, len(m) // 1500), window='blackmanharris')
    grid = np.geomspace(40, 16000, 420)
    db = 10 * np.log10(np.stack([np.interp(grid, f, c) for c in p.T], 1) + 1e-14)
    ax[1].imshow(db, origin='lower', aspect='auto', extent=(t0, t1, 0, 1), vmin=db.max() - 75, vmax=db.max(), cmap='magma')
    ly = lambda h: np.log(np.asarray(h) / 40) / np.log(400)
    ax[1].set_yticks(ly([50, 100, 200, 400, 800, 1600, 3200, 6400, 12800]), ['50', '100', '200', '400', '800', '1.6k', '3.2k', '6.4k', '12.8k'])
    if pitch:
        a, b = pitch_of(m)
        ax[1].plot(t0 + a, ly(440 * 2 ** ((b - 69) / 12)), 'c-', lw=.8)
    if song:
        cm = plt.get_cmap('tab10')
        rowy = min([n[2] for t in song.tracks for n in t.notes] or [60]) - 2
        for i, t in enumerate(song.tracks):
            for a, d, pch, v, _ in t.notes:
                ax[2].barh(pch, d * .96, left=a, height=.75, color=cm(i % 10), alpha=.3 + .7 * v)
            if t.hits:
                ax[2].scatter([h[0] for h in t.hits], [rowy] * len(t.hits), s=[60 * h[2] ** 2 for h in t.hits], color=cm(i % 10))
                rowy -= 2
            ax[2].plot([], [], color=cm(i % 10), lw=6, label=t.name)
        ax[2].legend(loc='upper right', ncol=5, fontsize=8)
        for b in range(int(t1 / song._bar_sec(1)) + 2):
            ax[2].axvline(song.time(b * song.bar), color='k', lw=.8 if b % 4 == 0 else .25)
        ax[2].set_xlim(t0, t1)
    fig.savefig(png, dpi=70)
    plt.close(fig)


# ───────────────────────── 악기 살펴보기 ─────────────────────────

_T = r"5,(3) 1(2) 2(1) 3~(3) 2(2) 1(1) | 2\(3) 3(2) 2(1) 1/(3) 6,_(3) | "
_TRY = {  # 악기: (옥타브, 가락) 또는 장단
    '가야금': (0, _T + "1,+5,+1(6) 5~(6)"), '거문고': (-1, _T + "1,(3) 1.(3) 5,*~(6)"),
    '쇠거문고': (-1, "1,+5,+1. 1,+5,+1. 1,+5,+1(2) 3,. 5,. 1,+5,+1(2) 6,,+3,(4) | 1,+5,+1~(12)"),
    '양금': (1, "5,(3) 1(2) 2(1) 3(3) 2(2) 1(1) | 2%(3) 3(2) 2(1) 1(3) 6,(3) | 1,+5,+1(6) 5(6)"),
    '베이스': (-2, "1(3) 5(2) 1'(1) 6(3) 5(2) 3(1) | 1/(6) 5,.(3) 1(3)"),
    '대금': (0, _T + r"5(3) 6(2) 1'(1) 2'\(3) 1'(2) 6(1) | [f] 5~(9) 쉼(3)"),
    '해금': (0, r"5(3) 6(2) 1'(1) 1'(3) 6(2) 5(1) | 6\(3) 5(2) 3(1) 5~(6) | {5}6(3) 5=(2) 3(1) 2/(3) 1_(3)"),
    '아쟁': (-1, _T + "1,~(12)"), '피리': (0, _T + "{2}3(1.5) 5.(1.5) 6*(3) 5~(6)"), '태평소': (1, _T + "{2}3(1.5) 5.(1.5) 6*(3) 5~(6)"),
    '패드': (0, "1+5(12) | 6,+3(12)"), '장구': '굿거리', '북': '둥..두.딱둥..두..', '큰북': '둥..두.딱둥..두..', '꽹과리': '갱.지갱.지갱지지캣..',
    '징': '징...........', '방울': '랑.....찰..찰..', '박': '박...........', '범종': '종...........',
}
_AIM = {'장구': -22, '북': -22, '큰북': -21, '꽹과리': -24, '징': -23, '방울': -27, '박': -26, '범종': -21, '베이스': -22, '태평소': -19.5}


def _try(inst: str) -> Arr:
    s = Song('시험', 70, loop=None, seed=3)
    t, what = s.track(inst, rev=0), _TRY[inst]
    if isinstance(what, str):
        t.beat(1, what, times=2, vel=.65)
    else:
        t.play(1, what[1], oct=what[0], vel=.65)
    return s.mix()


def preview(folder: str, *insts: str):
    """악기마다 짧은 가락을 wav와 그림으로 남긴다."""
    os.makedirs(folder, exist_ok=True)
    for k in insts or _TRY:
        x = _try(k)
        print(k, loudness(x), bands(x), flush=True)
        write_wav(f'{folder}/{k}.wav', x)
        draw(x, f'{folder}/{k}.png', title=k, pitch=k in _TRY and not isinstance(_TRY[k], str) and k not in CHORD)


def calibrate():
    """_LV에 넣을 새 값을 찍는다."""
    print({k: round(_LV[k] * 10 ** ((_AIM.get(k, -20) - loudness(_try(k) * .5)[0] - 6.02) / 20), 4) for k in _TRY})


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['preview'] and len(sys.argv) > 2:
        preview(*sys.argv[2:])
    elif sys.argv[1:] == ['calibrate']:
        calibrate()
    else:
        print(__doc__)
