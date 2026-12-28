"""연 날리는 언덕(kitehill)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_kitehill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_kitehill·props_kitehill(png, json)와 bg_kitehill.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_cloudsea import billow
from place_lanternyard import like, paint
from place_mudflat import ball
from place_pinepass import braid, over, strewn
from place_snowfield import facets
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, spots, tube, vnoise

STEEL, IVORY, NIGHT, BLUE = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, ROSE, LACQ, SKIN = PAL["fire"], PAL["fox"], PAL["rose"], PAL["lacquer"], PAL["skin"]
TEAL, PURPLE, HEAL, GRASS, LEAF, ROCK = PAL["teal"], PAL["purple"], PAL["heal"], PAL["grass"], PAL["leaf"], PAL["rock"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "kitehill"
SEAT = (158, 148)

# 어두운 색에서 밝은 색 순서. 그늘은 푸르고 볕 받은 면은 살구빛이다
CRAG = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], ROCK[5], SKIN[3], GLOW]
CLOUD = [NIGHT[4], BLUE[4], PURPLE[4], GLOW, WHITE]
COTTON = [PAPER[0], IVORY[1], IVORY[2], PAPER[3], IVORY[3], WHITE]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
CANE = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
BARK = [HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], SKIN[3]]
# 억새 이삭
PLUME = (PAPER[0], PAPER[2], IVORY[3])
# 색동
REDS, GOLD, BLUES, GREEN, WHITES, PINK = [RED[1], RED[2], RED[3]], [BRASS[1], BRASS[2], BRASS[3]], [BLUE[1], BLUE[2], BLUE[3]], [TEAL[0], TEAL[1], TEAL[2]], [IVORY[2], IVORY[3], WHITE], [ROSE[0], ROSE[1], ROSE[2]]
FIVE = (REDS, GOLD, BLUES, WHITES, GREEN)

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def local(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float) -> tuple[np.ndarray, np.ndarray]:
    """기울어진 물건의 좌표. 양 끝이 -1과 1이다"""
    x, y = mesh(cv.w, cv.h)
    a = math.radians(deg)
    dx, dy = x - cx, y - cy
    return (dx * math.cos(a) + dy * math.sin(a)) / w, (dy * math.cos(a) - dx * math.sin(a)) / h


def tint(cv: Cv, lev: np.ndarray, ramp: Sequence[str], m: np.ndarray) -> None:
    lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), list(ramp), m)


def shield(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float, left: Sequence[str], right: Sequence[str], moon: Sequence[str], line: str = INK, patch: bool = False) -> None:
    """방패연. 한가운데가 뚫렸고 이마에 반달을 붙였다. w와 h는 절반 크기"""
    one = like(cv)
    u, v = local(one, cx, cy, w, h, deg)
    m = (np.abs(u) <= 1) & (np.abs(v) <= 1)
    # 바람을 안아 가운데가 부푼 종이
    lev = 2.0 - u * 0.75 - v * 0.35 - np.abs(u) ** 3 * 0.3
    tint(one, lev, WHITES, m)
    # 아래쪽의 빗긴 두 빛깔
    low = v > 0.30 + np.abs(u) * 0.42
    tint(one, lev, left, m & low & (u <= 0))
    tint(one, lev, right, m & low & (u > 0))
    arc = np.hypot(u * w, (v + 0.86) * h) / w
    tint(one, lev, moon, m & (arc < 0.62) & (v > -0.86))
    if w >= 7:
        # 종이에 비치는 대살
        slim = 0.62 / w
        rib = (np.abs(u) < slim) | (np.abs(v) < 0.62 / h) | (np.abs(np.abs(u) - np.abs(v)) < slim * 0.9)
        lay(one, u * 0, [PAPER[1]], m & rib & (arc > 0.62))
    lay(one, u * 0, [DIRT[4]], m & (v < -1 + 2.2 / h))
    if patch:
        lay(one, u * 0, [PAPER[2]], m & (np.abs(u - 0.55) < 0.2) & (np.abs(v + 0.25) < 0.14))
    r = np.hypot(u * w, v * h)
    lay(one, u * 0, [DIRT[3]], m & (r < w * 0.37 + 1))
    a = np.array(one.im)
    a[r < w * 0.37] = 0
    one.im = Image.fromarray(a, "RGBA")
    over(cv, one, line)


def ray(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float, cols: Sequence[Sequence[str]], line: str = INK) -> None:
    """가오리연. 위가 짧고 아래가 긴 마름모를 네 빛깔로 이어 붙였다"""
    one = like(cv)
    u, v = local(one, cx, cy, w, h, deg)
    d = np.abs(u) + np.where(v < 0, -v / 0.78, v / 1.15)
    m = d <= 1
    lev = 2.0 - u * 0.9 - v * 0.5
    for k, part in enumerate(((u <= 0) & (v < 0), (u > 0) & (v < 0), (u <= 0) & (v >= 0), (u > 0) & (v >= 0))):
        tint(one, lev, cols[k], m & part)
    if w >= 6:
        lay(one, u * 0, [PAPER[3]], m & ((np.abs(u) < 0.55 / w) | (np.abs(v) < 0.55 / h)))
        tint(one, lev, WHITES, m & (d > 1 - 2.1 / w) & (v > 0))
        tint(one, lev, GOLD, np.hypot(u * w, (v - 0.02) * h) < w * 0.24)
    over(cv, one, line)


def streamer(cv: Cv, pts: Sequence[Pt], cols: Sequence[Sequence[str]], half: float, step: float, line: str | None = INK, fade: float = 0.0) -> None:
    """이어 붙인 색동 꼬리. fade만큼 끝이 가늘어진다"""
    one = like(cv)
    path = smooth([(a, b, 1) for a, b in pts], 10)
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))
    at = 0.0
    for (x0, y0, _), (x1, y1, _) in zip(path, path[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln == 0:
            continue
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        for k in range(round(ln * 2) + 1):
            hw = half * (1 - fade * (at + k / 2) / total)
            ramp = cols[int((at + k / 2) / step) % len(cols)]
            for q in range(-round(hw * 2), round(hw * 2) + 1):
                # 뒤집힌 쪽은 그늘진다
                lit = 2 if q < -hw * 0.4 else 1 if uy * 0.7 + 0.2 < ux else 0
                one.px(round(x0 + ux * k / 2 - uy * q / 2), round(y0 + uy * k / 2 + ux * q / 2), ramp[lit])
        at += ln
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def thread(cv: Cv, pts: Sequence[Pt], c: str = IVORY[3], line: str | None = None) -> None:
    """연줄"""
    one = like(cv)
    path = [(round(a), round(b)) for a, b, _ in smooth([(a, b, 1) for a, b in pts], 10)]
    one.line(path, c)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def reel(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float, yarn: Sequence[str], seed: int, line: str = INK) -> None:
    """얼레. 네모난 틀에 실이 배부르게 감겼고 위아래로 자루가 나왔다. w와 h는 틀의 절반 크기"""
    u, v = local(cv, cx, cy, 1, 1, deg)
    bar = max(1.4, w * 0.18)
    paint(cv, 4.0 - (u / bar + 1) * 1.5, WOOD, (np.abs(u) <= bar) & (v > -h * 1.42) & (v < h * 2.0), line)
    # 틀의 살대
    paint(cv, 3.6 - u / w * 1.6, WOOD, (np.abs(u) <= w * 0.92) & (np.abs(v) <= h), line)
    # 감긴 실. 가운데가 부르다
    belly = w * (1.0 + 0.20 * np.sqrt(np.clip(1 - (v / (h * 0.72)) ** 2, 0, 1)))
    m = (np.abs(u) <= belly) & (np.abs(v) <= h * 0.70)
    wind = np.sin((v + u * 0.34) * (2.3 if h > 8 else 2.9))
    paint(cv, 2.6 - u / w * 1.5 + wind * 0.55 - (np.abs(v) > h * 0.58) * 0.8, yarn, m, line)
    for s in (-1, 1):
        cap_ = (np.abs(u) <= w * 1.12) & (np.abs(v - s * h * 0.94) <= max(1.0, h * 0.13))
        paint(cv, 4.6 - u / w * 1.5 - (v - s * h * 0.94) * 0.6, WOOD, cap_, line)


def silver(cv: Cv, x: float, foot: float, ln: float, lean: float, cols: Sequence[str] = PLUME, stem: str = PAPER[0], line: str | None = None, fat: float = 1.0) -> None:
    """바람에 눕는 억새 한 대. 대는 곧게 오르다 이삭에서 활처럼 휘고, 털은 휜 안쪽으로 흘러내린다"""
    one = like(cv)
    n, sg = max(6, round(ln * 1.15)), 1 if lean >= 0 else -1
    px, py, ang = x, foot, math.radians(-90 + lean * 22)
    bend = math.radians(30 + abs(lean) * 105) * sg
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((px, py, ang))
        px, py = px + math.cos(ang), py + math.sin(ang)
        ang += bend * (0.35 if t < 0.5 else 1.65) / n
    one.line([(round(a), round(b)) for a, b, _ in pts], stem)
    start = 0.50
    for i in range(round(n * start), n + 1):
        t = (i / n - start) / (1 - start)
        a, b, th = pts[i]
        wide = (0.7 + ln * 0.10 * math.sin(math.pi * (0.10 + 0.86 * t))) * fat
        if i % 3 == 0:
            # 털끝이 갈라져야 솜방망이로 보이지 않는다
            wide *= 0.6
        for q in range(-1, round(wide * 2) + 1):
            k = q / 2
            c = cols[2] if k < wide * 0.35 else cols[1] if k < wide * 0.75 else cols[0]
            # 털은 바깥으로 벌어지며 뒤로 끌린다
            one.px(round(a - math.sin(th) * k * sg - math.cos(th) * k * 0.5), round(b + math.cos(th) * k * sg - math.sin(th) * k * 0.5), c)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def swept(cv: Cv, x: int, y: int, ln: int, cols: Sequence[str], drop: int = 1, wrap: int = 0) -> None:
    """한쪽으로 누운 풀잎 한 가닥. 왼쪽 아래의 밑동에서 올라와 오른쪽으로 눕는다"""
    for k in range(ln):
        q = k / max(1, ln - 1)
        # 좌우가 같은 활 모양으로 그리면 넓게 깔았을 때 비늘로 보인다
        px, py = x + k, y + round(1.7 * drop * (1 - q) ** 2)
        c = cols[0] if q < 0.3 else cols[-1] if q > 0.6 else cols[len(cols) // 2]
        cv.px(px % wrap if wrap else px, py % wrap if wrap else py, c)


def clump(cv: Cv, cx: float, foot: float, n: int, ln: float, seed: int, cols: Sequence[str] = (GRASS[2], GRASS[4], DIRT[4], PAPER[2])) -> None:
    """발치의 마른 풀포기. 모두 바람 부는 쪽으로 휜다"""
    r = rng(seed, 3)
    one = like(cv)
    # 밑동은 좁게 모이고 잎만 바람 부는 쪽으로 벌어진다. 밑을 넓게 깔면 방석에 꽂은 솔로 보인다
    # 잎이 촘촘하면 끝마다 외곽선이 겹쳐 고슴도치로 보인다
    m = max(4, round(n * 0.7))
    for i in sorted(range(m), key=lambda i: -abs(i - (m - 1) / 2)):
        q = i / (m - 1) - 0.5
        x0 = cx + q * n * 0.95
        tall = ln * (1.45 - abs(q + 0.1) * 1.5) * r.uniform(0.9, 1.1)
        reach = ln * (0.42 + q * 1.35)
        for k in range(round(tall * 2) + 1):
            t = k / (tall * 2)
            c = cols[min(len(cols) - 1, int(t * len(cols) + (i % 2) * 0.5))]
            one.rect(round(x0 + reach * t**1.8), round(foot - tall * t), 2 if t < 0.6 else 1, 1, c)
    over(cv, one, INK)


# ---------------------------------------------------------------- 타일

# 풀빛을 바탕에 깔면 양의 잔디 마당과 같은 땅으로 보인다. 짚빛 위에 풀빛 결만 남긴다
FIELD_C = PAPER[0]


def turf(var: int, plain: bool = False) -> Cv:
    """바람에 누운 마른 풀. 결이 모두 오른쪽으로 쓸렸다"""
    cv = Cv(T, T).rect(0, 0, T, T, FIELD_C)
    # 타일을 넘어가는 잎은 바탕과 밝기가 가까운 색만 써서 24px마다 되풀이되는 줄이 서지 않게 한다
    # 씨앗은 여섯 장을 평균해 가로 띠가 가장 옅은 것으로 골랐다. 길과 벽 윗면도 같다
    for x, y, i in strewn(31724, var, 4.0, 9, 3, 1.5):
        seam = x + 9 > T or y + 3 > T
        c = DIRT[3] if seam and i % 2 else GRASS[5] if seam else (GRASS[5], DIRT[3], GRASS[5], DIRT[4], GRASS[5], DIRT[3], GRASS[4], GRASS[5])[i % 8]
        # 밝은 결이 곧고 길면 마룻널이나 물결로 보인다
        swept(cv, x, y, 5 if c == DIRT[4] else 5 + i % 4, (c, c), 1 if c == DIRT[4] else i % 4 > 0, T)
    if plain:
        return cv
    if var == 1:
        # 볕을 받아 반짝이는 긴 잎
        swept(cv, 7, 9, 9, (GRASS[4], DIRT[4], PAPER[1]), 1)
        swept(cv, 5, 12, 6, (GRASS[4], DIRT[4], DIRT[4]), 1)
    return cv


def extra(var: int) -> Cv:
    cv = turf(var * 3, plain=True)
    if var == 0:
        # 끊어진 연줄 토막. 끝에 댕기 조각이 남았다
        path = [(3, 15), (6, 11), (10, 10), (12, 13), (10, 16), (8, 13), (12, 8), (17, 7)]
        thread(cv, [(a, b + 1) for a, b in path], GRASS[3])
        thread(cv, path, IVORY[3])
        cv.grid(16, 4, ["rr..rr", "rRrrRr", ".rkkr.", "bB..bB", "b....b"], {"r": RED[2], "R": RED[3], "k": RED[1], "b": BLUE[2], "B": BLUE[3]})
        return cv
    # 새로 돋은 풀싹과 작은 돌
    for x, y, k in ((4, 5, 0), (14, 3, 1), (10, 14, 0)):
        cv.grid(x, y, (["l...l.", "ml.lm.", ".mlm..", ".dmd..", "ddddd."], ["..l..", "l.ml.", "mlm..", ".mdd."])[k], {"l": LEAF[4], "m": LEAF[3], "d": GRASS[2]})
    cv.grid(16, 17, [".ll.", "llmd", "mmdd", "kkkk"], {"l": GLOW, "m": ROCK[5], "d": NIGHT[4], "k": GRASS[3]})
    cv.grid(3, 18, ["lm", "md"], {"l": SKIN[3], "m": ROCK[5], "d": GRASS[3]})
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """살구빛 흙길. 바람에 쓸린 고운 모래결이 비스듬히 눕는다"""
    cv = Cv(T, T).rect(0, 0, T, T, SKIN[2])
    # 타일을 넘어가는 결은 모든 번호가 같아 줄이 선다. 안에서 끝나는 것만 남긴다
    for x, y, i in strewn(31824, var, 4.6, 8, 3, 1.5):
        if x + 8 > T or y + 3 > T:
            continue
        swept(cv, x, y, 4 + i % 4, ((DIRT[5], DIRT[5]), (DIRT[5], DIRT[5]), (DIRT[4], DIRT[4]))[i % 3], i % 2)
    if plain:
        return cv
    if var == 1:
        cv.grid(6, 13, [".lm.", "lmmd", ".dd."], {"l": GLOW, "m": ROCK[5], "d": SKIN[1]})
    elif var == 3:
        # 길에 날려 온 마른 잎
        swept(cv, 13, 7, 6, (GRASS[4], GRASS[5]), 1)
    return cv


def lane_edge(mask: int) -> Cv:
    """길가로 풀이 쓸려 넘어온다. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 풀밭과 맞닿는다"""
    cv, g = lane(mask % 4, plain=True), turf(mask % 6, plain=True)
    x, y = mesh(T, T)
    n = vnoise(x / 4, y / 4, rng(31301).random((6, 6)))
    wob = 4.4 + (n - 0.5) * 3.4
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9 - np.hypot(x - cx, y - cy)), near)
    rest = clean((near < wob).astype(float), 2) > 0
    arr = np.where(rest[:, :, None], np.array(g.im), np.array(cv.im)).astype(np.uint8)
    cv.im = Image.fromarray(arr, "RGBA")
    pad = np.pad(rest, 1, mode="edge")
    at = lambda dx, dy: pad[1 + dy:1 + dy + T, 1 + dx:1 + dx + T]
    # 위와 왼쪽의 풀은 길에 그늘을 떨어뜨리고, 아래와 오른쪽의 풀은 끝이 볕을 받는다
    lay(cv, x * 0, [SKIN[1]], ~rest & (at(0, -1) | at(-1, 0)))
    lay(cv, x * 0, [GRASS[3]], rest & (~at(0, 1) | ~at(1, 0)))
    lay(cv, x * 0, [PAPER[1]], rest & ~at(0, -1) & (np.round(x) % 5 < 3))
    # 길로 넘어온 잎. 타일 끝까지 가면 이음매가 생기므로 안에서 끝낸다
    for i, (px, py) in enumerate(spots(31330 + mask, 60, 2, T - 8, 3.4)):
        if -2.4 < (near - wob)[py, px] < 0.2:
            swept(cv, px, py, 4 + i % 3, (GRASS[4], GRASS[5], DIRT[4]), 1)
    return cv


def wall_top(var: int) -> Cv:
    """바위 위를 덮은 억새밭. 바람 부는 쪽으로 모두 누웠다. 앞면보다 어둡고 조용하다"""
    cv = Cv(T, T).rect(0, 0, T, T, GRASS[1])
    # 마른 잎은 바탕과 밝기가 같고 빛깔만 다르다. 한 가닥이 두드러지면 24px마다 되풀이되는 점으로 보인다
    for x, y, i in strewn(31905, var, 3.4, 11, 4, 1.3):
        seam = x + 11 > T or y + 4 > T
        c = (GRASS[2], ROCK[2], GRASS[2], GRASS[2], ROCK[2], GRASS[0], GRASS[2])[i % (3 if seam else 7)]
        swept(cv, x, y, 5 + i % 6, (c, c), (0, 1, 2, 1)[i % 4], T)
    return cv


# 번호와 층마다 세로 금의 자리. None은 금 없이 이어지는 긴 바위
CUTS = ((None, 15.0, 7.0, None), (13.0, None, 16.0, 10.0), (8.0, 12.0, None, 17.0))


def hoodoo(wide: Cv, var: int) -> None:
    """바람에 깎여 층층이 처마가 진 바위. 24px마다 되풀이되고 안쪽만 번호마다 다르다"""
    w, h = wide.w, wide.h
    x, y = mesh(w, h)
    q = x % T
    inner = np.sin(np.pi * q / T) ** 2
    r = rng(31500, var)
    # 층의 윗선. 바람 받은 결처럼 비스듬히 물결친다
    base = [4, 15, 26, 36, 50]
    lines = []
    for k, b in enumerate(base):
        ph = k * 1.9
        # 셋째 선은 face와 base가 만나는 자리라 모든 번호가 같아야 이어진다
        lines.append(b + 1.7 * np.sin(2 * np.pi * q / T + ph) + 0.8 * np.sin(4 * np.pi * q / T + ph * 1.7) + inner * (0 if k == 2 else float(r.uniform(-2.4, 2.4))))
    lev = np.full(x.shape, 0.0)
    for k in range(4):
        a, b = lines[k], lines[k + 1]
        t = (y - a) / np.maximum(b - a, 1)
        # 세로 금은 번호마다 자리가 다르고 없는 층도 있다. 층마다 하나씩 두면 벽돌담으로 보인다
        at = CUTS[var][k]
        cut = (at or 0) + t * 2.5
        d = q - cut if at else np.full(x.shape, 9.0)
        # 타일 끝에서는 언제나 0.5라 어느 번호와도 이어진다
        round_ = np.where(d >= 0, d / (T - cut) * 0.5, 0.5 + q / np.maximum(cut, 1) * 0.5) if at else np.full(x.shape, 0.5) - inner * 0.25
        body = 6.4 - t * 3.8 - round_ * 2.3 + (fbm(x % T, y, 7, 2.2, 31510 + k, 2) - 0.5) * 1.6 * inner
        body = np.where(t < 0.16, body + 0.5, body)
        body = np.where(t > 0.82, np.minimum(body, 1.3), body)
        body = np.where(np.abs(d) < 0.8, 0.6, body)
        lev = np.where((t >= 0) & (t < 1), body, lev)
    lev += np.interp(y, [0, 8, 30, 48], [0.0, 0.1, -0.2, -0.9])
    lay(wide, clean(np.clip(np.floor(lev), 0, 6), 2), CRAG)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """바람에 깎인 바위 두 칸(24x48). 위에서 억새가 넘어온다"""
    h = T * 2
    wide = Cv(T * 3, h)
    hoodoo(wide, var)
    mid = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    if var == 1:
        # 바위틈에 걸린 연. 아래에는 아무 번호의 base나 오므로 위 칸을 넘지 않는다
        streamer(mid, [(13, 20), (17, 21), (19, 17), (21, 18)], (REDS, WHITES), 0.8, 3, NIGHT[0])
        # 작은 방패연은 가운데 구멍이 눈으로 보인다. 마름모 연이 1배에서도 연으로 읽힌다
        ray(mid, 10.5, 13.6, 7.4, 7.4, 20, (REDS, GOLD, GOLD, BLUES), NIGHT[0])
    elif var == 2:
        # 틈에 뿌리내린 억새
        for a, ln, lean in ((6, 11, 0.5), (8, 14, 0.8)):
            silver(mid, a, 41, ln, lean, PLUME, GRASS[4], NIGHT[1], 0.9)
    wide = Cv(T * 3, h)
    for k in range(3):
        wide.paste(mid, k * T, 0)
    # 위에서 넘어온 억새. 타일 끝에 걸치는 것은 모든 번호가 같다
    for i in range(wide.w):
        j = i % T
        n = 3 + (j * 7 % 5 > 2) + (j % 6 == 1)
        wide.rect(i, 0, 1, n, GRASS[1]).px(i, n, NIGHT[1]).px(i, n - 1, GRASS[2])
    own = [((5, 9, 0), (12, 7, 1)), (), ((6, 7, 1), (13, 9, 0))][var]
    for k in range(3):
        for a, ln, s in ((20, 9, 0), *own):
            one = like(wide)
            px = a + (k - (a == 20)) * T
            for t in range(ln):
                one.px(px + t, 1 + round((t / ln) ** 2 * (5 + s * 2)), GRASS[4] if t < ln * 0.4 else GRASS[5])
            for t in range(ln // 2, ln + 1):
                yy = 1 + round((t / ln) ** 2 * (5 + s * 2))
                one.rect(px + t, yy, 1, 2, PAPER[2] if t % 2 else IVORY[3]).px(px + t - 1, yy + 2, PAPER[0])
            over(wide, one, GRASS[0])
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    # 발치의 마른 풀
    for i in range(T):
        top = 45 - (i * 5 % 7 < 2)
        cv.px(i, top - 1, NIGHT[0]).rect(i, top, 1, h - top, GRASS[3])
        if i % 4 < 2:
            cv.px(i, top, GRASS[4])
    for i, px in enumerate((1, 8, 15)):
        swept(cv, px + var, 43 + (i + var) % 2, 6, (GRASS[2], GRASS[4], DIRT[4]), 1)
        swept(cv, px, 46, 7, (GRASS[4], FIELD_C, DIRT[4]), 1)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": turf(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def cairn(cv: Cv, cx: float, foot: float, w: float, seed: int) -> None:
    """장대를 받치는 돌무더기"""
    for i, (dx, dy, rx, ry) in enumerate(((-0.55, -0.16, 0.42, 0.26), (0.55, -0.15, 0.42, 0.25), (0.02, -0.18, 0.50, 0.30))):
        ball(cv, cx + dx * w, foot + dy * w, rx * w, ry * w, CRAG[1:], seed + i, 0.2, 0.5)


def cane(cv: Cv, x0: float, y0: float, x1: float, y1: float, r: float = 1.7, line: str = INK) -> None:
    """마디진 대나무 장대. (x0, y0)이 아래다"""
    one = like(cv)
    tube(one, [(x0, y0, r), (x1, y1, r * 0.8)], CANE, 1, 0.1)
    ln = math.hypot(x1 - x0, y1 - y0)
    for k in range(1, int(ln / 9)):
        t = k * 9 / ln
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        one.rect(round(px - r), round(py), round(r * 2), 1, DIRT[2]).rect(round(px - r), round(py) - 1, round(r), 1, PAPER[3])
    m = alpha(one)
    over(cv, one, line)
    assert m.any()


def kites(k: int) -> Cv:
    """장대에 매여 나부끼는 연 둘"""
    cv = Cv(46, 66)
    s = 1 if k else -1
    cane(cv, 9, 60, 13, 4)
    cairn(cv, 9, 63, 8, 31600)
    clump(cv, 17, 63, 5, 6, 31601)
    # 긴 꼬리는 바람을 따라 나부낀다
    streamer(cv, [(27, 42), (31, 49 + s), (27 + s, 54), (33, 58 - s), (40, 55 + s)], (REDS, WHITES, BLUES, GOLD), 1.3, 4)
    streamer(cv, [(33, 42), (38, 47 - s), (37, 51), (42, 50 + s)], (GOLD, GREEN), 1.0, 4)
    thread(cv, [(13, 13), (18, 21), (28, 27 + s)], IVORY[3], INK)
    thread(cv, [(13, 36), (18, 37), (26, 33 + s)], IVORY[3], INK)
    shield(cv, 28.5, 30 + s * 0.8, 10.6, 13.4, 10 + s * 4, REDS, BLUES, REDS)
    streamer(cv, [(30, 13), (36, 15 + s), (39, 11 - s), (43, 14)], (BLUES, WHITES, REDS), 0.9, 3)
    ray(cv, 26.5, 9.0 - s * 0.6, 8.6, 8.2, 22 + s * 5, (GOLD, REDS, GREEN, BLUES))
    # 장대 끝의 매듭
    one = like(cv)
    one.oval(11, 1, 5, 5, RED[2]).px(12, 2, RED[3])
    over(cv, one)
    return ink(cv)


def rack() -> Cv:
    """연을 만드는 작업대. 대살을 엮던 연이 놓였고 풀 그릇과 붓, 말아 둔 한지가 곁에 있다"""
    cv = Cv(58, 44)
    # 다리
    for a, b in ((8, 6), (47, 50)):
        one = like(cv)
        tube(one, [(a, 27, 2.0), (b, 40, 2.0)], WOOD, 31701, 0.4)
        over(cv, one)
    one = like(cv)
    one.rect(8, 34, 42, 2, DIRT[2]).rect(8, 34, 42, 1, DIRT[4])
    over(cv, one)
    # 다리 사이에 세워 둔 한지 두루마리
    for px, py, ln, c in ((20, 37, 18, IVORY), (22, 33, 14, ROSE)):
        ramp = [IVORY[1], IVORY[2], IVORY[3], WHITE] if c is IVORY else [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]
        one = like(cv)
        tube(one, [(px, py + 2, 2.8), (px + ln, py + 2, 2.8)], ramp, 31702, 0.1)
        one.oval(px + ln - 1, py, 4, 5, ramp[0]).px(px + ln + 1, py + 2, INK)
        over(cv, one)
    # 상판
    one = like(cv)
    one.poly([(7, 17), (50, 17), (55, 26), (2, 26)], DIRT[4])
    for py in (19, 22, 24):
        one.line([(6, py), (51, py)], DIRT[3])
    one.line([(7, 17), (50, 17)], DIRT[5]).rect(2, 26, 54, 3, DIRT[2]).rect(2, 26, 54, 1, DIRT[5]).rect(2, 28, 54, 1, DIRT[1])
    over(cv, one)
    # 엮다 만 연. 왼쪽 반만 종이를 발랐다
    one = like(cv)
    one.poly([(12, 5), (24, 3), (27, 22), (13, 24)], IVORY[3]).poly([(12, 16), (25, 15), (27, 22), (13, 24)], RED[2]).poly([(13, 18), (19, 17), (20, 22), (13, 23)], RED[3])
    one.line([(12, 5), (13, 24)], WHITE).oval(17, 5, 6, 5, BLUE[2]).rect(17, 5, 7, 2, IVORY[3])
    over(cv, one)
    one = like(cv)
    for a, b in (((12, 4), (38, 1)), ((38, 1), (40, 21)), ((13, 24), (40, 21)), ((25, 3), (26, 22)), ((12, 14), (39, 11)), ((12, 5), (40, 21)), ((13, 23), (38, 2))):
        one.line([a, b], PAPER[1])
    for a, b in ((12, 4), (38, 1), (40, 21), (13, 24), (25, 13)):
        one.rect(a - 1, b, 2, 2, RED[2] if (a, b) == (25, 13) else IVORY[3])
    over(cv, one)
    # 풀 그릇과 붓
    ball(cv, 46, 20.5, 5.4, 4.4, [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 31703, 0.2, 0.2)
    one = like(cv)
    one.oval(41, 15, 11, 5, BLUE[4]).oval(42, 16, 9, 3, IVORY[3])
    over(cv, one)
    one = like(cv)
    one.line([(46, 16), (52, 6)], DIRT[3], 2).line([(46, 15), (52, 5)], DIRT[5]).rect(45, 14, 2, 3, HAIR[1])
    over(cv, one)
    # 흘러내린 색종이
    one = like(cv)
    one.poly([(6, 22), (13, 23), (14, 32), (10, 30), (6, 33)], BRASS[2]).poly([(6, 22), (9, 22), (9, 31), (6, 33)], BRASS[3])
    over(cv, one)
    clump(cv, 50, 42, 4, 5, 31705)
    return ink(cv)


def spools() -> Cv:
    """얼레를 꽂아 둔 나무 통"""
    cv = Cv(42, 48)
    reel(cv, 9, 15, 4.4, 7.6, -20, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 31801)
    reel(cv, 33, 15.5, 4.4, 7.6, 22, [RED[0], RED[1], RED[2], RED[3]], 31802)
    reel(cv, 21, 13.5, 5.6, 8.6, 2, [IVORY[1], IVORY[2], IVORY[3], WHITE], 31803)
    x, y = mesh(cv.w, cv.h)
    # 통. 널과 테
    prof = np.interp(y, [27, 36, 45], [13.6, 14.6, 12.6])
    s = (x - 21) / prof
    bow = np.sqrt(np.clip(1 - s**2, 0, 1)) * 2.4
    m = (np.abs(s) <= 1) & (y >= 28) & (y <= 43 + bow)
    stave = np.abs(np.sin(np.arcsin(np.clip(s, -1, 1)) * 4.5))
    paint(cv, 4.2 - s * 2.0 - (stave < 0.16) * 1.6 + (fbm(x, y, 1.6, 7, 31804, 2) - 0.5) * 1.2, WOOD, m)
    for yy in (31, 40):
        band = m & (np.abs(y - yy - bow * 0.9) < 1.1)
        paint(cv, 3.0 - s * 1.6, [DIRT[1], PAPER[0], PAPER[1], PAPER[2], PAPER[3]], band)
    one = like(cv)
    one.oval(7, 25, 29, 7, DIRT[4]).oval(9, 26, 25, 5, INK)
    keep = np.array(one.im)
    # 통의 앞쪽 테두리만 얼레 앞을 지난다
    keep[(y < 28.5)] = 0
    one.im = Image.fromarray(keep, "RGBA")
    over(cv, one)
    # 풀려 내린 실
    thread(cv, [(24, 17), (29, 26), (28, 33), (31, 38), (27, 41)], WHITE, INK)
    return ink(cv)


def windsock() -> Cv:
    """색동 바람자루. 바람을 가득 안아 곧게 뻗었고 끝에 댕기가 휘날린다"""
    cv = Cv(54, 62)
    cane(cv, 8, 57, 8, 5, 1.9)
    cairn(cv, 8, 59, 8, 31900)
    clump(cv, 15, 59, 5, 6, 31901)
    # 끝에서 갈라져 나부끼는 댕기
    for pts, c in (([(36, 14), (42, 11), (46, 14), (51, 11)], BLUES), ([(37, 20), (42, 22), (46, 19), (51, 21)], GOLD), ([(36, 17), (41, 16), (46, 17), (50, 16)], REDS)):
        streamer(cv, pts, (c,), 1.0, 9)
    x, y = mesh(cv.w, cv.h)
    mid = 15 + np.sin((x - 10) * 0.16) * 1.6
    half = np.interp(x, [10, 24, 39], [9.4, 7.6, 5.0])
    v = (y - mid) / half
    m = (np.abs(v) <= 1) & (x >= 11) & (x <= 38 + np.sin(y * 1.4))
    fold = np.sin(v * 5 + x * 0.12) * 0.35
    one = like(cv)
    for k, ramp in enumerate((REDS, GOLD, GREEN, WHITES, BLUES, PINK)):
        full = [*ramp]
        tint(one, clean(np.clip(np.floor(1.9 - v * 1.2 + fold), 0, 2)), full, m & (np.floor((x + v * v * 1.4 - 11) / 4.9) == k))
    over(cv, one)
    # 입의 대나무 테와 속
    one = like(cv)
    one.oval(8, 5, 7, 20, PAPER[2]).oval(9, 7, 5, 16, LACQ[0]).rect(9, 7, 1, 8, PAPER[3])
    over(cv, one)
    one = like(cv)
    one.line([(9, 4), (11, 7)], IVORY[3]).line([(9, 26), (11, 23)], IVORY[3])
    over(cv, one)
    # 장대 끝의 바람을 읽는 새
    one = like(cv)
    one.grid(3, 0, ["...bb.....", "..bBbb..b.", "ybbbbbbbb.", "..bwwbb...", "...bb....."], {"b": BLUE[2], "B": WHITE, "y": BRASS[2], "w": BLUE[4]})
    over(cv, one)
    cv.im = cv.shift(0, 1).im
    return ink(cv)


LIMBS = (
    [(24, 72, 6.6), (23, 58, 5.2), (27, 46, 4.4), (33, 35, 3.6), (41, 27, 2.6), (52, 21, 1.6), (62, 19, 0.9)],
    [(27, 46, 3.6), (21, 35, 2.8), (20, 24, 2.0), (25, 13, 1.3), (33, 7, 0.8)],
    [(23, 52, 2.8), (13, 43, 2.0), (9, 33, 1.4), (12, 24, 0.8)],
    [(34, 34, 2.2), (47, 36, 1.7), (57, 33, 1.0), (63, 34, 0.7)],
    [(20, 27, 1.6), (31, 21, 1.1), (39, 14, 0.7)],
    [(41, 27, 1.5), (46, 17, 1.0), (54, 10, 0.7)],
    [(21, 18, 1.0), (15, 11, 0.7)],
    [(47, 36, 1.1), (54, 42, 0.7)],
)


def tree() -> Cv:
    """연이 잔뜩 걸린 앙상한 나무. 바람에 밀려 가지가 모두 한쪽으로 뻗었다"""
    cv = Cv(68, 78)
    one = like(cv)
    for a, b in (((22, 70), (11, 75)), ((26, 70), (37, 75)), ((24, 70), (22, 76))):
        tube(one, [(*a, 3.4), (*b, 1.4)], BARK, 32000, 1.0)
    for i, limb in enumerate(reversed(LIMBS)):
        part = like(cv)
        tube(part, smooth(limb, 6), BARK, 32001 + i, 1.2)
        over(one, part, HAIR[0])
    over(cv, one)
    # 옹이
    cv.grid(21, 55, [".kk.", "kaak", "kaak", ".kk."], {"k": HAIR[0], "a": LACQ[0]})
    # 걸린 연들
    streamer(cv, [(53, 34), (56, 42), (52, 48), (57, 54), (54, 60)], (REDS, WHITES, GOLD), 1.1, 4)
    shield(cv, 50, 28, 7.4, 9.4, 16, BLUES, REDS, BLUES)
    streamer(cv, [(24, 19), (28, 25), (24, 30), (29, 34)], (BLUES, GOLD), 1.0, 4)
    ray(cv, 25, 11, 8.4, 8.0, -14, (REDS, GOLD, BLUES, GREEN))
    streamer(cv, [(10, 40), (6, 47), (11, 52), (8, 59)], (GREEN, WHITES), 1.0, 4)
    ray(cv, 11, 32, 7.4, 7.6, 12, (WHITES, BLUES, REDS, REDS))
    streamer(cv, [(58, 13), (62, 11), (64, 15)], (GOLD, REDS), 0.8, 3)
    ray(cv, 54, 8, 5.4, 5.6, 30, (GREEN, WHITES, GOLD, REDS))
    # 가지에 감긴 줄
    thread(cv, [(33, 35), (36, 42), (33, 50), (38, 56)], IVORY[3], INK)
    clump(cv, 12, 76, 6, 6, 32010)
    clump(cv, 38, 76, 6, 7, 32011)
    return ink(cv)


def lamp(k: int) -> Cv:
    """볕을 받아 반짝이는 바람개비 등. 한가운데의 등이 하루 내 꺼지지 않는다"""
    cv = Cv(38, 58)
    x, y = mesh(cv.w, cv.h)
    cane(cv, 19, 54, 19, 20, 1.8)
    cairn(cv, 19, 55, 9, 32100)
    # 장대에 맨 댕기
    for pts, c in (([(20, 36), (26, 38 + k), (30, 36), (34, 39 - k)], REDS), ([(20, 37), (25, 42 - k), (30, 42), (33, 45 + k)], BLUES)):
        streamer(cv, pts, (c,), 1.0, 9)
    one = like(cv)
    one.rect(17, 34, 5, 4, BRASS[2]).rect(17, 34, 2, 4, BRASS[3])
    over(cv, one)
    # 여섯 날개
    cx, cy, rad = 18.5, 18.0, 15.6
    ang = (np.degrees(np.arctan2(y - cy, x - cx)) + (30 if k else 0)) % 360
    r = np.hypot(x - cx, y - cy)
    sec, f = np.floor(ang / 60).astype(int), (ang % 60) / 60
    one = like(cv)
    for i, ramp in enumerate((REDS, GOLD, BLUES, REDS, GOLD, BLUES)):
        part = like(cv)
        # 앞날은 곧고 뒷날은 안으로 말린다
        m = (sec == i) & (r < rad * (1.0 - f**1.5 * 0.62)) & (f < 0.93)
        # 말린 쪽이 볕을 받는다
        lev = np.where(f < 0.42, 1.1, 2.4) - (r > rad * 0.86) * 0.4 - (f > 0.80) * 1.3
        tint(part, lev, ramp, m)
        over(one, part)
    over(cv, one)
    # 등
    d = np.hypot(x - cx, y - cy)
    paint(cv, 4.9 - d * (0.52 if k else 0.66), [FOX[1], FIRE[2], FIRE[3], FIRE[4], WHITE], d < 5.6)
    ink(cv)
    # 볕이 맺힌 자리. 외곽선을 두르면 별 모양 물건으로 보인다
    for a, b, s in (((5, 7, 2), (32, 26, 1)) if k == 0 else ((30, 5, 2), (7, 29, 1))):
        cv.dots([(a + i, b) for i in range(-s, s + 1)] + [(a, b + i) for i in range(-s, s + 1)], FIRE[4]).px(a, b, WHITE)
    return cv


def swirl(cv: Cv, cx: float, cy: float, r: float, turn: float, c: str, lit: str | None = None) -> None:
    """돌에 새긴 구름무늬"""
    pts = []
    for i in range(60):
        t = i / 59
        a = turn + t * 9.0
        pts.append((cx + math.cos(a) * r * (1 - t * 0.86), cy + math.sin(a) * r * (1 - t * 0.86)))
    if lit:
        cv.line([(round(a) + 1, round(b) + 1) for a, b in pts], lit)
    cv.line([(round(a), round(b)) for a, b in pts], c)


def coil(cv: Cv, cx: float, foot: float, rx: float, n: int) -> None:
    """사려 놓은 굵은 줄"""
    ry = rx * 0.34
    for i in range(n):
        ring = [(cx + (i % 2) * 1.5 + math.cos(a) * (rx - i * 1.2), foot - ry - 2 - i * 5 + math.sin(a) * ry) for a in np.linspace(0, 2 * math.pi, 40)]
        one = like(cv)
        one.poly([(round(a), round(b)) for a, b in ring], DIRT[0])
        cv.paste(one, 0, 0)
        braid(cv, ring, 2.8, twist=6, ramp=COTTON)


def seat() -> Cv:
    """용을 매어 둔 돌 말뚝. 왕이 가운데를 가리므로 구름과 줄은 높은 데에, 얼레와 연은 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 말뚝. 윗면을 비스듬히 쪼아 낸 바윗돌이다
    n = fbm(x, y, 9, 9, 32200, 3) - 0.5
    left = np.interp(y, [42, 74, 96, 120, 142], [50, 46, 44, 40, 36]) + n * 4
    right = np.interp(y, [42, 74, 96, 120, 142], [101, 103, 105, 110, 115]) + n * 4
    crown = np.interp(x, [44, 50, 58, 74, 94, 101, 106], [66, 54, 45, 42, 50, 57, 70]) + n * 4
    body = (x >= left) & (x <= right) & (y >= crown) & (y <= 142)
    s = (x - left) / (right - left)
    lev, edge = facets(x + n * 8, y + x * 0.12, 19, 26, 32201, 1.0, 1.3)
    lev = lev + 2.6 - s * 3.4 + np.interp(y, [46, 60, 142], [1.0, 0.2, -0.9])
    lev = np.where(edge < 0.03, np.minimum(lev, 1.5), lev)
    # 하늘을 보는 윗면
    lev = np.where((y - crown < 9 - np.abs(x - 76) * 0.16), np.maximum(lev, 5.2 - np.clip((x - 78) / 20, 0, 1) * 1.6 + n * 2), lev)
    paint(cv, lev, CRAG, body)
    # 새긴 구름무늬
    swirl(cv, 72, 64, 6.5, 1.0, NIGHT[1], SKIN[3])
    swirl(cv, 86, 122, 9, 2.4, NIGHT[4])
    # 오래 쓸려 파인 자국
    for px, py, ln in ((48, 76, 10), (92, 72, 8), (90, 108, 9), (50, 108, 7)):
        cv.line([(px, py), (px + ln, py + 1)], NIGHT[1]).line([(px, py + 1), (px + ln, py + 2)], ROCK[5])
    # 하늘로 솟은 줄. 팽팽하다
    braid(cv, [(98, 88), (103, 74), (104, 58), (101, 40), (96, 22)], 3.6, twist=8, ramp=COTTON)
    # 감긴 줄
    for i, yy in enumerate((101, 95, 89, 83)):
        lo, hi = 43 - i * 0.2, 105 - i * 0.6
        arc = [(lo - 1 + (hi - lo + 2) * t, yy - i % 2 + 5.0 * math.sin(math.pi * t) - 1) for t in np.linspace(0, 1, 26)]
        braid(cv, arc, 3.3, twist=8, ramp=COTTON)
    # 매듭과 색동 헝겊
    for px, pts, c in ((58, [(58, 100), (54, 108), (58, 114), (54, 122)], REDS), (62, [(62, 101), (64, 110), (61, 117), (65, 126)], BLUES), (66, [(66, 101), (71, 108), (70, 115), (74, 120)], GOLD)):
        streamer(cv, pts, (c,), 1.8, 40)
    ball(cv, 62, 98, 7, 5.6, COTTON, 32210, 0.6, 0.8)
    cv.line([(58, 99), (62, 95), (66, 99)], PAPER[0])
    # 줄이 사라지는 구름
    top = like(cv)
    puffs = [(37, 30, 6), (143, 30, 6),(47, 26, 9), (136, 25, 9.5), (63, 20, 13), (119, 18, 13), (90, 17, 15.5), (107, 27, 9), (76, 29, 8.5), (126, 31, 6), (55, 31, 6.5), (92, 31, 6)]
    billow(top, puffs, CLOUD, 32220, 0.10, 0.92, 36)
    over(cv, top, NIGHT[3])
    # 말뚝 어깨에 걸린 조각구름
    top = like(cv)
    billow(top, [(30, 62, 6), (39, 57, 8), (52, 58, 7.5), (45, 63, 8), (61, 63, 5.5), (22, 65, 4)], CLOUD, 32221, 0.12, 0.9, 68)
    over(cv, top, NIGHT[3])
    # 말뚝 발치의 억새
    for px, ln, lean in ((99, 27, 0.35), (111, 26, 0.95), (102, 35, 0.60), (108, 31, 0.80), (105, 38, 0.45)):
        silver(cv, px, 143, ln, lean, PLUME, GRASS[4], GRASS[0], 0.9)
    # 곁에 세워 둔 커다란 얼레와 기대 놓은 방패연
    reel(cv, 133, 108, 13, 18, 12, [IVORY[1], IVORY[2], IVORY[3], WHITE], 32230)
    thread(cv, [(120, 116), (114, 126), (118, 136), (126, 140), (138, 139)], IVORY[3], INK)
    coil(cv, 26, 144, 21, 3)
    streamer(cv, [(24, 118), (32, 126), (28, 133), (36, 139)], (REDS, WHITES, GOLD), 1.5, 5)
    shield(cv, 18, 100, 13, 17, -11, REDS, BLUES, REDS)
    for a, b, k in ((44, 144, 7), (76, 145, 9), (108, 144, 8), (146, 144, 6)):
        clump(cv, a, b, k, 9, 32240 + a)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"kites0": kites(0), "kites1": kites(1), "rack": rack(), "spools": spools(), "windsock": windsock(), "tree": tree(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SUN = (112, 68)


def crest() -> np.ndarray:
    """언덕의 마루. 가운데가 봉긋하다"""
    xs = np.arange(BW, dtype=float)
    return np.round(107 - 5 * np.exp(-(((xs - 206) / 90) ** 2)) + (fbm(xs, xs * 0, 34, 1, 33001, 2) - 0.5) * 3)


def sky(cv: Cv) -> None:
    """맑은 설날 아침. 위는 푸르고 해가 뜨는 산자락은 살구빛이다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 90, 5, 33010, 3) - 0.5
    warm = np.exp(-(((x - SUN[0]) / 150) ** 2)) * 13
    v = y + n * 20 + warm
    lay(cv, clean(np.where(y < 4, 0, sum((v > c).astype(float) for c in (40, 64, 79))), 3), [BLUE[3], BLUE[4], STEEL[4], GLOW], y < 112)
    d = np.hypot(x - SUN[0], (y - SUN[1]) * 1.05)
    glow = d + n * 14
    lay(cv, x * 0, [GLOW], clean((glow < 34).astype(float), 2) > 0)
    lay(cv, x * 0, [FIRE[4]], clean((glow < 23).astype(float), 2) > 0)
    lay(cv, np.clip(np.floor((d - 9) / 2.6), 0, 1), [WHITE, FIRE[4]], d < 14)
    lay(cv, x * 0, [WHITE], d < 13)


def range_(cv: Cv, pts: Sequence[Pt], seed: int, rough: float, cols: tuple[str, str, str], mist: float) -> None:
    """겹겹의 둥근 산줄기 한 겹. cols는 볕 받은 비탈, 몸, 골짜기의 안개"""
    x, y = mesh(BW, BH)
    a, b = zip(*pts)
    line = np.interp(np.arange(BW), a, b)
    k = np.hanning(19) / np.hanning(19).sum()
    line = np.convolve(np.pad(line, 9, mode="edge"), k, "valid")
    line = np.round(line + (fbm(x, x * 0, 12, 1, seed, 3)[0] - 0.5) * rough)[None, :]
    dep = y - line
    # 능선에서 갈라져 내려오는 산등. 해 쪽 비탈이 밝다
    spur = np.sin((x + dep * 0.55) * 0.16 + fbm(x, y, 30, 40, seed + 1, 2) * 7) + (fbm(x + dep * 0.5, y, 7, 11, seed + 2, 2) - 0.5) * 1.6
    lev = np.where((spur > 0.25) | (dep < 1.2), 0, 1)
    lev = np.where(dep + (fbm(x, y, 26, 4, seed + 3, 2) - 0.5) * 12 > mist, 2, lev)
    lay(cv, clean(lev.astype(float), 3), list(cols), dep >= 0)


def cottage(cv: Cv, x: int, foot: int, s: int = 0) -> None:
    """조그만 초가집"""
    if s:
        cv.grid(x, foot - 11, [
            "......lllll......",
            "....lltttttmm....",
            "...lttttttttmm...",
            "..lttrttttrttmm..",
            ".ltttttttttttmmd.",
            "ltttrttttrttttmdd",
            ".dddddddddddddddd",
            "..wwwwwwwwwwwwa..",
            "..wwkkwwwoowwwa..",
            "..wwkkwwwoowwwa..",
            "..wwkkwwwwwwwwa..",
            "..bbbbbbbbbbbbb..",
        ], ROOF)
        return
    cv.grid(x, foot - 7, ["...llll....", ".llttttmm..", "lttrttrtmmd", ".dddddddddd", "..wwwwwwa..", "..wkwwowa..", "..wkwwwwa..", "..bbbbbbb.."], ROOF)


ROOF = {"l": PAPER[3], "t": PAPER[1], "r": PAPER[0], "m": DIRT[3], "d": DIRT[1], "w": IVORY[3], "a": NIGHT[4], "k": DIRT[1], "o": BRASS[2], "b": ROCK[3]}


def willow(cv: Cv, x: int, foot: int, s: float) -> None:
    """버들골의 버드나무. 물오른 가지가 연둣빛으로 늘어졌다"""
    one = like(cv)
    one.rect(x, foot - round(12 * s), 2, round(12 * s), DIRT[1]).px(x, foot - 4, DIRT[3])
    r = rng(33100 + x)
    for i in range(round(15 * s)):
        a = x + 1 + (i / (15 * s) - 0.5) * 22 * s
        top = foot - 20 * s + ((a - x) / (11 * s)) ** 2 * 6 * s
        ln = r.uniform(9, 15) * s
        for j in range(round(ln)):
            c = LEAF[4] if (i + j // 4) % 3 == 0 and j < ln * 0.7 else GRASS[5] if (i + j // 3) % 2 else LEAF[3]
            one.px(round(a + j * 0.10), round(top + j), c).px(round(a + j * 0.10) + 1, round(top + j), LEAF[3] if a > x else c)
    cv.paste(one, 0, 0)


def village(cv: Cv) -> None:
    """언덕 아래의 버들골. 들과 개울, 초가지붕과 아침밥 짓는 연기"""
    x, y = mesh(BW, BH)
    # 겨울 들. 볕이 드는 논둑이 비스듬히 지난다
    n = fbm(x, y, 22, 2.2, 33110, 2)
    m = y >= 91 + (fbm(x, x * 0, 30, 1, 33111, 2) - 0.5) * 4
    lay(cv, clean(np.clip(np.floor(n * 4.4 - 0.7), 0, 2), 2), [TEAL[2], GRASS[5], PAPER[2]], m & (y < 114))
    # 개울
    for i in range(150):
        t = i / 149
        px, py = 262 + 150 * t, 96 + 3.4 * math.sin(t * 7) + t * 4
        cv.rect(round(px), round(py), 2, 2, BLUE[4]).px(round(px), round(py), WHITE if i % 7 < 3 else STEEL[4])
    willow(cv, 351, 101, 1.0)
    for a, b, s in ((290, 95, 0), (318, 93, 0), (372, 95, 0), (394, 96, 0), (303, 101, 0), (326, 103, 1), (366, 105, 1), (284, 104, 0)):
        cottage(cv, a, b, s)
    willow(cv, 312, 107, 0.7)
    # 굴뚝 연기도 바람을 따라 눕는다
    for a, b in ((299, 87), (340, 91), (381, 93)):
        # 가는 선으로 그으면 번개로 보이므로 덩이를 점점 키워 잇는다
        for j, (dx, dy, q) in enumerate(((0, 0, 2), (1, -2, 2), (1, -4, 3), (3, -6, 3), (6, -8, 4), (10, -9, 3), (13, -11, 3))):
            cv.oval(a + dx, b + dy - q // 2, q + (j > 3), q, STEEL[4]).px(a + dx + 1, b + dy - q // 2, WHITE)


BACK = [(172, 46, 11), (186, 41, 12.5), (201, 32, 13), (216, 27, 13), (231, 33, 13), (244, 45, 12.5), (258, 53, 12), (272, 48, 12), (285, 36, 12), (298, 28, 11.5), (312, 30, 11), (325, 40, 10.5), (338, 48, 9.5), (351, 47, 8.5), (362, 38, 7.4), (372, 29, 6), (383, 24, 4.6), (393, 24, 3.4), (401, 28, 2.2)]


def cloud_dragon(cv: Cv) -> None:
    """용의 등처럼 굽이치는 구름. 허리에 굵은 줄이 묶여 언덕의 말뚝에 매였다"""
    big = like(cv)
    r = rng(33200)
    # 등줄기에 솟은 갈기 구름. 바람에 뒤로 쓸린다
    for i, ((a, b, s), (a2, b2, _)) in enumerate(zip(BACK, BACK[1:])):
        ux, uy = a2 - a, b2 - b
        ln = math.hypot(ux, uy)
        nx, ny = uy / ln, -ux / ln
        for q in (0.0, 0.5):
            px, py = a + ux * q + nx * s * 0.86, b + uy * q + ny * s * 0.86
            tip = (px + nx * s * 0.62 + 5, py + ny * s * 0.62)
            tube(big, [(px, py, s * 0.36), (*tip, 0.8)], [NIGHT[4], BLUE[4], STEEL[4], WHITE], 33201 + i, 0.2)
    # 몸통
    # 뭉게구름 덩이만 이으면 구슬 목걸이로 보인다. 몸을 한 덩이로 칠하고 비늘과 배의 결을 옅게 새긴다
    path = smooth([(a, b, s) for a, b, s in BACK], 8)
    x, y = mesh(BW, BH)
    best, side, run, at = np.full(x.shape, 9.0), np.zeros(x.shape), np.zeros(x.shape), 0.0
    for (x0, y0, r0), (x1, y1, r1) in zip(path, path[1:]):
        vx, vy = x1 - x0, y1 - y0
        ln = max(math.hypot(vx, vy), 1e-6)
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / ln**2, 0, 1)
        ex, ey, rad = x - x0 - vx * t, y - y0 - vy * t, r0 + (r1 - r0) * t
        d = np.hypot(ex, ey) / rad
        near = d < best
        # side는 등이 -1, 배가 1이다
        side, run, best = np.where(near, (ey * vx - ex * vy) / ln / rad, side), np.where(near, at + t * ln, run), np.where(near, d, best)
        at += ln
    puff = fbm(x, y, 9, 8, 33221, 2) - 0.5
    m = best + np.abs(np.sin(run * 0.30)) * 0.09 * (side > 0) + puff * 0.12 < 1
    lev = 4.5 - np.clip(side + 0.35, 0, 2) * 2.3 + puff * 2.6 - np.clip(best - 0.7, 0, 1) * (side > -0.2) * 1.5
    row = np.floor((side + 1) * 3.2)
    u, q = (run / 7 + (row % 2) * 0.5) % 1 - 0.5, (side + 1) * 3.2 % 1
    scale = (np.abs(np.hypot(u * 1.9, q * 0.95) - 0.80) < 0.13) & (side < 0.25) & (side > -0.86) & (run < at - 26)
    plate = (side > 0.42) & (run % 5 < 1.1) & (run < at - 20)
    body = like(cv)
    paint(body, np.where(scale | plate, lev - 1.2, lev), CLOUD, clean(m.astype(float), 2) > 0, None)
    over(big, body, BLUE[4])
    # 배 아래로 풀려 나가는 구름
    for i, (a, b, s) in enumerate(((190, 57, 4.6), (240, 62, 4.4), (272, 62, 4.6), (330, 56, 4.6), (352, 56, 4.0))):
        wisp = like(cv)
        billow(wisp, [(a - 7, b + 1, s * 0.7), (a + 8, b + 1, s * 0.75), (a - 2, b - 1, s), (a + 4, b, s * 0.8)], CLOUD, 33222 + i, 0.06, 0.86)
        over(big, wisp, BLUE[4])
    # 다리 넷. 뭉실한 발끝에 발톱 구름 셋
    for a, b, dx in ((204, 48, -9), (228, 48, 8), (292, 52, -8), (314, 48, 9)):
        leg = like(cv)
        billow(leg, [(a, b, 6.6), (a + dx * 0.5, b + 7, 5.4), (a + dx * 0.9 - 4, b + 13, 2.8), (a + dx * 0.9 + 4, b + 13, 2.8), (a + dx * 0.9, b + 14, 3.0)], CLOUD, 33230, 0.02)
        over(big, leg, NIGHT[4])
    # 머리. 해를 바라보며 느긋하게 눈을 감았다
    for horn in ([(170, 27, 2.6), (177, 17, 2.0), (187, 11, 1.4), (196, 11, 0.8)], [(178, 17, 1.6), (177, 9, 0.8)], [(163, 27, 2.4), (164, 17, 1.8), (170, 9, 0.9)]):
        one = like(cv)
        tube(one, smooth(horn, 6), [NIGHT[4], BRASS[2], BRASS[3], GLOW], 33240, 0.2)
        over(big, one, NIGHT[4])
    for i, (a, b, s) in enumerate(((184, 30, 6.4), (190, 39, 7.0), (188, 50, 6.4), (180, 57, 5.4))):
        one = like(cv)
        tube(one, smooth([(a - 8, b, s * 0.8), (a + 4, b - 2, s), (a + 14, b - 6, 1.0)], 5), [BLUE[4], STEEL[4], WHITE, WHITE], 33245 + i, 0.2)
        over(big, one, NIGHT[4])
    head = like(cv)
    billow(head, [(173, 40, 12), (164, 38, 11), (166, 46, 9.5), (154, 45, 8), (146, 47, 7.4), (140, 45.5, 6.4), (150, 51, 6)], CLOUD, 33250, 0.10, 0.92)
    over(big, head, NIGHT[4])
    # 눈썹, 감은 눈, 콧구멍, 입
    big.line([(156, 34), (160, 31), (167, 32)], BLUE[3], 2)
    big.line([(156, 39), (159, 42), (163, 42), (167, 39)], NIGHT[2], 2)
    big.oval(138, 42, 3, 3, NIGHT[3])
    big.line([(137, 51), (144, 54), (153, 54), (161, 50), (164, 46)], NIGHT[3])
    big.rect(158, 46, 4, 2, ROSE[2])
    # 바람에 날리는 긴 수염
    for pts in ([(140, 48, 1.3), (134, 55, 1.2), (138, 62, 1.0), (148, 63, 0.9), (156, 67, 0.7)], [(143, 50, 1.2), (146, 58, 1.0), (156, 59, 0.9), (164, 63, 0.7)]):
        one = like(cv)
        tube(one, smooth(pts, 6), [BRASS[2], BRASS[3], GLOW], 33260, 0.1)
        over(big, one, NIGHT[4])
    lay(cv, np.zeros((BH, BW)), [NIGHT[4]], alpha(big.copy().outline()) & ~alpha(big))
    cv.paste(big, 0, 0)


def tether(cv: Cv) -> None:
    """구름의 허리를 묶고 언덕으로 내려온 굵은 줄과 돌 말뚝"""
    for a, b, tw in (((256, 41), (252, 65), 6), ((261, 41), (257, 66), 6)):
        mid = ((a[0] + b[0]) / 2 + 3.4, (a[1] + b[1]) / 2)
        braid(cv, [a, mid, b], 1.9, NIGHT[2], tw, COTTON)
    ball(cv, 254, 66, 4.2, 3.6, COTTON, 33300, 0.6, 0.6, NIGHT[2])
    braid(cv, [(253, 69), (247, 79), (236, 90), (222, 98)], 1.7, NIGHT[2], 6, COTTON)
    x, y = mesh(BW, BH)
    left, right = np.interp(y, [73, 90, 112], [206, 204, 200]), np.interp(y, [73, 90, 112], [226, 227, 232])
    crown = np.interp(x, [203, 206, 210, 215, 223, 227], [83, 77, 73, 72, 77, 82])
    m = (y >= crown) & (y <= 112 + np.sin(x * 0.9)) & (x >= left) & (x <= right)
    s = (x - left) / (right - left)
    lev = 6.4 - s * 4.8 - (y - 73) / 34 + (fbm(x, y, 5, 6, 33301, 2) - 0.5) * 2.6
    paint(cv, np.where(y - crown < 3.4 - s * 2, np.maximum(lev, 5.4 - s), lev), CRAG, m, NIGHT[1])
    swirl(cv, 213, 85, 3.6, 0.4, NIGHT[1])
    for a, ln in ((199, 4), (204, 5), (224, 5), (229, 4)):
        for j in range(ln):
            cv.px(a + round(j * j * 0.16), 113 - j, GRASS[3] if j < 2 else GRASS[4])
    for i, yy in enumerate((101, 97, 93)):
        braid(cv, [(204, yy - 1), (210, yy + 1), (217, yy + 1.6), (224, yy + 1), (227, yy - 1)], 1.7, NIGHT[2], 6, COTTON)


def flyer(cv: Cv, x: int, foot: int, fur: Sequence[str], coat: Sequence[str], ears: int) -> None:
    """설빔을 입고 연을 올려다보는 이웃. 두 손으로 얼레를 쥐었다"""
    one = Cv(18, 22)
    tall = (["..f...f...", ".fff.fff.."], [".f.....f..", ".ff...ff.."], ["..f..f....", "..fi.fi..."])[ears]
    one.grid(2, 1, [*tall, "..fffffff.", ".fffffffff", ".fkfffkfff", ".wwwfffff.", "..wkwffff.", "..cccccc..", ".ccCcccccw", "wwcCccccww", "..cCcccc..", "..bbbbbb..", "..pp..pp..", "..kk..kk.."],
             {"f": fur[1], "i": ROSE[2], "k": INK, "w": fur[2], "c": coat[1], "C": coat[2], "b": coat[0], "p": IVORY[3]})
    one.rect(1, 9, 3, 5, DIRT[4]).rect(1, 10, 3, 3, IVORY[3])
    one.outline(NIGHT[0])
    paste_in(cv, one, x - 8, foot - 15)


def sky_kites(cv: Cv) -> None:
    """하늘에 뜬 크고 작은 연. 멀수록 작다"""
    # 줄부터 긋는다
    for pts in ([(92, 34), (106, 74), (142, 104)], [(424, 26), (416, 70), (386, 104)], [(128, 18), (138, 66), (166, 104)]):
        thread(cv, pts, WHITE)
    streamer(cv, [(90, 40), (97, 47), (92, 54), (100, 60)], (REDS, WHITES, BLUES), 1.0, 4, NIGHT[2])
    streamer(cv, [(95, 40), (102, 45), (101, 51), (107, 54)], (GOLD, GREEN), 1.0, 4, NIGHT[2])
    shield(cv, 90, 27, 11, 14, 12, REDS, BLUES, REDS, NIGHT[1])
    streamer(cv, [(129, 20), (136, 24), (135, 30), (142, 33)], (BLUES, GOLD), 0.8, 3, NIGHT[2])
    ray(cv, 127, 15, 7.4, 7.4, 16, (GOLD, REDS, GREEN, BLUES), NIGHT[1])
    streamer(cv, [(426, 33), (434, 40), (429, 47), (438, 53)], (REDS, GOLD, BLUES, WHITES), 1.1, 4, NIGHT[2])
    ray(cv, 424, 22, 12, 12.5, 14, (WHITES, REDS, BLUES, GOLD), NIGHT[1])
    streamer(cv, [(382, 63), (387, 67), (385, 72), (390, 75)], (GOLD, REDS), 0.7, 3, NIGHT[2])
    shield(cv, 380, 56, 5.6, 7.2, 10, BLUES, GOLD, BLUES, NIGHT[1])
    streamer(cv, [(343, 72), (347, 75), (346, 79)], (REDS, WHITES), 0.6, 3, NIGHT[2])
    ray(cv, 342, 68, 5.0, 5.0, 12, (REDS, GOLD, BLUES, WHITES), NIGHT[1])
    for a, b, c in ((292, 77, REDS), (312, 72, BLUES), (364, 76, GOLD)):
        cv.grid(a, b, [".r.", "rRr", ".r.", ".w.", "..w"], {"r": c[1], "R": c[2], "w": IVORY[3]})


def clouds(cv: Cv) -> None:
    """뭉게구름. 아랫면이 푸르게 그늘진다"""
    for i, (px, py, s) in enumerate(((40, 58, 1.0), (150, 78, 0.5), (438, 74, 1.0), (346, 14, 0.55), (46, 14, 0.6), (262, 80, 0.45))):
        one = like(cv)
        billow(one, [(px - 27 * s, py - 1 * s, 6 * s), (px + 28 * s, py - 1 * s, 6 * s), (px - 16 * s, py - 6 * s, 10 * s), (px + 17 * s, py - 6 * s, 9 * s), (px - 3 * s, py - 11 * s, 12 * s), (px + 8 * s, py - 3 * s, 9 * s), (px - 10 * s, py - 1 * s, 8 * s)], [BLUE[4], PURPLE[4], GLOW, WHITE, WHITE], 33400 + i, 0.10, 0.86, py + 2 * s)
        cv.paste(one, 0, 0)


def ground(cv: Cv) -> None:
    """마른 풀 언덕. 바람 지나간 자리가 비단결처럼 갈리고, 싸우는 가운데는 밟혀 조용하다"""
    x, y = mesh(BW, BH)
    top = crest()[None, :]
    land = y >= top
    d = np.maximum(y - 66, 1)
    u, v = (x - 214) / d * 100, 9000 / d
    n = fbm(u, v, 30, 5.0, 33501, 3) - 0.5
    fine = fbm(u - v * 0.4, v, 20, 1.4, 33502, 3) - 0.5
    lay(cv, x * 0, [PAPER[0]], land)
    # 바깥의 풀밭. 볕 받은 결과 푸른 그늘 결이 번갈아 눕는다
    ring = np.hypot((x - 240) / 196, (y - 178) / 58) + n * 0.42
    out = land & (ring > 0.94)
    wave = np.sin((u * 0.030 + v * 0.42) + n * 7)
    lay(cv, x * 0, [DIRT[4]], clean((out & (wave + fine * 2.4 > 0.42)).astype(float), 3) > 0)
    lay(cv, x * 0, [PAPER[2]], clean((out & (wave + fine * 2.6 > 1.12)).astype(float), 2) > 0)
    lay(cv, x * 0, [GRASS[5]], clean((out & (wave + fine * 2.4 < -0.10)).astype(float), 3) > 0)
    lay(cv, x * 0, [GRASS[4]], clean((out & (wave + fine * 2.4 < -0.74)).astype(float), 3) > 0)
    lay(cv, x * 0, [GRASS[3]], clean((out & (wave + fine * 2.6 < -1.24)).astype(float), 2) > 0)
    # 마루의 볕
    lay(cv, x * 0, [PAPER[3], PAPER[2]][:1], land & (y < top + 1.5))
    lay(cv, x * 0, [PAPER[2]], land & (y >= top + 1.5) & (y < top + 4 + n * 9))
    # 가운데 밟힌 자리
    yard = clean((land & (ring <= 0.94)).astype(float), 3) > 0
    lay(cv, x * 0, [DIRT[4]], yard)
    lay(cv, x * 0, [PAPER[1]], clean((yard & (fine > 0.05)).astype(float), 3) > 0)
    lay(cv, x * 0, [DIRT[5]], clean((yard & (fine > 0.20)).astype(float), 2) > 0)
    lay(cv, x * 0, [SKIN[2]], clean((yard & (fine < -0.16)).astype(float), 2) > 0)
    # 말뚝으로 오르는 오솔길. 마당에 닿기 전에 흩어진다
    t = np.clip((y - top) / 30, 0, 1)
    mid, half = 218 + 16 * np.sin(t * 3.4), 4 + t**1.3 * 17
    lane_ = land & (y < top + 30) & (np.abs(x - mid + fine * 14) < half)
    lay(cv, x * 0, [DIRT[4]], clean(lane_.astype(float), 3) > 0)
    lay(cv, x * 0, [SKIN[2]], clean((lane_ & (fine + n * 0.4 < 0.10 - t * 0.2)).astype(float), 3) > 0)
    # 밟힌 자리와 풀밭이 만나는 데의 누운 잎
    r = rng(33510)
    for _ in range(900):
        px, py = int(r.integers(0, BW - 12)), int(r.integers(112, BH - 2))
        q = ring[py, px]
        far = (py - 104) / 136
        if q < 0.86 or (0.94 < q and r.random() < 0.45):
            continue
        ln = round(3 + far * 9)
        c = ((GRASS[3], GRASS[4], GRASS[5]), (GRASS[4], DIRT[4], PAPER[2]), (GRASS[4], PAPER[1], PAPER[3]))[int(r.integers(3))]
        swept(cv, px, py, ln, c, 1 + round(far))


def bluff(cv: Cv, flip: bool) -> None:
    """화면 양 끝의 바람에 깎인 바위. 층마다 처마가 지고 억새가 눕는다"""
    w, h = 104, 160
    one = Cv(w, h)
    x, y = mesh(w, h)
    s = 33600 + flip * 50
    n = fbm(x, y, 12, 12, s, 3) - 0.5
    # 층층이 쌓인 바위: (윗선, 아랫선, 오른쪽 끝)
    slabs = [(118, 148, 78), (96, 124, 62), (74, 101, 70), (54, 80, 46), (36, 60, 54)] if not flip else [(120, 148, 82), (100, 126, 58), (80, 106, 68), (62, 86, 50)]
    for k, (a, b, reach) in enumerate(slabs):
        part = like(one)
        lip = a + (fbm(x, x * 0, 16, 1, s + 3 + k, 2) - 0.5) * 8 + np.clip(x / reach, 0, 1) ** 4 * 8
        # 아래가 파여 처마가 진다
        # 밑선이 곧으면 널빤지를 쌓은 것으로 보인다. 맨 아래 층은 땅에 묻힌다
        # 화면 끝에서 들리면 층 사이로 하늘이 새므로 바깥쪽만 들린다
        b = b + np.maximum((fbm(x, x * 0, 13, 1, s + 20 + k, 2) - 0.5) * (12 if k else 7), -8 * np.clip(x / reach - 0.3, 0, 1)) - np.clip(x / reach, 0, 1) ** 3 * (6 if k else 9)
        t = (y - lip) / np.maximum(b - lip, 1)
        edge_ = reach * (1 - np.clip(t, 0, 1) ** 2.2 * 0.20) + n * 9 - np.clip(0.22 - t, 0, 1) * 26
        m = (t >= 0) & (y <= b) & (x <= edge_)
        lev, ed = facets(x + n * 10, y - x * 0.10, 24, 17, s + 10 + k, 0.8, 1.2)
        strip = np.sin(t * 11 + x * 0.05 + n * 5) * 0.5
        lev = lev + 2.9 - t * 3.0 - np.clip((x - reach * 0.55) / (reach * 0.45), 0, 1) * 1.4 + strip
        lev = np.where(ed < 0.03, np.minimum(lev, 1.6), lev)
        lev = np.where(t < 0.10, np.maximum(lev, 5), lev)
        paint(part, lev, CRAG, m, None)
        over(one, part, NIGHT[0])
    r = rng(s + 40)
    # 억새는 층마다 두세 무리로 모은다. 고르게 세우면 울타리로 보인다
    for k, (a, b, reach) in reversed(list(enumerate(slabs))):
        if flip and k < 2:
            # 바로 앞에 연이 걸린 나무가 서므로 비워 둔다
            continue
        for c, m_ in (((0.10, 5), (0.62, 3)), ((0.44, 5),), ((0.16, 3), (0.74, 4)), ((0.30, 5),), ((0.12, 4), (0.66, 4)))[k]:
            for i in range(m_):
                px = reach * c + (i - m_ / 2) * 3.4 + r.uniform(-1, 1)
                foot = a + 5 + (max(px, 0) / reach) ** 4 * 8
                tall = (30 if i == m_ // 2 else 22) * r.uniform(0.8, 1.05) * (1 if k else 0.8)
                silver(one, px, foot, tall, r.uniform(0.35, 0.95), PLUME if i % 2 else (PAPER[0], PAPER[1], PAPER[3]), GRASS[4], GRASS[0], 0.9)
            for i in range(7):
                # 밑동의 마른 잎
                px, tall = round(reach * c + (i - 3) * 2.4), r.uniform(5, 11)
                for j in range(round(tall)):
                    one.px(px + round(j * j * 0.07), a + 5 + round((max(px, 0) / reach) ** 4 * 8) - j, (GRASS[2], GRASS[4], DIRT[4])[min(2, int(j / tall * 3))])
    one.outline(NIGHT[0])
    gx, gy = mesh(BW, BH)
    lay(cv, gx * 0, [GRASS[3]], np.hypot((gx - (BW if flip else 0)) / (slabs[0][2] + 18), (gy - 145) / 11) + (fbm(gx, gy, 9, 2, s + 41, 2) - 0.5) * 0.5 < 1)
    paste_in(cv, one.flip() if flip else one, BW - w if flip else 0, 0)


def warmth(cv: Cv, pts: Sequence[tuple[int, int, float]]) -> None:
    """등 아래 풀밭에 번진 불빛"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 13, 2.4, 33701, 3) - 0.5
    d = np.full(x.shape, 9.0)
    for gx, gy, r in pts:
        d = np.minimum(d, np.hypot((x - gx) / r, (y - gy) / (r * 0.34)))
    d = d + n
    lay(cv, clean((d < 0.62).astype(float) + (d < 0.30), 2), [PAPER[2], SKIN[3], GLOW], clean(((d < 1.0) & (y > 112)).astype(float), 3) > 0)


def standing(cv: Cv, one: Cv, x: int, foot: int) -> None:
    # 물건 발치의 푸른 그늘
    r = one.w * 0.44
    gx, gy = mesh(BW, BH)
    lay(cv, gx * 0, [GRASS[3]], np.hypot((gx - x - 5) / r, (gy - foot + 1) / (r * 0.26)) < 1)
    paste_in(cv, one, x - one.w // 2, foot - one.h + 1)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    clouds(cv)
    range_(cv, [(0, 70), (40, 64), (88, 80), (130, 76), (170, 68), (214, 78), (262, 66), (300, 74), (350, 62), (402, 76), (440, 66), (480, 72)], 33020, 5, (PURPLE[4], BLUE[4], GLOW), 17)
    range_(cv, [(0, 82), (50, 78), (110, 88), (160, 80), (206, 88), (250, 80), (310, 90), (360, 80), (420, 86), (480, 78)], 33030, 5, (BLUE[4], NIGHT[4], STEEL[4]), 13)
    village(cv)
    cloud_dragon(cv)
    sky_kites(cv)
    ground(cv)
    tether(cv)
    flyer(cv, 144, 114, ROCK_FUR, REDS, 0)
    flyer(cv, 168, 112, (PAPER[1], PAPER[2], IVORY[3]), BLUES, 1)
    flyer(cv, 388, 114, (FOX[1], FOX[2], IVORY[3]), GREEN, 2)
    warmth(cv, [(78, 172, 40), (402, 172, 40)])
    bluff(cv, False)
    bluff(cv, True)
    for name, px, foot in (("lamp0", 78, 173), ("lamp1", 402, 173), ("windsock", 28, 178), ("tree", 448, 186), ("rack", 32, 235), ("spools", 454, 236)):
        standing(cv, ps[f"{ID}_{name}"], px, foot)
    return cv


# 회색 털은 도적과 헷갈린다
ROCK_FUR = (LACQ[1], SKIN[1], IVORY[3])


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    # 이 사냥터의 몹이 아직 없으면 있는 몹을 세운다
    mine = (OUT / f"mobs_{ID}.png").exists()
    return cell(f"mobs_{ID}.png" if mine else "mobs_testroom.png", 0, k % (5 if mine else 4), 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    who = "kitedragon" if (SHEETS / "boss_kitedragon.json").exists() and (OUT / "boss_kitedragon.png").exists() else "imugi"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(33900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {p for p in WAY if not solid(*p)}
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                if (i, j) in way:
                    near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                    mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                    name = f"edge{mask}" if mask else f"path{r.integers(4)}"
                else:
                    name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("kites0", 5, 3), ("lamp0", 7, 3), ("tree", 15, 5), ("lamp1", 16, 7), ("rack", 4, 6), ("spools", 15, 9), ("windsock", 3, 9), ("rack", 12, 9), ("spools", 8, 9), ("lamp1", 8, 5), ("kites1", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(33950)
    for j in range(8):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv, half, q = Cv(BW * 2, BH), back.flip(), BW // 2
    cv.paste(half.im.crop((q, 0, BW, BH)), 0, 0).paste(back, q, 0).paste(half.im.crop((0, 0, q, BH)), q + BW, 0)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"kites0": (46, 66), "kites1": (46, 66), "rack": (58, 44), "spools": (42, 48), "windsock": (54, 62), "tree": (68, 78), "lamp0": (38, 58), "lamp1": (38, 58), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=IVORY[0])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        gather(out)
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{k}": v for k, v in PROP_SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    flat_top(back, f"bg_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
