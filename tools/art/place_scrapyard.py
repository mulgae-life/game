"""고철 산(부품이 모자라 세상에 못 나온 기계 호랑이가 스물여섯 해 태엽을 감던 곳)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_scrapyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_scrapyard·props_scrapyard(png)와 bg_scrapyard.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import ALL_COLORS, INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_granary import cut, turned
from place_oldhouse import PLAN, gather, wide
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from world import (BH, BW, HORIZON, T, alpha, check, chest as coffer, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in,
                   rng, spots, tile_noise)

ID = "scrapyard"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, FIRE, BLUE, TEAL = PAL["steel"], PAL["brass"], PAL["red"], PAL["fire"], PAL["blue"], PAL["teal"]
LACQ, FOX, WATER, ROSE, PURPLE, HEAL = PAL["lacquer"], PAL["fox"], PAL["water"], PAL["rose"], PAL["purple"], PAL["heal"]
WHITE, GLOW, NIGHT = PAL["mono"][2], PAL["glow"][0], PAL["night"]

# 어두운 색에서 밝은 색 순서
COPPER = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[2], FOX[3]]
RUST = [LACQ[0], LACQ[1], SKIN[0], LACQ[3], SKIN[1], LACQ[4]]
VERD = [WATER[0], TEAL[0], TEAL[1], TEAL[1], TEAL[2], TEAL[3]]
TIN = [STEEL[0], STEEL[1], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
GOLD = [LACQ[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
CREAM = [ROCK[2], IVORY[0], IVORY[1], IVORY[2], PAPER[3], IVORY[3]]
ENAMEL = [RED[0], RED[0], RED[1], RED[2], RED[3], ROSE[2]]
IRON = [INK, HAIR[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
METALS = [COPPER, VERD, TIN, GOLD, RUST, COPPER, TIN, VERD]
# 밑그림. 연필 선과 모눈
PENCIL, GRID, SHEET = STEEL[1], BLUE[4], IVORY[3]


# ---------------------------------------------------------------- 함께 쓰는 붓

TABLE = np.array([rgba(c)[:3] for c in sorted(ALL_COLORS)], float)


def wash(one: Cv, keep: float, toward: str) -> Cv:
    """그림을 한 빛깔 쪽으로 밀고 가장 가까운 공용 색으로 되돌린다. 그늘과 아지랑이에 쓴다"""
    arr = np.array(one.im)
    on = arr[:, :, 3] > 0
    if on.any():
        px = arr[on][:, :3].astype(float) * keep + np.array(rgba(toward)[:3], float) * (1 - keep)
        uniq, back = np.unique(px, axis=0, return_inverse=True)
        d = (((uniq[:, None, :] - TABLE[None]) * np.array([0.55, 0.77, 0.34])) ** 2).sum(2)
        arr[on, :3] = TABLE[d.argmin(1)][back.ravel()].astype(np.uint8)
    out = Cv(one.w, one.h)
    return out.paste(Image.fromarray(arr, "RGBA"), 0, 0)


def mono(one: Cv, ramp: list[str], lo: float = 20, hi: float = 215) -> Cv:
    """밝기만 남겨 한 빛깔 단계로 바꾼다. 먼 산의 고철에 쓴다"""
    arr = np.array(one.im).astype(float)
    lum = arr[:, :, 0] * 0.30 + arr[:, :, 1] * 0.59 + arr[:, :, 2] * 0.11
    out = Cv(one.w, one.h)
    return lay(out, (lum - lo) / (hi - lo) * len(ramp), ramp, arr[:, :, 3] > 0)


def step(ramp: list[str], lev: np.ndarray) -> np.ndarray:
    """0~5로 적은 밝기를 단계 수에 맞춘다"""
    return np.clip(np.floor(lev * len(ramp) / 6), 0, len(ramp) - 1)


def gear(cv: Cv, cx: float, cy: float, r: float, teeth: int, turn: float, ramp: list[str], holes: int = 5, seed: int = 0, bias: float = 0.0,
         line: str | None = INK, hub: list[str] = GOLD, patina: float = 0.0) -> np.ndarray:
    """쇠톱니. 테가 도드라지고 안쪽 판은 한 단 꺼졌으며 둥근 구멍이 뚫렸다. patina는 푸른 녹이 덮은 정도"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx) - turn
    u = -(dx * 0.60 + dy * 0.80) / np.maximum(d, 1)
    deep = max(1.7, r * 0.17)
    b = r - deep
    band = max(1.6, b * 0.22)
    f = (a * teeth / (2 * math.pi)) % 1
    tooth = (np.abs(f - 0.5) < 0.29 - np.clip((d - b) / deep, 0, 1) * 0.08) & (d <= r) & (d >= b - 0.5)
    core = b * 0.30
    lev = 3.0 + u * 0.5 + bias
    lev = np.where(d > b - 1.2, 3.2 + u * 1.7 + bias, lev)
    lev = np.where(tooth & (d > b), 3.0 + u * 1.2 + bias, lev)
    lev = np.where(d < b - band + 0.9, 2.0 - u * 1.6 + bias, lev)
    lev = np.where(d < b - band - 0.3, 2.0 + bias - (dx * 0.6 + dy * 0.8) / r * 0.9, lev)
    m = (d <= b) | tooth
    if r >= 8 and holes:
        mid = (b - band + core) / 2 + 0.3
        hr = min((b - band - core) * 0.40, mid * math.sin(math.pi / holes) * 0.74)
        q = (np.floor(a * holes / (2 * math.pi)) + 0.5) * 2 * math.pi / holes + turn
        hx, hy = dx - np.cos(q) * mid, dy - np.sin(q) * mid
        hd = np.hypot(hx, hy)
        lev = np.where((hd < hr + 1.1) & (d < b - band), 2.2 + (hx * 0.6 + hy * 0.8) / np.maximum(hd, 0.6) * 1.8 + bias, lev)
        m &= ~((hd < hr) & (d < b - band + 0.4))
    one = Cv(cv.w, cv.h)
    lay(one, step(ramp, lev), ramp, m)
    if patina:
        n = fbm(x, y, 4.5, 4.5, seed + 3, 2)
        lay(one, step(VERD, lev + 0.4), VERD, m & (clean((n < patina).astype(float)) > 0))
    if r >= 6:
        ball(one, cx, cy, max(1.6, core * 0.9), max(1.6, core * 0.9), hub, 0.06)
        if r >= 12:
            one.oval(round(cx) - 1, round(cy) - 1, 3, 3, INK)
    else:
        one.rect(round(cx) - 1, round(cy) - 1, 2, 2, ramp[0])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)
    return m


def loop(cv: Cv, cx: float, cy: float, rx: float, ry: float, w: float, ramp: list[str], tilt: float = 0.0) -> None:
    """둥근 쇠고리"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    ux, uy = dx * math.cos(tilt) + dy * math.sin(tilt), -dx * math.sin(tilt) + dy * math.cos(tilt)
    d = np.hypot(ux / rx, uy / ry)
    k = min(rx, ry)
    s = (1 - d) * k - w / 2
    u = -(dx * 0.6 + dy * 0.8) / np.maximum(np.hypot(dx, dy), 1)
    lay(cv, step(ramp, 3.2 - s / w * u * 3.4 + u * 0.6), ramp, (np.abs(s) <= w / 2) & (d < 1.01))


def windkey(cv: Cv, cx: float, cy: float, s: float, ramp: list[str], stem: float) -> None:
    """나비 모양 태엽 손잡이. 왕의 등에 꽂힌 것과 같은 모양이다"""
    one = Cv(cv.w, cv.h)
    one.rect(round(cx - s * 0.18), round(cy), max(2, round(s * 0.36)), round(stem), ramp[2]).rect(round(cx - s * 0.18), round(cy), 1, round(stem), ramp[4])
    for q in (-1, 1):
        loop(one, cx + q * s * 0.62, cy - s * 0.12, s * 0.62, s * 0.50, max(2.0, s * 0.27), ramp, q * -0.35)
    ball(one, cx, cy, s * 0.26, s * 0.26, ramp, 0.12)
    over(cv, one)


def coil(cv: Cv, cx: float, top: float, bot: float, r: float, ramp: list[str], pitch: float = 4) -> None:
    """용수철. 앞쪽 가닥은 밝고 뒤쪽 가닥은 어둡다"""
    n = max(2, round((bot - top) / pitch))
    for k in range(n):
        a = top + (bot - top) * k / n
        cv.line([(round(cx + r), round(a + pitch * 0.4)), (round(cx - r), round(a + pitch))], ramp[1])
    for k in range(n):
        a = top + (bot - top) * k / n
        p, q = (round(cx - r), round(a)), (round(cx + r), round(a + pitch * 0.4))
        cv.line([p, q], ramp[4]).line([(p[0], p[1] + 1), (q[0], q[1] + 1)], ramp[2]).px(p[0] + 1, p[1], ramp[5])


def tincan(cv: Cv, cx: float, top: float, w: float, h: float, label: list[str], mark: int = 0, seed: int = 0) -> None:
    """통조림 깡통. 위 뚜껑이 보이고 색종이 딱지를 둘렀다"""
    x, y = mesh(cv.w, cv.h)
    r, ry = w / 2, max(1.6, w * 0.15)
    s = np.clip((x - cx) / r, -1, 1)
    arc = np.sqrt(1 - s * s) * ry
    one = Cv(cv.w, cv.h)
    body = (np.abs(x - cx) <= r) & (y >= top) & (y <= top + h + arc - ry)
    lev = 3.4 - s * 1.7 + 1.5 * np.exp(-(((s + 0.45) / 0.2) ** 2)) - (s > 0.75) * 0.6
    lay(one, step(TIN, lev), TIN, body)
    v = (y - top - arc) / h
    lay(one, step(label, lev), label, body & (v > 0.24) & (v < 0.80))
    lay(one, x * 0, [TIN[1]], body & (np.abs(v - 0.13) * h < 0.5))
    lay(one, x * 0, [TIN[2]], body & (np.abs(v - 0.90) * h < 0.5))
    lid = np.hypot((x - cx) / r, (y - top) / ry) <= 1
    lay(one, step(TIN, 4.4 - s * 0.8), TIN, lid)
    if w > 9:
        lay(one, x * 0, [TIN[2]], (np.hypot((x - cx) / (r - 2), (y - top) / max(1, ry - 1)) < 1) & lid)
        lay(one, x * 0, [TIN[4]], (np.hypot((x - cx) / (r - 3), (y - top - 0.6) / max(1, ry - 1)) < 1) & lid)
    c, j = round(cx), round(top + h * 0.52 + ry * 0.7)
    if mark == 1:
        # 물고기
        one.grid(c - 4, j - 1, ["..ww...", ".wwwwkw", "wwkwww.", ".wwwwkw", "..ww..."], {"w": IVORY[3], "k": label[1]})
    elif mark == 2:
        # 별
        one.grid(c - 3, j - 2, ["...y..", "..yy..", "yyyyyy", ".yyyy.", ".y..y."], {"y": FIRE[4]})
    elif mark == 3:
        # 토마토
        one.grid(c - 3, j - 2, ["..gg..", ".rggr.", "rlrrrr", "rrrrrr", ".rrrr."], {"g": HEAL[1], "r": RED[2], "l": RED[3]})
    over(cv, one)


# 고철 조각. 모두 48x48 칸의 가운데에 그린다
C = 24


def _pot(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """뚜껑 덮은 냄비"""
    for q in (-1, 1):
        cv.rect(round(C + q * (s + 1.5) - 2), round(C - s * 0.15), 4, 3, ramp[3 if q < 0 else 1])
    turned(cv, C, [(C - s * 0.25, s), (C + s * 0.5, s * 0.96), (C + s * 0.75, s * 0.7)], ramp, seed, 0.1, 0.3, 0.8)
    turned(cv, C, [(C - s * 0.72, s * 0.3), (C - s * 0.45, s * 0.85), (C - s * 0.25, s * 1.08)], ramp, seed + 1, 0.4, 0.2)
    cv.rect(round(C - s * 1.08), round(C - s * 0.25), round(s * 2.16), 1, ramp[1])
    cv.rect(C - 1, round(C - s) - 1, 3, 3, INK).rect(C - 1, round(C - s) - 1, 2, 2, ramp[-1])


def _pan(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """바닥을 보인 프라이팬"""
    cv.line([(C, C), (round(C + s * 1.7), round(C + s * 0.9))], ramp[1], 4).line([(C, C - 1), (round(C + s * 1.7), round(C + s * 0.9) - 1)], ramp[3], 2)
    ball(cv, C, C, s, s, ramp, 0.0)
    loop(cv, C, C, s, s, max(1.6, s * 0.2), ramp)
    ball(cv, C - 0.5, C - 0.5, s * 0.55, s * 0.55, ramp, -0.12)


def _wheel(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """살이 촘촘한 자전거 바퀴"""
    x, y = mesh(cv.w, cv.h)
    d, a = np.hypot(x - C, y - C), np.arctan2(y - C, x - C) + seed * 0.37
    lay(cv, x * 0, [HAIR[0]], d < s)
    n = 10
    f = np.abs(((a * n / (2 * math.pi)) % 1) - 0.5) * 2 * math.pi / n * d
    lay(cv, (y < C) + 0.0, [ramp[3], ramp[4]], (f < 0.55) & (d < s))
    loop(cv, C, C, s, s, max(1.4, s * 0.17), [INK, HAIR[1], HAIR[1], HAIR[2], HAIR[3]])
    loop(cv, C, C, s * 0.83, s * 0.83, max(1.2, s * 0.10), ramp)
    ball(cv, C, C, s * 0.2, s * 0.2, GOLD, 0.1)


def _gear(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    gear(cv, C, C, s, max(7, round(s * 0.95)), seed * 0.7, ramp, 5 if s > 11 else 4, seed, 0.2, None, patina=0.42 if seed % 3 == 0 else 0)


def _can(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    tincan(cv, C, C - s * 0.8, s * 1.5, s * 1.9, [ENAMEL, VERD, GOLD, CREAM][seed % 4], seed % 3 if s > 6 else 0, seed)


def _door(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """떨어져 나온 철문. 손잡이와 경첩이 달렸다"""
    w, h = round(s * 1.3), round(s * 2)
    i, j = C - w // 2, C - h // 2
    cv.rect(i, j, w, h, ramp[3]).rect(i, j, w, 1, ramp[5]).rect(i, j, 1, h, ramp[4]).rect(i + w - 1, j, 1, h, ramp[1]).rect(i, j + h - 1, w, 1, ramp[1])
    for k in (0.10, 0.55):
        a, b = j + round(h * k), round(h * 0.36)
        cv.rect(i + 3, a, w - 6, b, ramp[2]).rect(i + 3, a, w - 6, 1, ramp[1]).rect(i + 3, a, 1, b, ramp[1]).rect(i + 3, a + b - 1, w - 6, 1, ramp[4])
    cv.rect(i + w - 3, C - 1, 2, 3, GOLD[4]).px(i + w - 2, C + 1, GOLD[2])
    cv.dots([(i + 1, j + 3), (i + 1, j + h - 4)], INK)


def _spring(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    coil(cv, C, C - s, C + s, s * 0.55, ramp if ramp is not VERD else TIN, 4)


def _key(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    windkey(cv, C, C - s * 0.3, s, GOLD, s * 1.3)


def _pipe(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """입을 벌린 굵은 관"""
    r = max(2.5, s * 0.42)
    timber(cv, (C - s, C), (C + s, C), r, ramp, seed, 0.2, grain=0.2)
    for q in (C - s, C + s * 0.3):
        cv.rect(round(q), round(C - r - 1), 3, round(2 * r + 3), ramp[2]).rect(round(q), round(C - r - 1), 3, 2, ramp[4]).rect(round(q) + 2, round(C - r), 1, round(2 * r + 1), ramp[1])


def _nut(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """큰 육각 너트"""
    pts = [(C + s * math.cos(k * math.pi / 3), C + s * math.sin(k * math.pi / 3)) for k in range(6)]
    cv.poly(pts, ramp[3]).poly([(C, C), pts[3], pts[4], pts[5]], ramp[4]).poly([(C, C), pts[0], pts[1]], ramp[2]).poly([(C, C), pts[1], pts[2]], ramp[1])
    q = round(s * 0.45)
    cv.oval(C - q, C - q, 2 * q + 1, 2 * q + 1, INK)


def _clock(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """종 둘을 인 자명종. 바늘과 눈금만 있다"""
    for q in (-1, 1):
        ball(cv, C + q * s * 0.62, C - s * 0.86, s * 0.46, s * 0.40, GOLD, 0.1)
        cv.line([(round(C + q * s * 0.5), round(C + s * 0.8)), (round(C + q * s * 0.85), round(C + s * 1.2))], ramp[1], 2)
    cv.rect(C, round(C - s * 1.3), 1, 3, ramp[3])
    ball(cv, C, C, s, s, ramp, 0.05)
    ball(cv, C, C, s * 0.76, s * 0.76, [IVORY[2], PAPER[3], IVORY[3], IVORY[3]], 0.2)
    for k in range(8):
        t = k * math.pi / 4
        cv.px(round(C + math.cos(t) * s * 0.60), round(C + math.sin(t) * s * 0.60), HAIR[1])
    cv.line([(C, C), (round(C - s * 0.3), round(C - s * 0.35))], INK).line([(C, C), (C, round(C - s * 0.5))], RED[1])


def _robot(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """장난감 로봇의 머리. 눈 하나는 꺼졌다"""
    a, w = round(s), round(s * 0.8)
    cv.rect(C - a, C - w, 2 * a + 1, 2 * w, ramp[3]).rect(C - a, C - w, 2 * a + 1, 2, ramp[5]).rect(C - a, C - w, 2, 2 * w, ramp[4]).rect(C + a - 1, C - w, 2, 2 * w, ramp[1])
    cv.rect(C - a, C + w - 1, 2 * a + 1, 1, ramp[1]).rect(C - a - 2, C - 2, 2, 4, GOLD[3]).rect(C + a + 1, C - 2, 2, 4, GOLD[1])
    cv.rect(C, C - w - 4, 1, 4, ramp[2]).rect(C - 1, C - w - 6, 3, 3, RED[2]).px(C - 1, C - w - 6, RED[3])
    q = max(2, round(s * 0.30))
    for k, c in ((-1, FIRE[4]), (1, STEEL[0])):
        i = C + k * round(s * 0.48)
        cv.oval(i - q, C - q - 1, 2 * q + 1, 2 * q + 1, INK).oval(i - q + 1, C - q, 2 * q - 1, 2 * q - 1, c)
    cv.rect(C - round(s * 0.5), C + round(s * 0.42), round(s) + 1, 2, INK)
    for i in range(C - round(s * 0.5) + 1, C + round(s * 0.5) + 1, 2):
        cv.px(i, C + round(s * 0.42), IVORY[2])


def _sheet(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """휘어진 함석판"""
    x, y = mesh(cv.w, cv.h)
    bow = np.cos((x - C) / s * 1.4) * s * 0.25
    v = y - C + bow
    m = (np.abs(x - C) <= s * 1.25) & (np.abs(v) < s * 0.42)
    lev = 3.0 + np.sin((x - C) * 2 * math.pi / 4) * 1.3 - (x - C) / s * 0.5
    lay(cv, step(ramp, np.where(v < -s * 0.42 + 1, 4.6, lev)), ramp, m)


def _bulb(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """다 쓴 큰 전구"""
    ball(cv, C, C - s * 0.2, s * 0.8, s * 0.8, [NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]], -0.05)
    cv.rect(round(C - s * 0.4), round(C + s * 0.5), round(s * 0.8) + 1, round(s * 0.7), GOLD[2]).rect(round(C - s * 0.4), round(C + s * 0.7), round(s * 0.8) + 1, 1, GOLD[4])
    cv.line([(C - 2, C + 1), (C - 1, C - 2), (C + 1, C - 1), (C + 2, C + 1)], FOX[1])


def _barrel(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """옆구리가 우그러진 드럼통"""
    turned(cv, C, [(C - s, s * 0.72), (C + s, s * 0.72)], ramp, seed, 0.05, 0.5, 0.6)
    for k in (-0.4, 0.35):
        cv.rect(round(C - s * 0.78), round(C + s * k), round(s * 1.56) + 1, 1, ramp[5]).rect(round(C - s * 0.78), round(C + s * k) + 1, round(s * 1.56) + 1, 1, ramp[1])
    q = round(s * 0.72)
    cv.oval(C - q, round(C - s) - 2, 2 * q + 1, 5, ramp[4]).oval(C - q + 1, round(C - s) - 1, 2 * q - 1, 3, ramp[1])


def _kettle(cv: Cv, s: float, ramp: list[str], seed: int) -> None:
    """주둥이가 긴 주전자"""
    cv.line([(round(C - s * 0.6), round(C + s * 0.3)), (round(C - s * 1.3), round(C - s * 0.5))], ramp[2], 4).line([(round(C - s * 0.6), round(C + s * 0.2)), (round(C - s * 1.3), round(C - s * 0.6))], ramp[4], 2)
    loop(cv, C, C - s * 0.5, s * 0.72, s * 0.72, 2, WOOD)
    turned(cv, C, [(C - s * 0.6, s * 0.3), (C - s * 0.4, s * 0.62), (C + s * 0.3, s), (C + s * 0.75, s * 0.8)], ramp, seed, 0.15, 0.2, 0.9)
    cv.rect(C - 1, round(C - s * 0.6) - 2, 3, 2, ramp[-1])


JUNK: dict[str, Callable[[Cv, float, list[str], int], None]] = {
    "pot": _pot, "pan": _pan, "wheel": _wheel, "gear": _gear, "can": _can, "door": _door, "spring": _spring, "key": _key, "pipe": _pipe, "nut": _nut,
    "clock": _clock, "robot": _robot, "sheet": _sheet, "bulb": _bulb, "barrel": _barrel, "kettle": _kettle}
# 산을 쌓을 때 뽑는 차례. 톱니와 판이 많고 장난감은 드물다
MIX = ["gear", "sheet", "pot", "wheel", "pipe", "barrel", "gear", "door", "can", "pan", "nut", "sheet", "kettle", "gear", "spring", "robot", "clock", "bulb", "pipe", "key"]
# 넓은 화면에서 배경을 뒤집어 이으면 둥근 것이 두 눈이 되어 산이 얼굴로 보인다. 양 끝에는 두지 않는다
FACED = ("robot", "clock", "bulb", "key", "wheel", "pan", "nut")


def junk(kind: str, s: float, ramp: list[str], seed: int = 0, turn: float = 0.0, line: str | None = INK) -> Cv:
    one = Cv(48, 48)
    JUNK[kind](one, s, ramp, seed)
    if turn:
        im = one.im.rotate(turn, Image.Resampling.NEAREST, center=(C, C))
        one = Cv(48, 48).paste(im, 0, 0)
    return one.outline(line) if line else one


def drop(cv: Cv, one: Cv, cx: float, cy: float) -> None:
    paste_in(cv, one, round(cx) - C, round(cy) - C)


def heap(cv: Cv, line: Callable[[float], float], x0: float, x1: float, bot: Callable[[float], float], seed: int, size: tuple[float, float],
         look: Callable[[Cv, float, float], Cv], base: str = LACQ[0], gap: float = 0.78, grow: Callable[[float], float] = lambda x: 1.0) -> None:
    """고철 더미. line은 산등성이, bot은 산자락의 높이. 위에서 아래로 쌓아 아래 것이 앞에 놓인다.
    look은 자리마다 빛깔을, grow는 크기를 고친다"""
    x, y = mesh(cv.w, cv.h)
    top, low = (np.vectorize(f)(np.arange(cv.w).astype(float))[None, :] for f in (line, bot))
    lay(cv, x * 0, [base], (x >= x0) & (x <= x1) & (y > top + size[0] * 0.5) & (y < low))
    r = rng(seed)
    j, k = 0.0, int(r.integers(len(MIX)))
    put = []
    pitch = (size[0] + size[1]) * gap
    while j < low.max():
        i = x0 + r.uniform(-0.5, 0.5) * pitch
        while i < x1 + pitch * 0.5:
            px, py = i + r.uniform(-0.2, 0.2) * pitch, j + r.uniform(-0.35, 0.35) * pitch
            edge = line(px)
            if edge - pitch * 0.35 < py < bot(px):
                put.append((py, px, r.uniform(*size) * grow(px), MIX[k % len(MIX)], int(r.integers(len(METALS))), int(r.integers(100)), r.uniform(-50, 50)))
                k += int(r.integers(1, 5))
            i += pitch
        j += pitch * 0.62
    for py, px, s, kind, m, q, turn in put:
        if min(px, cv.w - px) < 30 and kind in FACED:
            kind = "sheet" if q % 2 else "barrel"
        one = junk(kind, s, METALS[m], q, 0 if kind in ("gear", "wheel", "nut", "pan") else turn)
        drop(cv, look(one, px, py), px, py)


# ---------------------------------------------------------------- 타일

# 밝기가 같은 세 빛깔(쇠, 푸른 녹, 붉은 녹). 빛깔만 달라 몹 밑에서 어른거리지 않는다
PLATE, PATINA, STAIN = STEEL[2], TEAL[2], SKIN[1]
SEAM, SHINE = STEEL[1], STEEL[3]


SCRATCH = NIGHT[4]
# 기름의 빛깔과 그 자리. 안쪽에서 바깥쪽 순서
OIL, OIL_AT = [HAIR[0], ROSE[1], BRASS[2], HEAL[1], BLUE[2], PURPLE[1]], [0, 0.60, 0.68, 0.76, 0.84, 0.92]


def inner(var: int, seed: int, low: float) -> np.ndarray:
    """타일 안에서 끝나는 얼룩"""
    x, y = mesh(T, T)
    n = fbm(x + var * 40, y, 6, 3, seed, 2)
    d = np.minimum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y))
    return clean((n - np.clip(1 - d / 3, 0, 1) * 0.5 > low).astype(float), 2) > 0


def floor(var: int, plain: bool = False) -> Cv:
    """못 박은 철판. 이음매와 녹은 타일 안에서 끝난다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, PLATE)
    x, _ = mesh(T, T)
    r = rng(9720, var)
    # 끌린 자국과 푸른 녹. 얼룩을 타일 가운데에 모으면 넓게 깔았을 때 바둑판이 되므로 잘게 나눠 가장자리까지 흩는다
    for k, (i, j) in enumerate(spots(9721 + var, 9, 0, T - 1, 5)):
        ln = int(r.integers(2, 6))
        i = min(i, T - ln)
        if k % 3 == 0:
            cv.rect(i, j, ln, 1, PATINA).rect(i + ln // 2, j + (1 if j < T - 1 else -1), max(1, ln // 2), 1, PATINA)
        else:
            cv.rect(i, j, ln, 1, SCRATCH)
    if plain:
        return cv
    if var == 1:
        # 이음매 없이 못만 둘. 짧은 줄을 곁들이면 글자로 보인다
        for i, j in ((5, 16), (17, 4)):
            cv.rect(i, j, 2, 2, SEAM).px(i, j, SHINE)
    elif var == 3:
        # 덧댄 판의 귀퉁이. 네 변을 다 그리면 명함으로 보인다
        cv.rect(2, 20, 12, 1, SEAM).rect(14, 11, 1, 10, SEAM)
        for i, j in ((4, 17), (11, 17), (11, 12)):
            cv.px(i, j, SHINE).px(i, j + 1, SEAM)
    elif var == 4:
        lay(cv, x * 0, [PATINA], inner(var, 9710, 0.61))
    elif var == 5:
        # 붉은 녹 두 점
        cv.rect(4, 5, 4, 1, STAIN).rect(3, 6, 4, 1, STAIN).rect(5, 7, 1, 1, STAIN).rect(17, 16, 3, 1, STAIN).rect(18, 17, 3, 1, STAIN)
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 2, plain=True)
    x, y = mesh(T, T)
    if var == 0:
        # 기름 웅덩이. 무지갯빛 테는 바깥이 어두워야 빛나는 구멍으로 보이지 않는다
        d = np.minimum(np.hypot((x - 10) / 8.6, (y - 13) / 5.4), np.hypot((x - 16) / 6, (y - 9.5) / 4.6))
        d = d + (fbm(x, y, 6, 5, 9740, 2) - 0.5) * 0.30
        lay(cv, np.interp(d - (x - y - 1) * 0.012, OIL_AT, range(len(OIL_AT))), OIL, d < 1)
        cv.rect(6, 11, 4, 1, STEEL[4]).rect(5, 12, 2, 1, STEEL[3]).rect(14, 8, 3, 1, STEEL[3])
        return cv
    one = Cv(T, T)
    # 이가 크고 성겨야 1배에서 톱니로 읽힌다
    # 놋빛으로 반짝이면 줍는 물건으로 보이므로 녹슨 빛깔로 둔다
    d, a = np.hypot(x - 13.5, y - 11.5), np.arctan2(y - 11.5, x - 13.5)
    tooth = np.abs(((a * 8 / (2 * math.pi) + 0.5) % 1) - 0.5) < 0.24
    m = (d < 5.2) | (tooth & (d < 7.6))
    u = -(x - 13.5) * 0.6 - (y - 11.5) * 0.8
    lay(one, np.where(d < 3.4, 0, np.where(u > 0, 2, 1)), [LACQ[2], LACQ[3], LACQ[4]], m)
    one.rect(12, 10, 4, 4, INK).rect(12, 10, 4, 1, LACQ[1])
    # 누워 있는 톱니의 두께
    face = alpha(one)
    lay(cv, x * 0, [SEAM], np.roll(face, 4, 0))
    lay(cv, x * 0, [INK], np.roll(face, 3, 0) | np.roll(face, 1, 1) | np.roll(face, -1, 1) | np.roll(face, -1, 0))
    lay(cv, x * 0, [LACQ[1]], np.roll(face, 2, 0) | np.roll(face, 1, 0))
    return cv.paste(one, 0, 0)


def wall_top(var: int) -> Cv:
    """녹슨 함석지붕. 붉은 녹과 푸른 녹이 번진 위에 골의 자국이 끊겨 남았다. 지도의 절반을 덮으므로 밝기를 붙여 둔다"""
    cv = Cv(T, T)
    # 얼룩이 크면 24px마다 어두운 가로띠가 선다
    n = tile_noise(8, 9750, var)
    lay(cv, clean((n > 0.46) + 0.0), [HAIR[0], LACQ[0]])
    r = rng(9753, var)
    for k, (i, j) in enumerate(spots(9754 + var, 38, 0, T, 2.8)):
        ln = int(r.integers(2, 6))
        rusty = cv.im.getpixel((i, j))[:3] == rgba(LACQ[0])[:3]
        c = (WATER[0], INK, HAIR[0] if rusty else LACQ[0], WATER[0], LACQ[0], INK, LACQ[1] if rusty else HAIR[1])[k % 7]
        cv.rect(i, j, 1, 2 if k % 7 == 6 else ln, c)
    return cv


# 타일 끝에 걸치는 조각은 모든 변종이 같다. 24px마다 되풀이되므로 어둡게 눌러 둔다
SHARED = [("barrel", 6, RUST, 3, 0, 0, 12), ("sheet", 5, VERD, 4, 14, 1, 23), ("gear", 6.5, RUST, 2, 0, 0, 34), ("pipe", 6, IRON, 5, 82, -1, 42)]
# 변종마다 다른 조각 (종류, 크기, 빛깔, 씨, 기울기, x, y, 밝기)
STACKS = [
    [("spring", 5, TIN, 1, 20, 19, 10, 0.8), ("sheet", 7, RUST, 2, -12, 8, 21, 0.9), ("pot", 8, VERD, 3, 0, 10, 14, 1), ("can", 3.6, TIN, 0, 80, 20, 20, 1),
     ("door", 9, TIN, 4, 0, 9, 35, 0.9), ("nut", 3.5, TIN, 5, 0, 19, 29, 1), ("gear", 6.5, COPPER, 7, 0, 18, 40, 1)],
    [("wheel", 10.5, TIN, 2, 0, 12, 34, 1), ("can", 4, TIN, 1, -76, 6, 43, 1), ("nut", 3, GOLD, 5, 0, 19, 43, 1)],
    [("pipe", 8, COPPER, 1, 62, 4, 14, 0.85), ("sheet", 7, VERD, 2, 14, 15, 23, 0.9), ("clock", 6.4, ENAMEL, 3, 0, 13, 14, 0.9), ("nut", 3, TIN, 5, 0, 4, 21, 1),
     ("robot", 6.5, TIN, 1, 8, 9, 34, 1), ("key", 5, GOLD, 3, -30, 19, 36, 1), ("kettle", 5, COPPER, 4, 0, 14, 42, 1)],
]


def wall_column(var: int) -> tuple[Cv, Cv]:
    h = T * 2
    big = Cv(T * 3, h)
    big.rect(0, 0, T * 3, h, HAIR[0])
    for kind, s, ramp, seed, turn, px, py in SHARED:
        for i in (T, 2 * T):
            drop(big, wash(junk(kind, s, ramp, seed, turn), 0.62, LACQ[0]), i + px, py)
    x, y = mesh(T * 3, h)
    if var == 1:
        # 고철 틈으로 새는 불빛. 안에서 누가 땜질을 하고 있다
        # 기대 세운 철문 두 짝 사이로 샌다. 곧은 문짝이 있어야 둥근 불빛이 과일이나 냄비로 보이지 않는다
        lit = np.hypot((x - T - 12) * 1.2, (y - 19) * 0.55)
        lay(big, np.interp(lit, [0, 3, 5, 7, 9], [4.4, 3.4, 2.4, 1.4, 0.4]), [LACQ[2], FIRE[1], FIRE[2], FIRE[3], FIRE[4]], (np.abs(x - T - 12) < 8) & (y > 5) & (y < 25))
        for pts, inside, ramp in (([(1, 7), (10, 5), (8, 25), (1, 25)], [(10, 5), (8, 25)], COPPER), ([(15, 5), (22, 8), (22, 25), (17, 25)], [(15, 5), (17, 25)], VERD)):
            one = Cv(T * 3, h)
            one.poly([(T + i, j) for i, j in pts], ramp[2]).line([(T + i, j) for i, j in pts[:2]], ramp[4])
            i = pts[0][0] + (2 if ramp is COPPER else 4)
            one.rect(T + i, 11, 3, 4, ramp[1]).rect(T + i, 14, 3, 1, ramp[4]).rect(T + i, 18, 3, 4, ramp[1]).rect(T + i, 21, 3, 1, ramp[4])
            over(big, one)
            # 불빛을 받은 문의 모서리
            big.line([(T + i, j) for i, j in inside], FIRE[2])
        # 틈으로 보이는 작은 톱니의 그림자
        gear(big, T + 12.5, 23, 4.2, 7, 0.2, [INK] * 6, 0, 1, 0, None, [INK] * 2)
    for kind, s, ramp, seed, turn, px, py, lit in STACKS[var]:
        one = junk(kind, s, ramp, seed, turn)
        drop(big, one if lit == 1 else wash(one, lit, LACQ[0]), T + px, py)
    # 타일 끝의 조각은 맨 앞에 한 번 더 얹어 이웃과 이어지게 한다
    for kind, s, ramp, seed, turn, px, py in SHARED[2:]:
        for i in (T, 2 * T):
            drop(big, wash(junk(kind, s, ramp, seed, turn), 0.72, LACQ[0]), i + px, py)
    # 함석 처마. 골의 끝이 물결친다
    big.rect(0, 0, T * 3, 3, LACQ[2])
    for i in range(T * 3):
        k = i % 4
        big.px(i, 0, (LACQ[4], LACQ[3], LACQ[2], LACQ[1])[k]).px(i, 1, (LACQ[4], LACQ[3], LACQ[2], LACQ[0])[k]).px(i, 2, (SKIN[1], LACQ[2], LACQ[1], INK)[k])
        big.px(i, 3, (LACQ[2], LACQ[1], INK, INK)[k]).px(i, 4, INK)
    # 벽 밑에 납작하게 깔린 판과 부스러기
    big.rect(0, 45, T * 3, 1, INK).rect(0, 46, T * 3, 1, LACQ[2]).rect(0, 47, T * 3, 1, INK)
    for q in range(3):
        for i, ln, c in ((2, 6, LACQ[4]), (11, 4, TEAL[2]), (17, 5, SKIN[1])):
            big.rect(q * T + i, 46, ln, 1, c)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(big.im.crop((T, 0, 2 * T, T)), 0, 0)
    dn.paste(big.im.crop((T, T, 2 * T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def gears(k: int) -> Cv:
    """맞물려 도는 톱니 둘. 두 장은 이 반 칸만큼 돌아간 모습이다"""
    w, h = 46, 46
    cv = Cv(w, h)
    # 뒤에 세운 쇠기둥
    one = Cv(w, h)
    timber(one, (33, 43), (33, 30), 2.4, IRON, 9800, 0.3, grain=0.2)
    timber(one, (17, 43), (17, 18), 2.8, IRON, 9801, 0.5, grain=0.2)
    over(cv, one)
    gear(cv, 35, 31, 9.6, 8, -k * math.pi / 8 + 0.42, VERD, 4, 9802, 0.5)
    gear(cv, 17, 17.5, 16, 14, k * math.pi / 14, COPPER, 5, 9803, 0.4, patina=0.30)
    # 받침. 못 두 개
    one = Cv(w, h)
    one.poly([(6, 40), (41, 40), (43, 44), (4, 44)], IRON[3]).rect(6, 40, 36, 1, IRON[5]).rect(4, 43, 40, 1, IRON[2])
    one.dots([(9, 42), (38, 42), (24, 42)], IRON[5])
    over(cv, one)
    # 이가 물린 자리에서 튀는 불똥
    if k:
        cv.dots([(29, 22), (31, 19), (28, 25)], FIRE[4]).dots([(32, 21), (30, 17)], FIRE[2])
    return ink(cv)


def cans() -> Cv:
    """깡통으로 쌓은 탑. 맨 위는 따다 만 뚜껑이 귀처럼 섰다"""
    w, h = 38, 46
    cv = Cv(w, h)
    for cx, top, lab, mark in ((8, 31, ENAMEL, 1), (19, 31.5, VERD, 2), (30, 31, GOLD, 3)):
        tincan(cv, cx, top, 11, 12, lab, mark, 1)
    for cx, top, lab, mark in ((13.5, 18, GOLD, 3), (25, 18.5, ENAMEL, 2)):
        tincan(cv, cx, top, 11, 12, lab, mark, 2)
    tincan(cv, 18, 6.5, 11, 11.5, [BLUE[0], BLUE[1], BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 1, 3)
    # 톱니 테가 난 뚜껑
    one = Cv(w, h)
    one.poly([(20, 6), (22, 1), (28, 2), (29, 7), (24, 9)], TIN[4]).line([(22, 2), (27, 3)], TIN[5]).line([(24, 8), (28, 7)], TIN[2]).line([(23, 5), (26, 5)], TIN[3])
    over(cv, one)
    return ink(cv)


def crane() -> Cv:
    """자석을 매단 작은 기중기. 원판 자석에 못과 숟가락이 달라붙었다"""
    w, h = 56, 62
    cv = Cv(w, h)
    # 비스듬한 팔. 두 줄의 쇠와 그 사이의 엇댄 살
    one = Cv(w, h)
    a, b = (38, 42), (13, 6)
    for q in range(9):
        t = q / 8
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        wd = 6 - 3.4 * t
        one.line([(round(px + wd), round(py - 1)), (round(px - (4.6 if q % 2 else 1.5)), round(py - 4 + q % 2 * 4))], GOLD[1])
    one.line([(43, 41), (14, 4)], GOLD[3], 2).line([(33, 44), (10, 7)], GOLD[2], 2).line([(33, 43), (10, 6)], GOLD[4]).line([(43, 40), (14, 3)], GOLD[4])
    over(cv, one)
    # 뒤로 당기는 줄
    cv.line([(13, 4), (50, 30)], INK).line([(13, 3), (50, 29)], IRON[5])
    # 도르래
    ball(cv, 11.5, 6, 4.4, 4.4, TIN, 0.1)
    loop(cv, 11.5, 6, 4.4, 4.4, 1.2, IRON)
    cv.rect(11, 5, 2, 2, INK)
    cv.rect(9, 9, 1, 17, IRON[4]).rect(13, 9, 1, 17, IRON[2])
    # 원판 자석
    one = Cv(w, h)
    one.poly([(9, 25), (13, 25), (15, 28), (7, 28)], IRON[4])
    turned(one, 11.5, [(28, 7), (29, 9), (34, 9.4), (35, 8)], ENAMEL, 9811, 0.3, 0.2, 0.8)
    one.rect(3, 34, 17, 2, TIN[3]).rect(3, 34, 8, 1, TIN[5])
    over(cv, one)
    # 달라붙은 쇠붙이
    one = Cv(w, h)
    one.line([(5, 36), (4, 43)], TIN[4]).rect(3, 43, 3, 4, TIN[4]).px(3, 43, WHITE)
    one.line([(10, 36), (11, 42)], TIN[3]).rect(9, 36, 3, 1, TIN[5])
    one.poly([(14, 36), (19, 36), (20, 39), (17, 41), (13, 39)], GOLD[3]).px(16, 38, INK).px(17, 38, INK).px(15, 37, GOLD[5])
    over(cv, one)
    # 몸통. 유리창 너머 운전석이 비었다
    one = Cv(w, h)
    one.poly([(29, 34), (40, 34), (40, 28), (51, 28), (52, 50), (28, 50)], COPPER[3]).rect(40, 28, 11, 1, COPPER[6]).line([(29, 34), (40, 34)], COPPER[6])
    one.rect(29, 35, 2, 15, COPPER[4]).rect(50, 30, 2, 20, COPPER[1]).rect(29, 48, 23, 2, COPPER[1])
    one.rect(42, 31, 7, 7, INK).rect(43, 32, 5, 5, WATER[3]).line([(43, 35), (46, 32)], WATER[4])
    for i in (33, 37, 41, 45):
        one.px(i, 45, COPPER[6]).px(i + 1, 46, COPPER[1])
    one.rect(32, 38, 7, 4, VERD[2]).rect(32, 38, 7, 1, VERD[4])
    over(cv, one)
    # 무한궤도
    one = Cv(w, h)
    one.oval(24, 49, 11, 11, IRON[2]).oval(44, 49, 11, 11, IRON[2]).rect(29, 49, 21, 11, IRON[2]).rect(28, 49, 22, 1, IRON[4])
    for i in range(27, 53, 4):
        one.rect(i, 49, 2, 2, IRON[4]).rect(i, 58, 2, 2, IRON[3])
    for i in (29.5, 39.5, 49.5):
        ball(one, i, 54.5, 3.6, 3.6, TIN, 0)
        one.px(round(i), 54, INK)
    over(cv, one)
    return ink(cv)


def cart() -> Cv:
    """연장을 실은 손수레"""
    w, h = 48, 36
    cv = Cv(w, h)
    # 꽂아 둔 연장: 망치, 스패너, 톱
    one = Cv(w, h)
    timber(one, (15, 21), (11, 6), 1.2, WOOD, 9820, 0.5)
    one.poly([(6, 3), (15, 2), (16, 7), (7, 8)], TIN[3]).line([(6, 3), (15, 2)], TIN[5]).line([(7, 8), (16, 7)], TIN[1])
    over(cv, one)
    one = Cv(w, h)
    one.line([(22, 21), (24, 8)], TIN[3], 3).line([(21, 20), (23, 8)], TIN[5])
    loop(one, 24.5, 5, 4.2, 4.2, 2.2, TIN)
    one.rect(24, 0, 3, 5, None)
    over(cv, one)
    one = Cv(w, h)
    one.poly([(29, 20), (33, 5), (39, 7), (35, 20)], TIN[4]).line([(29, 20), (33, 5)], TIN[5])
    for j in range(8, 20, 2):
        one.px(round(39 - (j - 7) * 0.31), j, None)
    one.poly([(32, 1), (41, 3), (40, 8), (32, 6)], ENAMEL[3]).line([(32, 1), (41, 3)], ENAMEL[4]).rect(35, 3, 3, 2, INK)
    over(cv, one)
    # 상자. 벌어진 앞판
    one = Cv(w, h)
    one.poly([(4, 15), (40, 15), (36, 27), (10, 27)], VERD[2]).poly([(4, 15), (40, 15), (39, 18), (5, 18)], VERD[4]).line([(4, 15), (40, 15)], VERD[5]).line([(10, 27), (36, 27)], VERD[1])
    one.line([(7, 20), (10, 26)], VERD[4]).poly([(18, 20), (27, 19), (29, 24), (20, 25)], RUST[3]).line([(18, 20), (27, 19)], RUST[5])
    one.dots([(8, 17), (22, 17), (36, 17)], TIN[5]).dots([(20, 21), (26, 23)], TIN[4])
    over(cv, one)
    # 손잡이와 받침 다리
    one = Cv(w, h)
    timber(one, (34, 22), (46, 14), 1.4, WOOD, 9821, 0.6)
    one.rect(43, 13, 4, 3, HAIR[1]).rect(43, 13, 3, 1, HAIR[3])
    timber(one, (33, 26), (35, 34), 1.4, IRON, 9822, 0.8, grain=0.2)
    over(cv, one)
    # 바퀴
    drop(cv, junk("wheel", 8, TIN, 3), 14, 26)
    return ink(cv)


def lamp(k: int) -> Cv:
    """갓을 씌운 백열등"""
    w, h = 22, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 눕힌 톱니를 받침으로 썼다. 옆면에 이가 보인다
    one = Cv(w, h)
    one.oval(2, 37, 18, 7, COPPER[1])
    for i, c in ((2, 4), (6, 5), (10, 4), (14, 3), (18, 2)):
        one.rect(i, 40 + (3 if 4 < i < 16 else 1), 2, 2, COPPER[c])
    one.oval(2, 35, 18, 7, COPPER[4]).oval(4, 36, 14, 5, COPPER[3]).line([(5, 36), (12, 35)], COPPER[6]).rect(3, 38, 2, 1, COPPER[5])
    over(cv, one)
    one = Cv(w, h)
    one.rect(10, 13, 3, 26, IRON[3]).rect(10, 13, 1, 26, IRON[5]).rect(12, 13, 1, 26, IRON[2]).rect(9, 27, 5, 3, GOLD[3]).rect(9, 27, 5, 1, GOLD[5]).rect(9, 29, 5, 1, GOLD[1])
    over(cv, one)
    # 기둥을 감고 내려가는 전선
    cv.dots([(9, 32), (10, 33), (11, 34), (12, 35), (13, 36), (13, 24), (12, 25), (9, 21), (10, 22)], RED[2])
    # 전구. 어두운 장에서도 필라멘트는 남는다
    one = Cv(w, h)
    hot = [FOX[2], FIRE[3], FIRE[4], WHITE] if k == 0 else [FOX[1], FOX[2], FIRE[3], FIRE[4]]
    d = np.hypot((x - 11) / 5.4, (y - 15) / 5.8)
    lay(one, 3.7 - d * 2.9, hot, d < 1)
    one.dots([(9, 16), (10, 14), (11, 16), (12, 14), (13, 16)], FIRE[2] if k == 0 else FIRE[4])
    over(cv, one)
    # 법랑 갓
    one = Cv(w, h)
    turned(one, 11, [(3, 2), (5, 3.4), (8, 6.6), (10, 9.4), (11, 9.6)], VERD, 9831, 0.5, 0.1, 1.0)
    one.rect(2, 11, 18, 1, IVORY[3] if k == 0 else IVORY[1]).rect(9, 1, 5, 3, GOLD[3]).rect(9, 1, 2, 3, GOLD[5])
    over(cv, one)
    cv = ink(cv)
    if k == 0:
        cv.dots([(3, 15), (2, 19), (19, 15), (20, 19)], FIRE[4])
    return cv


def puff(cv: Cv, cx: float, cy: float, r: float, ramp: list[str] | None = None, seed: int = 0) -> None:
    """몽글몽글한 김 한 덩이"""
    q = rng(seed, 3)
    ramp = ramp or [STEEL[3], STEEL[4], WHITE, WHITE]
    for k in range(5):
        t = k * 2 * math.pi / 5 + q.uniform(-0.3, 0.3)
        ball(cv, cx + math.cos(t) * r * 0.55, cy + math.sin(t) * r * 0.42, r * q.uniform(0.5, 0.68), r * q.uniform(0.46, 0.62), ramp, 0.04)
    ball(cv, cx - r * 0.08, cy - r * 0.08, r * 0.72, r * 0.62, ramp, 0.12)


def boiler(k: int) -> Cv:
    """김을 뿜는 가마. 화구의 불과 눈금판의 바늘, 김이 두 장에서 다르다"""
    w, h = 44, 54
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 굴뚝
    one = Cv(w, h)
    timber(one, (31, 26), (31, 11), 3, IRON, 9840, 0.6, grain=0.2)
    one.rect(27, 10, 9, 3, IRON[3]).rect(27, 10, 9, 1, IRON[5])
    over(cv, one)
    # 몸통
    one = Cv(w, h)
    turned(one, 19, [(18, 5), (20, 10), (24, 14.5), (32, 16.5), (42, 16), (48, 13.5)], COPPER, 9841, 0.35, 0.5, 0.9)
    m = alpha(one)
    n = fbm(x, y, 5, 5, 9842, 2)
    lay(one, 4.0 - (x - 19) / 16.5 * 2.2, VERD, m & (clean((n < 0.36) + 0.0) > 0) & (y > 24))
    for j in (24, 43):
        half = np.interp(j, [18, 20, 24, 32, 42, 48], [5, 10, 14.5, 16.5, 16, 13.5])
        lay(one, step(GOLD, 4.2 - (x - 19) / 16.5 * 2.2), GOLD, (np.abs(y - j - 0.5) < 1.1) & (np.abs(x - 19) <= half + 0.6))
    over(cv, one)
    for i in (8, 14, 20, 26):
        cv.px(i, 43, GOLD[5])
    # 뚜껑과 마개
    one = Cv(w, h)
    one.rect(13, 16, 13, 3, GOLD[3]).rect(13, 16, 13, 1, GOLD[5]).rect(13, 18, 13, 1, GOLD[1]).rect(17, 13, 5, 3, ENAMEL[3]).rect(17, 13, 3, 1, ENAMEL[5])
    over(cv, one)
    # 눈금판
    one = Cv(w, h)
    ball(one, 27, 31, 5, 5, GOLD, 0.05)
    ball(one, 27, 31, 3.6, 3.6, [IVORY[2], IVORY[3], IVORY[3]], 0.1)
    one.line([(27, 31), (25, 29) if k == 0 else (29, 29)], RED[2]).px(27, 31, INK)
    over(cv, one)
    # 화구
    one = Cv(w, h)
    one.rect(6, 30, 14, 11, IRON[2]).rect(6, 30, 14, 1, IRON[4]).rect(8, 32, 10, 7, FIRE[1]).rect(8, 36, 10, 3, FIRE[2])
    tips = (3, 5, 2, 4, 6, 3, 5, 4, 2, 4) if k == 0 else (5, 3, 4, 6, 3, 5, 2, 4, 5, 3)
    for i, t in enumerate(tips):
        one.rect(8 + i, 39 - t, 1, t, FIRE[3]).rect(8 + i, 39 - max(1, t - 3), 1, max(1, t - 3), FIRE[4])
    for i in (10, 13, 16):
        one.rect(i, 32, 1, 7, HAIR[0])
    over(cv, one)
    # 다리
    one = Cv(w, h)
    for i in (6, 26):
        one.poly([(i, 47), (i + 6, 47), (i + 5, 52), (i + 1, 52)], IRON[3]).rect(i + 1, 47, 1, 5, IRON[5])
    over(cv, one)
    cv = put_down(cv, 10)
    # 김. 덩이가 떨어져 있어야 오르는 것으로 보인다. 붙이면 요리사 모자가 된다
    for i, (px, py, r) in enumerate((((30, 16, 2.6), (33, 10, 3.6), (27, 5, 4.4)), ((32, 14.5, 3.2), (29, 7, 4.2), (35, 3.6, 2.6)))[k]):
        one = Cv(w, h + 10)
        puff(one, px, py, r, seed=9845 + i)
        over(cv, one)
    return ink(cv)


def put_down(cv: Cv, by: int) -> Cv:
    """위에 빈 자리를 늘린다"""
    return Cv(cv.w, cv.h + by).paste(cv, 0, by)


SEAT = (160, 148)


def blueprint(cv: Cv, pts: list[tuple[int, int]], cx: float, cy: float, r: float, teeth: int, turn: float, sun: bool = False) -> None:
    """모눈종이에 연필로만 그려 둔 톱니. pts는 종이의 네 귀, 나머지는 톱니의 자리"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    one.poly(pts, SHEET)
    m = alpha(one)
    lay(one, x * 0, [STEEL[4]], m & ((x % 6 == 0) | (y % 6 == 0)))
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx) - turn
    deep = r * 0.17
    b = r - deep
    f = np.abs(((a * teeth / (2 * math.pi)) % 1) - 0.5)
    body = (d <= b) | ((f < 0.29 - np.clip((d - b) / deep, 0, 1) * 0.08) & (d <= r))
    line = body & ~(np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1))
    lay(one, x * 0, [PENCIL], m & line)
    # 다 그은 뒤 남은 어림 선
    dash = (a * 30 / math.pi) % 1 < 0.6
    lay(one, x * 0, [STEEL[2]], m & dash & ((np.abs(d - b * 0.78) < 0.5) | (np.abs(d - r - 3) < 0.5)))
    lay(one, x * 0, [STEEL[2]], m & (np.abs(d - b * 0.30) < 0.5))
    # 테의 반만 빗금으로 칠했다
    lay(one, x * 0, [STEEL[3]], m & (d < b - 1) & (d > b * 0.80) & ((x + y) % 3 == 0) & (dx < r * 0.62))
    over(cv, one)


def tape(cv: Cv, x: int, y: int, turn: int = 1) -> None:
    """종이를 붙인 테이프"""
    one = Cv(cv.w, cv.h)
    one.line([(x, y + 4 * turn), (x + 9, y)], PAPER[2], 4).line([(x, y + 4 * turn - 1), (x + 9, y - 1)], PAPER[3])
    cv.paste(one, 0, 0)


def seat() -> Cv:
    """기계 호랑이의 진열대. 뒤의 큰 톱니는 부품이 모자라 한 조각을 모눈종이 그림으로 때웠다.
    왕이 가운데를 가리므로 볼거리는 위쪽 반원과 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx, cy, r = 80, 66, 60
    # 뒤에서 받치는 쇠기둥
    for a, b, s in ((22, 34, 1), (138, 126, 2)):
        one = Cv(w, h)
        timber(one, (a, 126), (b, 12), 4, IRON, 9850 + s, 0.4, grain=0.3)
        over(cv, one)
    one = Cv(w, h)
    turn = 0.06
    gear(one, cx, cy, r, 20, turn, COPPER, 6, 9855, 0.35, None, patina=0.33)
    # 굴대에 겹쳐 물린 놋톱니
    gear(one, cx, cy, 21, 14, 0.1, GOLD, 0, 9857, 0.5, INK, COPPER)
    # 모자란 한 조각
    ang = np.arctan2(y - cy, x - cx)
    lost = (ang > -1.197) & (ang < -0.254) & (np.hypot(x - cx, y - cy) > 27)
    one = cut(one, lost)
    # 테에 박은 못
    for k in range(20):
        t = turn + k * math.pi / 10
        if not (-1.2 < (t + math.pi) % (2 * math.pi) - math.pi < -0.24):
            i, j = round(cx + math.cos(t) * r * 0.735), round(cy + math.sin(t) * r * 0.735)
            one.rect(i, j, 3, 3, COPPER[1]).rect(i, j, 2, 2, GOLD[4]).px(i, j, GOLD[5])
    # 뒤가 비치지 않게 막은 어두운 판
    back = Cv(w, h)
    lay(back, (fbm(x, y, 9, 9, 9856, 2) > 0.5) + 0.0, [HAIR[0], LACQ[0]], np.hypot(x - cx, y - cy) < r * 0.70)
    cv.paste(cut(back, lost), 0, 0)
    blueprint(cv, [(96, 6), (143, 2), (150, 48), (101, 52)], cx, cy, r, 20, turn)
    over(cv, one)
    tape(cv, 92, 8, -1)
    tape(cv, 138, 3)
    tape(cv, 142, 46, -1)
    # 몽당연필
    one = Cv(w, h)
    one.line([(128, 44), (140, 34)], FIRE[3], 3).line([(128, 43), (139, 33)], FIRE[4]).line([(125, 46), (128, 44)], PAPER[2], 2).px(124, 47, INK).line([(140, 33), (142, 32)], ROSE[1], 3)
    over(cv, one)
    # 왼쪽 위의 도르래와 추. 태엽을 감는 줄이다
    one = Cv(w, h)
    timber(one, (2, 12), (52, 8), 3, IRON, 9860, 0.5, grain=0.2)
    over(cv, one)
    gear(cv, 13, 16, 9.5, 10, 0.2, VERD, 4, 9861, 0.6)
    one = Cv(w, h)
    for j in range(22, 84, 4):
        one.rect(4, j, 2, 3, GOLD[4 if j % 8 else 3]).px(5, j + 3, GOLD[1])
        if j < 62:
            one.rect(21, j, 2, 3, GOLD[4 if j % 8 else 3]).px(22, j + 3, GOLD[1])
    over(cv, one)
    one = Cv(w, h)
    turned(one, 5.5, [(84, 1.5), (87, 4), (100, 4.4), (103, 2)], GOLD, 9862, 0.3, 0.2, 0.8)
    turned(one, 22, [(62, 1.5), (65, 4), (78, 4.4), (81, 2)], ENAMEL, 9863, 0.3, 0.2, 0.8)
    over(cv, one)
    # 오른쪽에 매단 갓등
    one = Cv(w, h)
    timber(one, (126, 58), (152, 58), 1.6, IRON, 9864, 0.6, grain=0.2)
    one.rect(149, 59, 2, 7, IRON[4])
    d = np.hypot((x - 149.5) / 5, (y - 76) / 5.4)
    lay(one, 3.7 - d * 2.9, [FOX[2], FIRE[3], FIRE[4], WHITE], d < 1)
    turned(one, 149.5, [(65, 2), (68, 5), (72, 8.4), (74, 8.8)], ENAMEL, 9865, 0.5, 0.1, 1.0)
    over(cv, one)
    # 진열대. 두 단의 둥근 받침
    podium(cv, 80, 118, 74, 12, 14, VERD, 9870)
    podium(cv, 80, 112, 62, 9.5, 8, GOLD, 9871)
    # 스물여섯 해 서 있던 발자국 네 자리는 반질반질하다
    for px, py in ((46, 110), (66, 114), (98, 110), (118, 114)):
        cv.oval(px - 6, py - 2, 13, 5, GOLD[5]).oval(px - 4, py - 1, 9, 3, GOLD[3])
    # 받침을 두른 작은 전구. 하나 건너 꺼졌다
    for k in range(-5, 6):
        t = k * 0.27
        px, py = round(80 + math.sin(t) * 73), round(126 + math.cos(t) * 11)
        lit = k % 3 != 1
        cv.oval(px - 3, py - 3, 7, 7, INK).oval(px - 2, py - 2, 5, 5, FIRE[3] if lit else STEEL[1]).rect(px - 1, py - 2, 2, 2, WHITE if lit else STEEL[3])
    # 끝내 오지 않은 부품을 기다리는 빈 상자와 흩어진 못
    one = Cv(w, h)
    one.poly([(3, 128), (26, 128), (26, 145), (3, 145)], WOOD[3]).rect(3, 128, 24, 2, WOOD[5]).rect(3, 136, 24, 1, WOOD[1]).rect(3, 144, 24, 1, WOOD[1]).rect(6, 128, 3, 18, WOOD[4]).rect(21, 128, 3, 18, WOOD[2])
    one.poly([(3, 128), (7, 123), (30, 123), (26, 128)], INK).line([(7, 123), (30, 123)], WOOD[4]).line([(30, 123), (26, 128)], WOOD[2])
    over(cv, one)
    drop(cv, junk("gear", 7, TIN, 1), 149, 138)
    drop(cv, junk("spring", 6, TIN, 1, 70), 136, 142)
    return ink(cv)


def podium(cv: Cv, cx: float, top: float, rx: float, ry: float, ht: float, ramp: list[str], seed: int) -> None:
    """둥근 단. 윗면은 타원이고 옆면에 이음매와 못이 있다"""
    x, y = mesh(cv.w, cv.h)
    s = np.clip((x - cx) / rx, -1, 1)
    arc = np.sqrt(1 - s * s) * ry
    one = Cv(cv.w, cv.h)
    side = (np.abs(x - cx) <= rx) & (y >= top) & (y <= top + ht + arc)
    v = y - top - arc
    n = fbm(x, y, 6, 4, seed, 2) - 0.5
    lev = 2.6 - s * 1.5 + 1.3 * np.exp(-(((s + 0.5) / 0.2) ** 2)) + n * 1.0
    th = np.arcsin(s) / math.pi * 12
    lev = np.where(np.abs(th - np.round(th)) * math.pi / 12 * rx * np.sqrt(1 - s * s) < 0.5, lev - 1.4, lev)
    lev = np.where(v < 2, lev + 1.2, np.where(v > ht - 2, lev - 1.2, lev))
    lay(one, clean(step(ramp, lev)), ramp, side)
    face = np.hypot((x - cx) / rx, (y - top) / ry) <= 1
    k = fbm(x, y, 16, 2.4, seed + 1, 2) - 0.5
    lay(one, clean(step(ramp, 3.7 - s * 0.6 + k * 1.6)), ramp, face)
    lay(one, x * 0, [ramp[5]], face & ~np.roll(face, -1, 0) & (s < 0.6))
    over(cv, one)


def props() -> dict[str, Cv]:
    out = {"gears0": gears(0), "gears1": gears(1), "cans": cans(), "crane": crane(), "cart": cart(), "lamp0": lamp(0), "lamp1": lamp(1),
           "boiler0": boiler(0), "boiler1": boiler(1), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

MID = 240
SUN = (240, 50, 43)


def sky(cv: Cv) -> None:
    """아침 하늘. 위는 푸른 녹빛, 해 둘레는 살굿빛"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - SUN[0]) / 1.9, y - SUN[1] - 8)
    n = fbm(x, y * 3, 60, 14, 9880, 3) - 0.5
    lev = 6.4 - d / 27 + n * 1.3
    ramp = [WATER[2], WATER[3], TEAL[3], WATER[4], PAPER[3], FOX[3], FOX[3]]
    lay(cv, clean(np.clip(np.floor(lev), 1, 6), 2), ramp, y < HORIZON + 8)


def sun(cv: Cv) -> None:
    """톱니를 닮은 아침 해"""
    x, y = mesh(BW, BH)
    cx, cy, r = SUN
    d, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    # 빛살은 톱니의 이에서 뻗는다
    f = np.abs(((a * 16 / (2 * math.pi)) % 1) - 0.5)
    lay(cv, x * 0, [GLOW], (d > r + 4) & (d < r + 13 + (np.round(a * 16 / math.pi) % 2) * 7) & (f < 0.11) & (y > 3))
    gear(cv, cx, cy, r, 16, 0.0, [FIRE[1], FIRE[2], FIRE[2], FIRE[3], FIRE[4], WHITE], 0, 1, 0.9, FIRE[1], [FIRE[3], FIRE[4], WHITE])
    lay(cv, 3.4 - d / 14, [FIRE[3], FIRE[4], FIRE[4], WHITE], d < r * 0.62)


def smoke(cv: Cv, x0: float, y0: float, lean: float, n: int, seed: int, big: float) -> None:
    """굴뚝에서 오르는 김. 오를수록 커지고 옅어진다"""
    q = rng(seed)
    for k in range(n - 1, -1, -1):
        t = k / max(1, n - 1)
        r = 3 + big * t
        px, py = x0 + lean * t ** 1.3 + q.uniform(-1, 1), y0 - 4 - t * 34 + q.uniform(-1, 1)
        if py - r < 4:
            continue
        one = Cv(60, 60)
        puff(one, 30, 30, r, [IVORY[2], IVORY[3], WHITE, WHITE] if t < 0.4 else [IVORY[3], WHITE, WHITE] if t < 0.75 else [GLOW, GLOW, IVORY[3], WHITE], seed + k)
        paste_in(cv, one, round(px) - 30, round(py) - 30)


def chimney(cv: Cv, x: int, top: int, bot: int, ramp: list[str], wd: float = 4) -> None:
    one = Cv(BW, BH)
    timber(one, (x, bot), (x, top), wd, ramp, 9890 + x, 0.4, grain=0.3)
    w = round(wd)
    one.rect(x - w - 1, top, 2 * w + 3, 3, ramp[3]).rect(x - w - 1, top, 2 * w + 3, 1, ramp[5])
    for j in range(top + 9, bot, 11):
        one.rect(x - w, j, 2 * w + 1, 2, ramp[1])
    over(cv, one)


# 산등성이
def far_line(x: float) -> float:
    return 80 - 24 * math.exp(-(((x - 118) / 46) ** 2)) - 22 * math.exp(-(((x - 366) / 50) ** 2)) - 6 * math.sin(x / 21) - 3 * math.sin(x / 9)


def mid_line(x: float) -> float:
    q = abs(x - MID)
    return 96 - 13 * math.exp(-((q / 46) ** 2)) - 26 * math.exp(-(((q - 128) / 38) ** 2)) - 3 * math.sin(x / 13)


def near_line(x: float) -> float:
    q = abs(x - MID)
    return 118 - (max(0.0, q - 118) / 122) ** 0.72 * 102 + 4 * math.sin(x / 8)


# 산자락. 마당과 만나는 줄이 들쭉날쭉하다
def mid_foot(x: float) -> float:
    return 106 + 3.4 * math.sin(x / 19 + 1) + 2.4 * math.sin(x / 7.3)


def near_foot(x: float) -> float:
    q = abs(x - MID)
    return 108 + max(0.0, q - 128) * 0.24 + 3 * math.sin(x / 9)


HAZE_FAR = [SKIN[1], SKIN[1], LACQ[4], SKIN[2], SKIN[2], FOX[3], SKIN[3]]


def ridges(cv: Cv) -> None:
    """먼 산 둘. 멀수록 아침 빛에 잠겨 빛깔이 옅다. 등성이마다 반쯤 묻힌 톱니가 있다"""
    for px, r, s in ((52, 13, 1), (112, 20, 2), (158, 11, 3), (318, 11, 4), (372, 19, 5), (430, 13, 6)):
        one = Cv(64, 64)
        gear(one, 32, 32, r, round(r * 0.9), s * 0.4, GOLD, 5, s, 0.4, None)
        paste_in(cv, mono(one, HAZE_FAR).outline(SKIN[0]), px - 32, round(far_line(px)) - 32)
    heap(cv, far_line, 0, BW, lambda x: 104, 9900, (5, 8), lambda o, x, y: mono(o, HAZE_FAR), SKIN[1], 0.95)


def tiger(cv: Cv, x0: int, y0: int) -> None:
    """고철 산 꼭대기에 선 기계 호랑이. 왕의 그림을 줄여 새로 그린 것이다. (x0, y0)은 발밑 가운데"""
    w, h = 76, 58
    c = Cv(w, h)
    coat = [FOX[0], FOX[1], FOX[2], FOX[2], FOX[3]]
    dark = [LACQ[0], LACQ[1], FOX[0], FOX[1]]
    x, y = mesh(w, h)

    def leg(i: int, ramp: list[str]) -> None:
        one = Cv(w, h)
        one.rect(i, 38, 7, 13, ramp[-3]).rect(i, 38, 1, 13, ramp[-1]).rect(i + 4, 38, 3, 13, ramp[1]).rect(i + 2, 45, 5, 1, HAIR[0])
        one.rect(i - 1, 47, 9, 2, GOLD[3]).rect(i - 1, 47, 4, 1, GOLD[4])
        one.rect(i - 3, 50, 11, 5, ramp[-3]).rect(i - 2, 50, 8, 1, ramp[-1])
        for q in (-3, 0, 3):
            one.rect(i + q, 53, 2, 2, STEEL[4 if ramp is coat else 2])
        ball(one, i + 3, 42, 2.6, 2.6, GOLD, 0.05)
        over(c, one)
    # 꼬리
    one = Cv(w, h)
    for k, (px, py) in enumerate(((64, 28), (67, 26), (69, 23), (70, 19), (69, 15), (68, 12), (69, 8))):
        ball(one, px, py, 3.0 if k < 6 else 4, 3.0 if k < 6 else 4.4, coat if k % 2 == 0 and k < 6 else [HAIR[0], HAIR[0], HAIR[1], HAIR[2]], 0)
    over(c, one)
    leg(25, dark)
    leg(48, dark)
    # 태엽과 가방
    windkey(c, 53, 9, 8.4, GOLD, 9)
    one = Cv(w, h)
    one.rect(32, 12, 13, 7, DIRT[2]).rect(32, 12, 13, 1, DIRT[4]).rect(34, 12, 2, 7, GOLD[3]).rect(41, 12, 2, 7, GOLD[3]).rect(37, 15, 2, 2, RED[2])
    over(c, one)
    # 몸통
    one = Cv(w, h)
    m = (x >= 28) & (x <= 63) & (y >= 18) & (y <= 39) & ~((x > 60) & (y < 21)) & ~((x > 62) & (y < 24))
    lay(one, np.where(y < 20, 4, np.where(y < 30, 2, np.where(y < 35, 1, 0))), coat, m)
    # 등에서 배로 가늘어지는 줄무늬
    for i, lean in ((30, 1), (35, 1), (43, 1), (47, 1), (55, -1), (60, -1)):
        for j in range(18, 28):
            wd = 3 if j < 21 else 2 if j < 25 else 1
            one.rect(i + round((j - 18) * 0.25) * lean, j, wd, 1, HAIR[0])
    for i in (39, 51):
        one.rect(i, 18, 2, 21, GOLD[3]).rect(i, 18, 1, 21, GOLD[4])
    lay(one, x * 0, [PAPER[1]], m & (y > 36) & (x > 35) & (x < 54))
    ball(one, 46, 28, 7.4, 7.4, GOLD, 0.05)
    ball(one, 46, 28, 5.4, 5.4, [TEAL[1], TEAL[1], TEAL[0]], 0)
    gear(one, 46, 28.5, 4.4, 7, 0.3, GOLD, 0, 1, 0.8, None)
    over(c, one)
    leg(32, coat)
    leg(55, coat)
    for i, j in ((35, 32), (58, 32)):
        one = Cv(w, h)
        ball(one, i, j, 5.6, 6, coat, -0.10)
        ball(one, i, j, 2.4, 2.4, GOLD, 0.08)
        over(c, one)
    # 목털과 머리
    one = Cv(w, h)
    one.rect(24, 18, 8, 14, FOX[1]).rect(24, 18, 8, 3, FOX[2])
    one.poly([(20, 14), (25, 15), (30, 18), (26, 20), (31, 23), (26, 25), (30, 29), (25, 29), (22, 34)], PAPER[2]).line([(25, 21), (24, 28)], PAPER[1], 2)
    over(c, one)
    for i, j in ((8, 11), (24, 10)):
        one = Cv(w, h)
        ball(one, i, j, 3.4, 3.6, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]], 0)
        one.rect(i - 1, j, 2, 2, ROSE[1])
        over(c, one)
    one = Cv(w, h)
    one.grid(3, 10, [
        "....YYYYYYYYYYYY......",
        "...oYykkkkkkkkyYoo....",
        "..oooYyyyyyyyyyoooo...",
        ".kkkoooooooooookkkkk..",
        ".kkkkkooooookkkkkkoo..",
        ".oookkkoooikkkkooooo..",
        ".gwwwkkgooogwwwwgooo..",
        ".wtkkwwgrrgwwtkkwgoY..",
        ".wtkkwggrrggwtkkwgoY..",
        ".gwwwgprrrrpgwwwgooo..",
        ".pggppprrrrpppggpooo..",
        "pppppppprrppppppppoob.",
        "ppkppppppsppppkpppYYb.",
        "pppkppppppspppppppYYb.",
        "pppppppppsppppppppobb.",
        "pwwpppppppppppwwwpob..",
        ".wwkikikikikikkwwpb...",
        ".wwkkkkkkkkkkkkwwb....",
        ".wwppppppppppppwwb....",
        "..wqqqqqqqqqqqqwb.....",
        "...qqqqqqqqqqqqq......",
    ], {"o": FOX[2], "b": FOX[1], "i": IVORY[3], "k": HAIR[0], "Y": GOLD[4], "y": GOLD[3], "g": GOLD[2], "w": IVORY[3], "t": PAL["foxfire"][2], "r": RED[2],
        "p": PAPER[2], "s": PAPER[0], "q": PAPER[1]})
    over(c, one)
    c = ink(c)
    c.line([(3, 24), (0, 22)], GOLD[4]).line([(3, 27), (0, 27)], GOLD[4])
    paste_in(cv, c, x0 - 42, y0 - 56)


def board(cv: Cv, x: int, y: int) -> None:
    """먼 산 한 자락 대신 세워 둔 밑그림 판. 받침 나무와 테이프가 보인다"""
    w, h = 74, 62
    one = Cv(w, h)
    for a, b in (((12, 60), (18, 14)), ((62, 60), (56, 14))):
        q = Cv(w, h)
        timber(q, a, b, 1.8, WOOD, 9910 + a[0], 0.3)
        over(one, q)
    blueprint(one, [(3, 4), (70, 7), (68, 48), (5, 46)], 39, 41, 23, 14, 0.1)
    # 산등성이의 연필 선
    one.line([(6, 40), (14, 30), (18, 33), (22, 26)], PENCIL).line([(56, 26), (60, 31), (64, 27), (68, 33)], PENCIL).line([(9, 41), (15, 34)], STEEL[2]).line([(60, 36), (66, 40)], STEEL[2])
    # 위쪽 귀퉁이만 칠해 보았다
    for i, c in enumerate((LACQ[3], TEAL[2], FIRE[3])):
        one.rect(9 + i * 7, 9, 5, 5, c).rect(9 + i * 7, 9, 5, 1, PENCIL)
    tape(one, 1, 4, -1)
    tape(one, 62, 6)
    paste_in(cv, one.outline(), x, y)


def sidelight(one: Cv, px: float, py: float) -> Cv:
    """가까운 산의 빛깔. 해를 보는 위쪽은 제 빛깔이고 아래와 바깥으로 갈수록 그늘에 잠긴다"""
    q = abs(px - MID)
    k = 1.0 - max(0.0, (py - near_line(px) - 16) / 95) - max(0.0, q - 200) / 260
    return one if k > 0.93 else wash(one, max(0.45, k), LACQ[0])


def ground(cv: Cv) -> None:
    """못 박은 철판이 뒤로 물러나는 마당. 가운데는 조용하고 양옆은 그늘진다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    pl, bay = 17.0, 84.0
    row = np.floor(v / pl).astype(int)
    fv = v - row * pl
    uu = u + rng(9920).random(64)[row % 64] * bay
    b = np.floor(uu / bay).astype(int)
    fu = uu - b * bay
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    pick = rng(9921).random((64, 64))[row % 64, b % 64]
    calm = np.clip(1.35 - ((x - MID) / 205) ** 2 - ((y - 172) / 76) ** 2, 0, 1)
    n = fbm(u, v, 24, 6, 9922, 3)
    away = np.hypot((x - MID) / 262, (y - 168) / 96) + (fbm(x, y * 2, 30, 16, 9923, 3) - 0.5) * 0.5
    lev = np.where(away > 0.98, 1, 2)
    lev = np.where(away > 1.24, 0, lev)
    lev = clean(lev.astype(float), 2)
    on = y >= HORIZON
    lay(cv, lev, [STEEL[0], STEEL[1], PLATE], on)
    # 판마다 푸른 녹이 앉은 정도가 다르다. 얼룩이 판을 넘나들면 위장 무늬가 되므로 판 하나가 통째로 물들게 한다
    edge = np.minimum(np.minimum(fu, bay - fu) / 9, np.minimum(fv, pl - fv) / 4)
    green = clean(((n - 0.5) * 0.9 + (pick - 0.66) * 3.2 - np.clip(1 - edge, 0, 1) * 0.16 > 0) + 0.0, 2) > 0
    lay(cv, lev, [TEAL[0], TEAL[1], PATINA], on & green)
    # 판을 끌고 다닌 결. 밝기가 같은 빛깔이라 몹 밑에서 조용하다
    drag = clean((fbm(u, v, 22, 1.6, 9926, 2) > 0.67) + 0.0, 2) > 0
    lay(cv, lev, [NIGHT[2], NIGHT[3], SCRATCH], on & drag & ~green)
    lay(cv, lev, [STEEL[0], STEEL[1], PLATE], on & drag & green)
    # 붉은 녹은 이음매를 따라 양옆에만 번진다
    red = clean((fbm(u + 90, v, 17, 5, 9924, 3) - calm * 0.22 + np.clip(1 - edge, 0, 1) * 0.10 > 0.66) + 0.0, 2) > 0
    lay(cv, lev, [LACQ[1], SKIN[0], STAIN], on & red)
    # 이음매와 그 아래의 밝은 모서리
    sv = (fv * per_v < 1.0) & (per_v > 0.4)
    su = (fu * per_u < 1.0) & (y > 112)
    lay(cv, lev, [HAIR[0], STEEL[0], SEAM], on & (sv | su))
    lit = (np.roll(sv, 1, 0) & ~sv) | (np.roll(su, 1, 1) & ~su)
    lay(cv, lev, [STEEL[1], STEEL[2], SHINE], on & lit & (calm < 0.8) & ~(sv | su))
    # 못은 판의 귀에만
    fx, fy = np.minimum(fu, bay - fu) * per_u, np.minimum(fv, pl - fv) * per_v
    nail = (np.abs(fx - 5) < 1) & (np.abs(fy - 3.5) < 0.9) & (y > 132)
    lay(cv, lev, [STEEL[1], STEEL[2], STEEL[3]], on & nail)
    # 해가 비친 자리. 판의 결을 따라 가로로 끊긴다
    s = np.hypot((x - MID) / 96, (y - 106) / 25) + (fbm(x, y, 26, 2, 9925, 3) - 0.5) * 1.4
    lay(cv, (s < 0.34) + 0.0, [SKIN[2], FOX[3]], on & (clean((s < 0.66) + 0.0, 2) > 0) & ~(sv | su))


def puddle(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """무지갯빛 테를 두른 기름 웅덩이"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx) / rx, (y - cy) / ry) + (fbm(x, y * 2, 14, 10, seed, 2) - 0.5) * 0.45
    lay(cv, clean(np.floor(np.interp(d, OIL_AT, range(len(OIL_AT))))), OIL, d < 1)
    # 하늘이 비친 결
    k = fbm(x, y, 12, 1.4, seed + 1, 2)
    lay(cv, x * 0, [NIGHT[3]], (d < 0.48) & (clean((k > 0.62) + 0.0) > 0))


def welding(cv: Cv, cx: int, cy: int, seed: int) -> None:
    """누가 땜질을 하는 자리. 흰 점에서 주황 불똥이 떨어진다"""
    q = rng(seed)
    x, y = mesh(BW, BH)
    d = np.hypot(x - cx, y - cy)
    # 어두운 구석이라야 불똥이 보인다
    lay(cv, (d < 6) + 0.0, [LACQ[0], LACQ[1]], np.hypot((x - cx) / 9, (y - cy - 1) / 8) + (fbm(x, y, 5, 5, seed, 2) - 0.5) * 0.9 < 1)
    lay(cv, x * 0, [FIRE[3]], d < 3.6)
    for a, b in ((1, 0), (0, 1), (1, 1), (1, -1)):
        ln = 6 if a * b == 0 else 3
        cv.line([(cx - a * ln, cy - b * ln), (cx + a * ln, cy + b * ln)], FIRE[4])
    lay(cv, x * 0, [WHITE], d < 2.2)
    for _ in range(20):
        a, t = q.uniform(-1.1, 1.1), q.uniform(5, 24)
        px, py = cx + math.sin(a) * t, cy + t * 0.25 + (t / 9) ** 2 * 2.0 - 2
        cv.px(round(px), round(py), (FIRE[4], FIRE[3], FIRE[2])[int(t // 9) if t < 27 else 2])


def bigcrane(cv: Cv) -> None:
    """오른쪽 산에 선 큰 기중기. 끝의 원판 자석에 고철이 매달렸다"""
    one = Cv(BW, BH)
    root, tip = (438, 62), (386, 14)
    for k in range(9):
        t = k / 8
        wd = 6 - 4 * t
        i, j = root[0] + (tip[0] - root[0]) * t, root[1] + (tip[1] - root[1]) * t
        s = 1 if k % 2 else -1
        one.line([(round(i - wd * 0.7 * s), round(j + wd * 0.7 * s)), (round(i + wd * 0.6 * s - 6), round(j - wd * 0.6 * s - 5.5))], GOLD[1])
    one.line([(434, 67), (384, 16)], GOLD[2], 2).line([(443, 58), (387, 11)], GOLD[3], 2).line([(443, 57), (387, 10)], GOLD[4])
    over(cv, one)
    ball(cv, 385, 14, 4, 4, IRON, 0.2)
    cv.rect(383, 17, 1, 15, HAIR[0]).rect(387, 17, 1, 15, HAIR[0])
    one = Cv(BW, BH)
    turned(one, 385, [(31, 2), (34, 8), (35, 9), (39, 9), (40, 7)], ENAMEL, 9951, 0.3, 0.2, 0.8)
    one.rect(377, 39, 17, 1, TIN[4])
    over(cv, one)
    for kind, s, ramp, px, py, turn in (("pan", 4.5, TIN, 380, 46, 30), ("key", 4.6, GOLD, 391, 47, 160), ("gear", 5, COPPER, 385, 49, 0)):
        drop(cv, junk(kind, s, ramp, 1, turn), px, py)


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, WATER[3])
    x, y = mesh(BW, BH)
    sky(cv)
    sun(cv)
    smoke(cv, 172, 42, -40, 6, 9930, 7)
    ridges(cv)
    chimney(cv, 172, 40, 92, [ROSE[0], ROSE[0], LACQ[3], SKIN[1], SKIN[1], SKIN[2]], 4)
    board(cv, 290, 32)
    ground(cv)
    # 산자락이 마당에 떨군 그늘
    for foot, m in ((mid_foot, np.abs(x - MID) < 130), (near_foot, np.abs(x - MID) > 118)):
        low = np.vectorize(foot)(np.arange(BW).astype(float))[None, :]
        lay(cv, x * 0, [STEEL[0]], m & (y >= HORIZON) & (y < low + 7))
    # 가운데 언덕과 왕
    heap(cv, mid_line, 0, BW, mid_foot, 9935, (4.6, 7.5), lambda o, a, b: wash(o, 0.80, SKIN[1]) if abs(a - MID) > 60 and b < 92 else o, LACQ[1], 0.82)
    podium(cv, 243, 84, 40, 5, 4, VERD, 9936)
    tiger(cv, 243, 87)
    # 양옆의 가까운 산. 안쪽 끝으로 갈수록 조각이 작다
    chimney(cv, 34, 20, 70, IRON, 5)
    chimney(cv, 54, 32, 70, RUST, 4)
    # 산등성이에 반쯤 묻혀 도는 큰 톱니
    gear(cv, 80, 54, 20, 15, 0.1, COPPER, 5, 9947, 0.4, patina=0.34)
    gear(cv, 412, 56, 18, 13, 0.3, VERD, 5, 9948, 0.5)
    bigcrane(cv)
    grow = lambda a: min(1.0, 0.62 + max(0.0, abs(a - MID) - 112) / 110)
    heap(cv, near_line, -8, 122, near_foot, 9940, (7, 13), sidelight, LACQ[0], grow=grow)
    heap(cv, near_line, 358, BW + 8, near_foot, 9945, (7, 13), sidelight, LACQ[0], grow=grow)
    welding(cv, 96, 86, 9950)
    # 게임이 맨 윗줄의 빛깔을 위로 잇는다
    arr = np.array(cv.im)[:, :, :3]
    air = np.logical_or.reduce([(arr == np.array(rgba(c)[:3])).all(2) for c in (WATER[4], TEAL[3], PAPER[3], GLOW, FOX[3])])
    for k, (low, c) in enumerate(((15, WATER[4]), (10, TEAL[3]), (5, WATER[3]))):
        wave = low + (fbm(x, x * 0, 40, 9, 9938 + k, 3) - 0.5) * 9 - np.exp(-(((x - MID) / 70) ** 2)) * low * 0.9
        lay(cv, x * 0, [c], (y < wave) & air & (y < 20))
    lay(cv, x * 0, [WATER[3]], y < 2)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, STEEL[0])
        paste_in(cv, one, px, py)
    ps = props()
    puddle(cv, 104, 226, 34, 8, 9960)
    near(ps[f"{ID}_lamp0"], 66, 106)
    near(ps[f"{ID}_lamp1"], 392, 106)
    near(ps[f"{ID}_boiler0"], 6, 112)
    near(ps[f"{ID}_gears0"], 432, 118)
    near(ps[f"{ID}_cart"], -4, 200)
    near(ps[f"{ID}_cans"], 440, 190)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_frogpond.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in (0, 1, 2, 3, 4, 5)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    d = json.loads((SHEETS / "boss_clocktiger.json").read_text(encoding="utf-8"))
    return cell("boss_clocktiger.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9970)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 5), ("boiler0", 4, 3), ("gears0", 8, 3), ("cart", 5, 5), ("cans", 2, 6), ("lamp0", 9, 3), ("lamp1", 17, 7), ("crane", 16, 9),
        ("cans", 14, 10), ("boiler1", 12, 9), ("gears1", 3, 9), ("lamp0", 6, 9), ("crane", 8, 9), ("cart", 11, 8))]
    put += [(gate().im, 6, 2, None), (coffer(False).im, 1, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (8, 8)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (6, 4), (7, 5), (12, 10), (15, 8), (10, 7)))]
    im, ox, oy = king()
    put.append((im, 13, 6, (ox, oy)))
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def battle(back: Cv, lord: bool) -> Cv:
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if lord:
        im, ox, oy = king()
        who.append((im, 318, 196, ox, oy))
    else:
        ms = mobs()
        who += [(ms[k], px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220), (384, 160)))]
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if im.width > 64 else 26, 14 if im.width > 64 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def spread(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 벽 앞면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(9980)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


SIZES = {"gears0": (46, 46), "gears1": (46, 46), "cans": (38, 46), "crane": (56, 62), "cart": (48, 36), "lamp0": (22, 46), "lamp1": (22, 46),
         "boiler0": (44, 64), "boiler1": (44, 64), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[3])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "spread", "wide"])
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
