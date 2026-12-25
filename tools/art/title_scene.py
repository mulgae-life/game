"""첫 화면 그림 묶음: 겹친 배경 네 장, 제목 글씨, 사냥터 지도, 링크 미리보기, 상징.

실행: python3 tools/art/title_scene.py [--preview 폴더]
결과: public/assets/title_*.png, worldmap.png/json, og.png, favicon2.png, icon2-180·192·512.png
- 배경 네 장은 640x440. 아래 끝을 맞춰 겹친다. 가운데 190px(x 225~415), 아래 280px 안에 볼거리를 모았다
- 빛은 달(MOON)에서 온다. 달보다 오른쪽 물건은 왼쪽이, 왼쪽 물건은 오른쪽이 밝다
"""
from __future__ import annotations

import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from mobs import Art, spline
from pix import INK, PAL, SHEETS, Cv, off_palette, preview, rgba, save
from world import fbm, lay, mesh, rng, tube

W, H = 640, 440
MOON = (276, 212, 40)
P = PAL
NIGHT, BLUE, PURPLE, VOID = P["night"], P["blue"], P["purple"], P["void"]
LEAF, TEAL, WATER, GRASS = P["leaf"], P["teal"], P["water"], P["grass"]
HAIR, ROCK, DIRT, STEEL = P["hair"], P["rock"], P["dirt"], P["steel"]
PAPER, IVORY, BRASS, FIRE = P["paper"], P["ivory"], P["brass"], P["fire"]
RED, LACQ, SKIN = P["red"], P["lacquer"], P["skin"]
WHITE, GLOW = "#ffffff", P["glow"][0]
Pt = tuple[float, float]


# ---------------------------------------------------------------- 공통

def tidy(lev: np.ndarray, passes: int = 1) -> np.ndarray:
    """상하좌우에 같은 단계가 없는 외톨이 픽셀을 이웃 가운데 값으로 바꾼다"""
    for _ in range(passes):
        p = np.pad(lev, 1, mode="edge")
        nb = np.stack([p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1]])
        lone = (nb != lev).all(0)
        lev = np.where(lone, np.sort(nb, 0)[2], lev)
    return lev


def arr(cv: Cv) -> np.ndarray:
    return np.array(cv.im)


def solid(cv: Cv) -> np.ndarray:
    return arr(cv)[:, :, 3] > 0


def put(cv: Cv, mask: np.ndarray, c: str) -> None:
    a = arr(cv)
    a[mask] = rgba(c)
    cv.im = Image.fromarray(a, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)


def moved(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """마스크를 옮긴다. 빈 곳은 거짓"""
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def curve(xs: Sequence[float], ys: Sequence[float], x: np.ndarray) -> np.ndarray:
    """점들을 부드럽게 잇는 높이 곡선"""
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
    a, b = np.array(xs, float), np.array(ys, float)
    t = np.clip((x - a[i]) / (a[i + 1] - a[i]), 0, 1)
    t = t * t * (3 - 2 * t)
    return b[i] * (1 - t) + b[i + 1] * t


# ---------------------------------------------------------------- 하늘

def moon(cv: Cv, cx: int, cy: int, r: int) -> None:
    """보름달. 얼룩은 방아 찧는 토끼 모양"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy)
    disc = d <= r + 0.2
    n = fbm(x, y, 7, 6, 11, 2)
    edge = np.hypot(x - cx + r * 0.10, y - cy + r * 0.12) / r
    lay(cv, tidy(np.where(edge + (n - 0.5) * 0.12 > 0.97, 0, np.where(edge + (n - 0.5) * 0.3 > 0.74, 1, 2)), 2),
        [PAPER[2], PAPER[3], GLOW], disc)
    k = r / 35
    sea = np.zeros(d.shape, bool)
    for ex, ey, rx, ry, rot in (
        (6, 5, 8.5, 10, 12), (-1, -7, 6, 5.4, -10), (1, -17, 2.3, 7, 14), (6, -16, 2.1, 6.4, 32),  # 몸, 머리, 두 귀
        (-5, 3, 5.5, 2.3, 26), (11, 14, 7, 3.6, 0),  # 앞발, 뒷발
        (-15, 13, 6, 3.4, 0), (-15, 9, 7, 2.6, 0), (-15, 18, 6.5, 2.2, 0),  # 절구
    ):
        a = math.radians(rot)
        u, v = x - cx - ex * k, y - cy - ey * k
        sea |= np.hypot((u * math.cos(a) + v * math.sin(a)) / (rx * k), (v * math.cos(a) - u * math.sin(a)) / (ry * k)) <= 1
    u, v = (x - cx + 11 * k), (y - cy)
    sea |= (np.abs(u + v * 0.18) < 1.2 * k) & (v > -9 * k) & (v < 8 * k)  # 절굿공이
    put(cv, sea & disc, PAPER[2])
    put(cv, sea & disc & (tidy((n > 0.56).astype(int), 2) > 0) & moved(sea, -1, -1), PAPER[1])
    for ex, ey in ((21, -14), (-22, -9), (20, 19), (-6, 26)):
        q = np.hypot(x - cx - ex * k, y - cy - ey * k)
        put(cv, (q < 2.6 * k) & disc, PAPER[2])
        put(cv, (np.hypot(x - cx - ex * k + 1, y - cy - ey * k + 1) < 1.7 * k) & disc, PAPER[3])


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def star(cv: Cv, x: int, y: int, size: int, tint: str = WHITE) -> None:
    if size >= 1:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BLUE[2] if size == 1 else BLUE[3])
    if size >= 2:
        cv.dots([(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)], BLUE[2])
    if size >= 3:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BLUE[4])
        cv.dots([(x - 3, y), (x + 3, y), (x, y - 3), (x, y + 3)], BLUE[2])
    cv.px(x, y, tint)


DIPPER = [(96, 74), (118, 58), (139, 64), (158, 78), (152, 101), (184, 112), (197, 88)]


def vote(lev: np.ndarray, rx: int, ry: int) -> np.ndarray:
    """둘레 (2rx+1)x(2ry+1)칸에서 가장 흔한 단계로 바꾼다. 잔얼룩이 사라지고 경계가 부드러워진다"""
    lev = lev.astype(int)
    votes = []
    for v in range(lev.max() + 1):
        p = np.pad((lev == v).astype(int), ((ry + 1, ry), (rx + 1, rx)), mode="edge").cumsum(0).cumsum(1)
        a, b = 2 * ry + 1, 2 * rx + 1
        votes.append(p[a:, b:] - p[:-a, b:] - p[a:, :-b] + p[:-a, :-b])
    return np.argmax(votes, 0)


def cloud(cv: Cv, cx: float, cy: float, rx: float, puffs: int, seed: int) -> None:
    """옆으로 긴 구름. 바닥은 평평하고 등은 몽글하다. 달을 보는 쪽 가장자리가 빛난다"""
    x, y = mesh(W, H)
    r = rng(seed)
    m = np.zeros((H, W), bool)
    for i in range(puffs):
        t = -1 + 2 * (i + 0.5) / puffs
        k = 1 - abs(t) ** 2.2
        w, h = rx / puffs * r.uniform(1.5, 2.4), (2.4 + 6.2 * k * r.uniform(0.55, 1.1)) * min(1.0, rx / 60 + 0.25)
        px = cx + t * rx + r.uniform(-3, 3)
        m |= (np.hypot((x - px) / w, (y - cy) / h) <= 1) & (y <= cy)
    for i in range(3):  # 아래로 풀린 가닥
        a, b = sorted(cx + rx * r.uniform(-0.95, 0.95, 2))
        m |= (y == cy + 1 + i) & (x > a + i * 5) & (x < b - i * 5)
    d = np.hypot(x - MOON[0], y - MOON[1])
    close = d < 118
    put(cv, m, NIGHT[2])
    put(cv, m & moved(m, 0, 3) & close, NIGHT[1])
    edge = m & ~moved(m, 0, 1)
    put(cv, m & ~moved(m, 0, 2), NIGHT[3])
    put(cv, edge & close, NIGHT[4])
    put(cv, edge & (d < 74), BLUE[4])


def title_sky() -> Cv:
    cv = Cv(W, H)
    x, y = mesh(W, H)
    mx, my, mr = MOON
    d = np.hypot(x - mx, y - my)
    wave = fbm(x, y, 110, 12, 21, 2) - 0.5
    lev = 0.2 + (y / 232) ** 1.6 * 3.0 + wave * 1.3
    lev = vote(np.clip(np.floor(lev), 0, 4), 9, 2)
    lay(cv, lev, [NIGHT[0], NIGHT[1], BLUE[0], NIGHT[2], NIGHT[3]])
    # 은하수: 왼쪽 위에서 오른쪽 아래로 흐르는 띠
    s = (y - 30) - (x - 60) * 0.23
    fold = fbm(x + y * 0.6, y, 30, 12, 22, 3) - 0.5
    milk = np.exp(-(s / 30) ** 2) + fold * 0.9
    rift = np.exp(-((s - 4 + fold * 26) / 7) ** 2)  # 가운데를 가르는 어두운 골
    faint = (milk > 0.52).astype(int) + (milk > 0.80) + (milk > 1.04) - (rift > 0.72) * 1
    faint = vote(np.clip(faint, 0, 3), 3, 2)
    for i, c in ((1, BLUE[0]), (2, VOID[2]), (3, BLUE[1])):
        put(cv, (faint == i) & (y < 210), c)
    # 달무리. 단계가 바뀌는 자리만 성기게 섞어 찍는다
    fall = (fbm(x, y, 34, 9, 24, 2) - 0.5) * 16 + d * np.where(y > my, 0.95, 1.0) - mr
    dots = (BAYER[y.astype(int) % 4, x.astype(int) % 4] - 0.5) * 9
    for w, c, up in ((98, BLUE[0], 2), (66, BLUE[1], 3), (30, NIGHT[3], 4), (9, NIGHT[4], 5)):
        put(cv, (lev < up) & (fall < w - 5) | (fall + dots < w) & (fall > w - 6) & (fall < w + 6) & (lev < up), c)

    r = rng(23)
    for _ in range(1050):
        sx, sy = int(r.integers(0, W)), int(r.random() ** 1.05 * 262)
        far = math.hypot(sx - mx, sy - my) - mr
        if far < 16 or (far < 70 and r.random() < 0.55):
            continue
        in_milk = abs((sy - 30) - (sx - 60) * 0.23) < 34
        if not in_milk and r.random() < 0.42:
            continue
        roll = r.random() * (1.0 if in_milk else 1.12)
        cv.px(sx, sy, BLUE[2] if roll > 0.60 else BLUE[3] if roll > 0.32 else BLUE[4] if roll > 0.12 else WHITE)
    for sx, sy, k, c in ((34, 40, 2, WHITE), (238, 44, 3, GLOW), (330, 66, 2, WHITE), (372, 118, 2, WHITE), (404, 40, 3, WHITE),
                         (470, 92, 1, GLOW), (520, 34, 2, WHITE), (566, 128, 3, WHITE), (612, 60, 1, WHITE), (60, 150, 1, WHITE),
                         (232, 132, 2, WHITE), (258, 92, 1, WHITE), (350, 148, 1, GLOW), (498, 176, 2, WHITE), (24, 208, 1, WHITE),
                         (604, 196, 1, GLOW), (120, 196, 2, WHITE), (300, 22, 1, WHITE), (440, 150, 1, WHITE), (394, 88, 1, WHITE),
                         (288, 124, 1, WHITE), (312, 104, 1, GLOW), (150, 168, 1, WHITE), (548, 210, 1, WHITE)):
        star(cv, sx, sy, k, c)
    for i, (sx, sy) in enumerate(DIPPER):
        star(cv, sx, sy, 1 if i == 3 else 2, WHITE)
    # 별똥별
    for j in range(26):
        c = [WHITE, BLUE[4], BLUE[3], BLUE[2]][min(3, j // 5)]
        cv.px(352 + j, 92 - j // 2, c)
        if j < 4:
            cv.px(352 + j, 93 - j // 2, BLUE[4])
    moon(cv, mx, my, mr)
    for c in ((96, 218, 70, 9, 31), (196, 236, 46, 6, 32), (334, 241, 62, 7, 33), (540, 208, 78, 9, 34), (620, 230, 44, 6, 35), (26, 238, 44, 6, 36)):
        cloud(cv, *c)
    return cv


# ---------------------------------------------------------------- 먼 산과 성벽

def ridge(cv: Cv, peaks: Sequence[tuple[float, float, float]], ramp: list[str], seed: int, rough: float, fold: float) -> np.ndarray:
    """산줄기 한 겹. 봉우리 (x, y, 반폭)를 부드럽게 잇고, 달을 보는 비탈에 능선 주름을 넣는다.
    ramp는 그늘, 바탕, 빛, 산등 순서. 산등 높이를 돌려준다"""
    x, y = mesh(W, H)
    px = np.arange(W, dtype=float)
    top = np.full(W, 999.0)
    for cx, cy, w in peaks:  # 어깨가 둥근 봉우리
        q = np.abs(px - cx) / w
        top = np.minimum(top, cy + w * 0.62 * (np.sqrt(q * q + 0.035) - 0.187))
    top += (fbm(px[None], px[None] * 0, 15, 9, seed, 4)[0] - 0.5) * rough
    crest = np.round(top).astype(int)
    m = y >= crest
    depth = y - crest
    side = np.where(x < MOON[0], -1, 1)
    # 봉우리마다 능선이 구불구불 내려온다. 능선에서 달 쪽은 밝고 반대쪽은 어둡다
    v = np.ones(x.shape)
    owner = np.argmin([cy + w * 0.62 * np.abs(px - cx) / w for cx, cy, w in peaks], 0)
    for i, (cx, cy, w) in enumerate(peaks):
        mine = m & (owner[x.astype(int)] == i)
        for j, (off, lean) in enumerate(((0.0, 0.10), (-0.42, -0.5), (0.45, 0.55))):
            ox = cx + off * w
            sway = (fbm(x * 0 + i * 9.7 + j * 3.1, y, 1, 11, seed + 1, 2) - 0.5) * 14 * np.clip(depth / 16, 0, 1)
            q = (x - ox - lean * depth - sway) * -side
            reach = fold * (1.0 if j == 0 else 0.6)
            v = np.where(mine & (q > 0) & (q < 3 + depth * 0.55) & (depth < reach), 2, v)
            v = np.where(mine & (q <= 0) & (q > -3 - depth * 0.5) & (depth < reach * 1.3), 0, v)
    v = vote(v, 1, 1)
    lay(cv, v, ramp[:3], m)
    put(cv, m & (depth < 1), ramp[3])
    put(cv, m & (depth == 1) & (v == 2), ramp[3])
    return crest


def pavilion(cv: Cv, x: int, y: int, w: int, floors: int, lamp: str) -> None:
    """성문 위 누각. 추녀가 들린 기와지붕을 층마다 얹는다. (x, y)는 바닥 가운데"""
    b = Cv(w + 14, 60)
    cx, base = b.w // 2, 59
    for f in range(floors):
        k = w // 2 - f * max(2, w // 8)
        h = max(5, w // 5)
        b.rect(cx - k + 2, base - 5, k * 2 - 3, 6, NIGHT[0])
        for i in range(-k + 4, k - 3, 4):
            b.rect(cx + i, base - 3, 2, 3, lamp)
        rw = k + 4
        for i in range(-rw, rw + 1):
            u = abs(i) / rw
            lift = round(u ** 3 * (2 + w // 14))
            t = h if u < 0.52 else round(h * ((1 - u) / 0.48) ** 1.5)
            for j in range(t + 1):
                b.px(cx + i, base - 5 - lift - j, NIGHT[1] if i % 3 == 0 or j < 1 else NIGHT[2])
            b.px(cx + i, base - 5 - lift - t, NIGHT[4])
        r = round(rw * 0.52)
        b.rect(cx - r, base - 6 - h, r * 2 + 1, 1, NIGHT[4]).px(cx - r, base - 7 - h, NIGHT[4]).px(cx + r, base - 7 - h, NIGHT[4])
        base -= h + 5
    cv.paste(b.outline(NIGHT[0]), x - cx, y - 59)


def haze(cv: Cv, y0: float, seed: int, c: str) -> None:
    """산자락에 깔린 안개. 이미 그린 산 위에만 얹는다"""
    x, y = mesh(W, H)
    t = y - y0 + (fbm(x, y, 60, 6, seed, 2) - 0.5) * 16
    dots = (BAYER[y.astype(int) % 4, x.astype(int) % 4] - 0.5) * 8
    put(cv, solid(cv) & (t + dots > 0), c)


def title_far() -> Cv:
    cv = Cv(W, H)
    ridge(cv, [(-14, 236, 70), (66, 222, 62), (134, 244, 44), (190, 234, 46), (250, 258, 40), (346, 256, 52), (420, 246, 50),
               (508, 226, 64), (584, 244, 46), (652, 224, 60)], [BLUE[0], BLUE[1], NIGHT[3], NIGHT[4]], 41, 9, 24)
    haze(cv, 262, 48, NIGHT[3])
    # 가장 높은 봉우리에 홀로 선 하늘문
    gx, gy = 190, 235
    cv.rect(gx - 6, gy - 10, 3, 12, NIGHT[1]).rect(gx + 4, gy - 10, 3, 12, NIGHT[1]).rect(gx + 6, gy - 10, 1, 12, BLUE[4])
    cv.rect(gx - 8, gy - 12, 17, 2, NIGHT[1]).rect(gx - 10, gy - 14, 21, 2, NIGHT[1]).px(gx - 11, gy - 15, NIGHT[1]).px(gx + 11, gy - 15, NIGHT[1])
    cv.rect(gx - 7, gy - 16, 15, 2, NIGHT[2]).rect(gx - 6, gy - 17, 13, 1, BLUE[4]).rect(gx - 9, gy - 14, 19, 1, NIGHT[4])
    cv.rect(gx - 3, gy - 10, 7, 11, WATER[2]).rect(gx - 2, gy - 9, 5, 10, P["foxfire"][2]).rect(gx - 1, gy - 7, 3, 8, P["foxfire"][3])
    ridge(cv, [(-24, 262, 60), (44, 254, 66), (118, 262, 50), (228, 266, 56), (300, 272, 60), (384, 262, 60), (462, 256, 56),
               (548, 252, 60), (632, 256, 60)], [NIGHT[1], BLUE[0], BLUE[1], NIGHT[3]], 43, 7, 20)
    haze(cv, 276, 49, BLUE[1])
    top = ridge(cv, [(-20, 268, 120), (118, 270, 110), (250, 276, 110), (386, 274, 110), (522, 266, 110), (650, 268, 120)],
                [BLUE[0], BLUE[0], BLUE[0], BLUE[0]], 45, 5, 12)
    # 산등을 타는 성벽
    k = np.ones(15) / 15
    line = np.round(np.convolve(np.pad(top, 7, mode="edge"), k, "valid")).astype(int)
    for i in range(W):
        t = line[i] - 5
        a = 1 if i % 6 < 4 else 0
        near = abs(i - MOON[0]) < 150
        cv.rect(i, t - 2 * a, 1, 12 + 2 * a, NIGHT[2])
        cv.px(i, t - 2 * a, (NIGHT[4] if near else NIGHT[3]) if a else NIGHT[1])
        cv.px(i, t + 1, NIGHT[1])
        cv.px(i, t + 2, NIGHT[3])
        for j in (5, 8):
            if (i + j) % 8:
                cv.px(i, t + j, NIGHT[1])
        if (i + 4) % 8 == 0:
            cv.px(i, t + 6, NIGHT[1]).px(i, t + 7, NIGHT[1])
        cv.rect(i, t + 11, 1, 1, NIGHT[1])
    for px, w in ((60, 19), (236, 17), (442, 17), (600, 19)):
        b = line[px] - 7
        cv.rect(px - w // 2 - 1, b, w + 2, 17, NIGHT[0]).rect(px - w // 2, b, w, 17, NIGHT[1]).rect(px - w // 2, b, w, 1, NIGHT[3])
        pavilion(cv, px, b, w, 1, BRASS[2])
    gx = 522
    b = line[gx] - 10
    for j in range(28):  # 돌로 쌓은 문루 받침. 아래로 갈수록 넓다
        k = 22 + j // 7
        cv.rect(gx - k - 1, b + j, k * 2 + 3, 1, NIGHT[0]).rect(gx - k, b + j, k * 2 + 1, 1, NIGHT[1] if j % 5 == 4 else NIGHT[2])
        for i in range(-k + (j // 5 % 2) * 4, k, 8):
            if j % 5 != 4:
                cv.px(gx + i, b + j, NIGHT[1])
    cv.rect(gx - 22, b, 45, 1, NIGHT[4])
    cv.oval(gx - 7, b + 9, 15, 15, NIGHT[0]).rect(gx - 7, b + 16, 15, 12, NIGHT[0])
    cv.oval(gx - 5, b + 11, 11, 12, DIRT[1]).rect(gx - 5, b + 17, 11, 11, DIRT[1]).rect(gx - 3, b + 18, 7, 10, BRASS[1]).rect(gx - 1, b + 20, 3, 8, FIRE[3])
    pavilion(cv, gx, b, 41, 2, FIRE[3])
    for tx in (18, 112, 156, 292, 336, 388, 478, 562, 626):
        t = line[tx] - 10
        cv.rect(tx, t, 1, 4, HAIR[0]).px(tx, t - 1, FIRE[2]).px(tx, t - 2, FIRE[3])
    return cv


# ---------------------------------------------------------------- 마을

def window(b: Cv, x: int, y: int, w: int, h: int, lit: bool) -> None:
    """창호지 문. 불이 켜지면 가운데가 더 밝고 문살이 비친다"""
    b.rect(x - 1, y - 1, w + 2, h + 1, LACQ[0] if lit else INK)
    if not lit:
        b.rect(x, y, w, h, NIGHT[2])
        for i in range(1, w, 2):
            b.rect(x + i, y, 1, h, NIGHT[1])
        return
    b.rect(x, y, w, h, FIRE[3]).rect(x + (w > 4), y + 1, w - 2 * (w > 4), max(1, h // 2), FIRE[4]).rect(x, y + h - 1, w, 1, FIRE[2])
    if w >= 5:
        for i in range(2, w - 1, 3):
            b.rect(x + i, y, 1, h, BRASS[1])
        if h > 5:
            b.rect(x, y + h // 2, w, 1, BRASS[1])


def house(cv: Cv, x: int, base: int, hw: int, kind: str, lit: str) -> None:
    """집 한 채. base는 댓돌 아래 끝, hw는 지붕 반폭, lit은 칸마다 1(불 켜짐) 0(꺼짐) -(벽)"""
    b = Cv(hw * 2 + 13, hw * 2 + 18)
    cx, gy = hw + 6, b.h - 5  # 가운데와 땅
    side = 1 if x < MOON[0] else -1  # 달이 있는 쪽
    big = hw >= 18
    wall_h = max(7, round(hw * 0.56))
    wh = round(hw * 0.80)
    top = gy - wall_h
    clay = [ROCK[0], ROCK[1], ROCK[2]] if kind == "thatch" else [NIGHT[1], NIGHT[2], STEEL[1]]
    b.rect(cx - wh, top - 3, wh * 2 + 1, wall_h + 2, clay[1])
    bay = (wh * 2 + 1) / len(lit)
    b.rect(cx - wh, gy - 1 - big, wh * 2 + 1, 1 + big, clay[0])
    for i, on in enumerate(lit):
        l = round(cx - wh + bay * i)
        if on != "-":
            ww = min(round(bay * 0.72), 11 if big else 6)
            ww -= (ww % 3 != 2) * (ww >= 5) * ((ww - 2) % 3)
            wy = top + 2 + (hw > 24)
            wx = round(l + (bay - ww) / 2)
            if on == "1":  # 불빛이 벽에 번진다
                b.rect(wx - 3, top + 1, ww + 6, wall_h - 2 - big, DIRT[1]).rect(wx - 2, top + 1, ww + 4, wall_h - 2 - big, DIRT[2] if big else DIRT[1])
            window(b, wx, wy, ww, gy - 2 - big - wy, on == "1")
    for i in range(len(lit) + 1):  # 기둥
        l = min(cx + wh - big, round(cx - wh + bay * i))
        b.rect(l, top, 1 + big, wall_h, HAIR[0])
    b.rect(cx - wh - 2, gy, wh * 2 + 5, 1, NIGHT[3]).rect(cx - wh - 2, gy + 1, wh * 2 + 5, 1, NIGHT[1])
    b.rect(cx - wh, top, wh * 2 + 1, 1 + big, INK)
    eave = top + 1
    yy = np.arange(b.h)
    if kind == "thatch":
        rh = round(hw * 0.70)
        xx = np.arange(b.w)
        n = fbm(*np.meshgrid(xx.astype(float) + x, yy.astype(float)), 1.6 if big else 2.2, 5 if big else 3.2, 77 + x, 2)
        for i in range(-hw, hw + 1):
            u = i / hw
            t = eave - round(rh * max(0.0, 1 - abs(u) ** 2.3) ** 0.62)
            e = eave + (abs(u) < 0.96) + ((i * 5 + x) % 7 in (1, 4)) * big
            for j in range(t, e + 1):
                v = (j - t) / max(1, e - t)
                layer = not big and ((eave - j) + round(u * u * 3)) % 4 == 0  # 짚을 덧댄 켜
                lum = 1.75 + u * side * 1.25 - v * 0.9 + (n[j, cx + i] - 0.5) * 1.7 - layer * 0.9
                b.px(cx + i, j, [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4] if big else NIGHT[3]][int(np.clip(math.floor(lum), 0, 3))])
            b.px(cx + i, e, NIGHT[0])
            if u * side > -0.72:
                b.px(cx + i, t, NIGHT[4] if u * side > -0.2 or not big else NIGHT[3])
        if big:
            for i in range(-hw + 5, hw - 4, 8):  # 새끼줄
                t = eave - round(rh * max(0.0, 1 - abs(i / hw) ** 2.3) ** 0.62)
                for j in range(t + 1, eave - 1):
                    b.px(cx + i + round(i / hw * (j - t) * 0.35), j, NIGHT[1])
    else:
        rh = round(hw * 0.62)
        rw = 0.56
        for i in range(-hw - 1, hw + 2):
            u = i / (hw + 1)
            lift = round(abs(u) ** 3 * max(2, hw * 0.17))
            t = rh if abs(u) <= rw else round(rh * ((1 - abs(u)) / (1 - rw)) ** 1.55)
            y0, y1 = eave - max(t, lift), eave - lift
            for j in range(y0, y1 + 1):
                v = (j - y0) / max(1, y1 - y0)
                slope = i / (0.62 + 0.38 * v)  # 기왓골은 용마루로 모인다
                groove = round(slope) % 3 == 0
                lum = 1.9 + u * side * 0.9 - v * 0.7 - groove * 1.1
                b.px(cx + i, j, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3]][int(np.clip(math.floor(lum), 0, 3))])
            b.px(cx + i, y1 + 1, INK)
            b.px(cx + i, y1, NIGHT[3] if i % 3 else NIGHT[1])
            if abs(u) > rw and u * side > -0.99:
                b.px(cx + i, y0, NIGHT[4] if u * side > 0 else NIGHT[3])
        k = round((hw + 1) * rw)
        b.rect(cx - k, eave - rh - 1 - big, k * 2 + 1, 2 + big, NIGHT[3]).rect(cx - k, eave - rh - 1 - big, k * 2 + 1, 1, BLUE[4] if big else NIGHT[4]).rect(cx - k, eave - rh + 1, k * 2 + 1, 1, NIGHT[0])
        for q in (cx - k - 1, cx + k):
            b.rect(q, eave - rh - 3 - big, 2, 3 + big, NIGHT[4])
    b.outline(NIGHT[0])
    for i, on in enumerate(lit):  # 마당에 번진 불빛
        if on == "1":
            m = round(cx - wh + bay * (i + 0.5))
            for j in range(3 if big else 2):
                r2 = round(bay * 0.42) + j
                for q in range(-r2, r2 + 1):
                    if (q + j) % 2 == 0 or (j == 0 and abs(q) < r2 - 1):
                        b.px(m + q, gy + 2 + j, [DIRT[2], DIRT[1], DIRT[0]][j])
    cv.paste(b, x - cx, base - gy)


def grove(cv: Cv, x: int, base: int, r: int, seed: int) -> None:
    """마을의 둥근 나무. 달을 보는 쪽 잎만 밝다"""
    n0 = r * 2 + 8
    b = Cv(n0 * 2, n0 * 2)
    xx, yy = mesh(b.w, b.h)
    cx, gy = n0, b.h - 3
    side = 1 if x < MOON[0] else -1
    b.rect(cx - 1, gy - r, 2 if r < 12 else 3, r, HAIR[0])
    n = fbm(xx, yy, 3, 2.6, seed, 2) - 0.5
    for ox, oy, k in ((-0.42 * side, 0.02, 0.60), (0, -0.40, 0.72), (0.40 * side, 0.0, 0.62), (0.02, 0.22, 0.62)):  # 어두운 뭉치부터
        u, v = (xx - cx - ox * r) / (r * k), (yy - gy + r * 1.45 - oy * r) / (r * k)
        m = np.hypot(u, v) + n * 0.55 < 1
        lay(b, vote(np.clip(np.floor(1.5 + u * side * 1.1 - v * 1.3 + n * 1.6), 0, 3), 1, 1), [WATER[0], LEAF[0], TEAL[0], TEAL[1]], m)
    cv.paste(b.outline(NIGHT[0]), x - cx, base - gy)


def pine(cv: Cv, x: int, base: int, h: int, lean: int) -> None:
    """굽은 소나무. 납작한 솔잎 뭉치가 층층이 붙는다"""
    b = Cv(h + 20, h + 12)
    cx, gy = b.w // 2, b.h - 3
    side = 1 if x < MOON[0] else -1
    for j in range(h - 4):
        t = j / h
        q = cx + round(lean * math.sin(t * 2.6) * 1.0)
        b.rect(q, gy - j, 2 if t < 0.6 else 1, 1, ROCK[1] if side < 0 else ROCK[0])
    for t, dx, w in ((0.52, -0.26 * lean, 0.24), (0.66, 0.62 * lean, 0.28), (0.82, -0.05 * lean, 0.30), (0.98, 0.5 * lean, 0.20)):
        px, py, rx = cx + round(lean * math.sin(t * 2.6) + dx), gy - round(h * t), round(h * w)
        for j in range(-3, 3):
            k = round(rx * math.sqrt(max(0, 1 - ((j + 0.3) / 3.3) ** 2)))
            for i in range(-k, k + 1):
                e = (i * side / rx) - j * 0.33
                b.px(px + i, py + j, TEAL[1] if e > 1.0 else TEAL[0] if e > 0.25 else LEAF[0] if j < 2 else WATER[0])
    cv.paste(b.outline(NIGHT[0]), x - cx, base - gy)


def ground(cv: Cv, y0: float, amp: float, seed: int, ramp: Sequence[str], depth: float) -> None:
    """집들이 앉은 땅 한 켜. 위 끝에 엷은 안개가 걸린다"""
    x, y = mesh(W, H)
    t = y - y0 + (fbm(x, y * 0, 52, 5, seed, 2) - 0.5) * amp
    n = (fbm(x, y, 24, 3, seed + 1, 2) - 0.5) * depth * 0.9
    lay(cv, vote(np.clip(np.floor((t + n) / depth), 0, len(ramp) - 1), 4, 1), list(ramp), t >= 0)


def stonewall(cv: Cv, x0: int, x1: int, base: int, h: int) -> None:
    """나지막한 돌담"""
    b = Cv(x1 - x0 + 4, h + 4)
    for i in range(x1 - x0):
        for j in range(h):
            b.px(i + 2, 2 + j, NIGHT[1] if j % 3 == 2 or (i + (j // 3) * 2) % 5 == 0 else NIGHT[2] if j else NIGHT[3])
    cv.paste(b.outline(NIGHT[0]), x0 - 2, base - h - 2)


def smoke(cv: Cv, x: int, y: int, h: int, seed: int) -> None:
    """굴뚝 연기. 한 줄로 올라가 넓어지다가 가닥으로 풀린다"""
    ph = rng(seed).random() * 6
    for j in range(h):
        t = j / h
        cx = x + round(math.sin(t * 5.2 + ph) * (0.8 + t * 3.2) + t * t * 8)
        w = 1 + int(t * 3.4) if t < 0.72 else 2 if (j // 2) % 2 else 1
        cv.rect(cx, y - j, w, 1, NIGHT[3])
        if w > 1:
            cv.px(cx, y - j, NIGHT[4] if t < 0.6 else NIGHT[3])


def title_mid() -> Cv:
    cv = Cv(W, H)
    ground(cv, 287, 7, 60, [NIGHT[2], BLUE[0], NIGHT[1]], 6)
    for x, b, r in ((4, 299, 8), (90, 298, 8), (146, 299, 7), (216, 298, 7), (268, 297, 6), (338, 298, 6), (412, 299, 8), (492, 299, 8), (556, 298, 7), (636, 298, 8)):
        grove(cv, x, b, r, 600 + x)
    for x, b, w, k, l in ((26, 300, 12, "thatch", "10"), (52, 302, 13, "tile", "11"), (74, 300, 11, "thatch", "1"), (112, 301, 12, "thatch", "01"), (134, 303, 11, "thatch", "0"),
                          (170, 301, 13, "tile", "10"), (196, 303, 11, "thatch", "1"), (240, 300, 11, "thatch", "1"), (258, 303, 11, "thatch", "1"), (290, 301, 12, "tile", "11"), (314, 303, 11, "thatch", "1"),
                          (354, 302, 12, "thatch", "01"), (430, 302, 13, "tile", "11"), (456, 301, 11, "thatch", "1"), (474, 303, 11, "thatch", "0"), (512, 301, 12, "thatch", "1"),
                          (574, 301, 12, "thatch", "10"), (598, 303, 13, "tile", "11"), (622, 301, 11, "thatch", "1")):
        house(cv, x, b, w, k, l)
    smoke(cv, 262, 288, 24, 1)
    smoke(cv, 460, 286, 24, 2)
    smoke(cv, 116, 286, 22, 9)
    ground(cv, 304, 6, 61, [NIGHT[2], BLUE[0], NIGHT[1]], 6)
    for x, b, h, lean in ((8, 322, 26, 5), (152, 321, 28, -5), (340, 320, 24, 4), (546, 321, 28, 5)):
        pine(cv, x, b, h, lean)
    for x, b, r in ((66, 319, 10), (210, 320, 9), (294, 319, 8), (404, 320, 10), (478, 320, 9), (636, 320, 10)):
        grove(cv, x, b, r, 640 + x)
    for x, b, w, k, l in ((34, 321, 17, "thatch", "10"), (98, 322, 18, "tile", "110"), (128, 320, 15, "thatch", "1"), (182, 322, 17, "thatch", "01"), (228, 321, 16, "thatch", "10"), (272, 322, 16, "thatch", "11"),
                          (318, 322, 16, "tile", "11"), (360, 321, 16, "thatch", "11"), (430, 322, 17, "thatch", "10"), (512, 322, 18, "thatch", "01"), (580, 322, 19, "tile", "011"), (614, 321, 15, "thatch", "1")):
        house(cv, x, b, w, k, l)
    smoke(cv, 40, 302, 28, 3)
    smoke(cv, 368, 304, 26, 4)
    ground(cv, 324, 6, 62, [NIGHT[2], BLUE[0], NIGHT[1]], 7)
    for x, b, r in ((72, 342, 13), (224, 341, 11), (448, 342, 12), (556, 342, 13)):
        grove(cv, x, b, r, 660 + x)
    pine(cv, 638, 344, 38, -7)
    for x, b, w, k, l in ((18, 344, 22, "tile", "010"), (112, 346, 23, "thatch", "01"), (190, 343, 21, "thatch", "11"), (360, 342, 18, "thatch", "11"), (416, 343, 20, "thatch", "10"),
                          (484, 346, 22, "tile", "110"), (594, 345, 23, "thatch", "101")):
        house(cv, x, b, w, k, l)
    stonewall(cv, 42, 84, 346, 6)
    stonewall(cv, 512, 566, 347, 6)
    ground(cv, 350, 6, 63, [NIGHT[2], BLUE[0], NIGHT[1]], 8)
    smoke(cv, 120, 321, 34, 5)
    smoke(cv, 604, 320, 34, 6)
    grove(cv, 6, 374, 17, 701)
    grove(cv, 118, 372, 16, 702)
    grove(cv, 540, 374, 16, 703)
    stonewall(cv, 92, 150, 378, 8)
    stonewall(cv, 508, 566, 378, 8)
    house(cv, 60, 380, 31, "thatch", "011")
    house(cv, 596, 380, 32, "tile", "0110")
    smoke(cv, 78, 346, 40, 7)
    ground(cv, 386, 8, 64, [NIGHT[1], NIGHT[0]], 10)
    return cv


# ---------------------------------------------------------------- 언덕

HILL_X = [0, 60, 130, 200, 260, 340, 400, 460, 540, 640]
HILL_Y = [398, 392, 378, 360, 353, 352, 353, 361, 380, 392]
WILLOW = [NIGHT[0], WATER[0], TEAL[0], WATER[1], TEAL[1], TEAL[2], TEAL[3]]


def crest(x: float) -> int:
    return round(float(curve(HILL_X, HILL_Y, np.array([float(x)]))[0]))


def hill(cv: Cv) -> None:
    x, y = mesh(W, H)
    top = np.round(curve(HILL_X, HILL_Y, x) + (fbm(x, x * 0, 9, 9, 70, 2) - 0.5) * 3)
    d = y - top
    n = fbm(x, y * 2.2, 22, 9, 71, 3) - 0.5
    lev = 3.0 - d / 15 + n * 2.6 - np.abs(x - 300) / 330
    lay(cv, tidy(np.clip(np.floor(lev), 0, 3), 3), [NIGHT[0], WATER[0], LEAF[0], TEAL[0]], d >= 0)
    r = rng(72)
    for i in range(W):  # 달빛 받은 풀 끝
        t = int(top[0, i])
        k = 1 + (r.random() < 0.55) + (r.random() < 0.22) * 2
        near = abs(i - MOON[0]) < 170
        for j in range(k):
            cv.px(i, t - j, TEAL[1] if near else TEAL[0])
        if near and r.random() < 0.6:
            cv.px(i, t - k + 1, TEAL[2])
        cv.px(i, t + 1, TEAL[0])
    for _ in range(230):  # 풀포기
        gx = int(r.integers(2, W - 2))
        t = int(top[0, gx])
        gy = t + 5 + int(r.random() ** 0.8 * (H - t - 6))
        deep = (gy - t) / 60
        c = [TEAL[1], TEAL[0], LEAF[0], WATER[0]][min(3, int(deep * 3.2 + abs(gx - 300) / 260))]
        s = 2 + int(deep * 2)
        for q, ln in ((-2, s - 1), (0, s + 1), (2, s - 1), (3, s - 2)):
            for j in range(max(1, ln)):
                cv.px(gx + q + (q * j) // 4, gy - j, c)


def shade(cv: Cv, x0: int, x1: int, y0: int, ln: int, lean: float) -> None:
    """보는 쪽으로 길게 눕는 그림자"""
    a = arr(cv)
    down = {rgba(TEAL[1]): rgba(TEAL[0]), rgba(TEAL[2]): rgba(TEAL[0]), rgba(TEAL[0]): rgba(WATER[0]), rgba(LEAF[0]): rgba(NIGHT[0]), rgba(WATER[0]): rgba(NIGHT[0])}
    for j in range(ln):
        o = round(j * lean)
        cut = round(3 * max(0, j / ln - 0.6))
        for i in range(x0 + o + cut, x1 + o - cut + 1):
            if 0 <= i < W and y0 + j < H:
                c = tuple(int(v) for v in a[y0 + j, i])
                a[y0 + j, i] = down.get(c, c)
    cv.im = Image.fromarray(a, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)


def strand(cv: Cv, x: float, y: float, ln: float, tone: float, ph: float, bend: float) -> None:
    """늘어진 버들가지 하나. 마디마다 좁은 잎이 양옆으로 번갈아 붙는다"""
    n = int(ln)
    for j in range(n):
        t = j / max(1, n)
        px = round(x + bend * t * t + math.sin(j * 0.085 + ph) * 1.3 * t)
        py = round(y) + j
        v = tone + (0.9 if t < 0.10 else 0) - t * 1.1 + (0.8 if t > 0.86 else 0)
        c = WILLOW[int(np.clip(math.floor(v), 0, 6))]
        lo = WILLOW[int(np.clip(math.floor(v) - 1, 0, 6))]
        cv.px(px, py, c)
        k = (j + int(ph * 7)) % 11
        if t < 0.93 and k < 5:
            cv.px(px + 1, py, c if k == 2 else lo)
        elif t < 0.9 and k in (7, 8, 9) and tone > 1:
            cv.px(px - 1, py, lo)


def willow_clump(cv: Cv, cx: float, cy: float, rx: float, ry: float, drop: tuple[float, float], tone: float, seed: int, n: int) -> None:
    """잎 뭉치 하나. 둥근 어깨에서 가지가 쏟아진다. 먼저 뒤쪽을 어둡게 눌러 뭉치끼리 떨어져 보이게 한다"""
    r = rng(seed)
    x, y = mesh(W, H)
    u, v = (x - cx) / rx, (y - cy) / ry
    q = fbm(x, y, 3, 5, seed, 2) - 0.5
    dome = (np.hypot(u, v) + q * 0.55 < 1) & (v < 0.35 + q)
    side = -1 if cx > MOON[0] else 1
    lev = tone + 0.7 + u * side * 1.5 - v * 1.7 + q * 2.4
    lay(cv, tidy(np.clip(np.floor(lev), 0, 6), 1), WILLOW, dome)
    order = sorted(range(n), key=lambda i: r.random())
    for i in order:
        w = -1 + 2 * (i + 0.5) / n
        sx = cx + w * rx * 0.98
        sy = cy + ry * (-math.sqrt(max(0, 1 - w * w)) * 0.55 + r.random() * 0.85)
        ln = (drop[0] + (drop[1] - drop[0]) * r.random()) * (1 - 0.35 * abs(w) ** 3)
        ln = ln * (0.72 + 0.4 * abs(math.sin(w * 5.2 + seed)))
        strand(cv, sx, sy, ln, tone + w * side * 1.3 + r.random() * 1.1 - 0.2, r.random() * 6, w * 3.5 - 1.5)


def lantern(cv: Cv, x: int, y: int, cord: int, ramp: Sequence[str]) -> None:
    """버드나무에 건 색 등불"""
    cv.rect(x + 3, y - cord, 1, cord, HAIR[2])
    cv.grid(x, y, ["..kkk..", ".abbba.", "abcccba", "abcwcba", "abcccba", ".abbba.", "..kkk..", "...t...", "...t..."],
            {"k": BRASS[1], "a": ramp[0], "b": ramp[1], "c": ramp[2], "w": ramp[3], "t": ramp[0]})


def note(cv: Cv, x: int, y: int, cord: int) -> None:
    """가지에 묶은 쪽지"""
    cv.rect(x + 1, y - cord, 1, cord, HAIR[2])
    cv.rect(x, y, 3, 5, IVORY[1]).rect(x, y, 2, 4, IVORY[2]).px(x + 2, y + 4, None)


def willow(cv: Cv) -> None:
    """언덕 위 큰 버드나무"""
    B = [INK, HAIR[0], ROCK[1], ROCK[1], ROCK[2]]
    wood = np.zeros((H, W), bool)
    for c in ((352, 206, 30, 17, (44, 84), 1.2, 801, 22), (432, 204, 36, 19, (60, 110), 1.0, 802, 40), (392, 192, 40, 20, (40, 70), 0.9, 803, 40),
              (466, 222, 24, 14, (56, 100), 0.8, 804, 26)):
        willow_clump(cv, *c)
    base = crest(384) + 1
    for pts, s in (([(379, base - 2, 10.5), (377, base - 12, 9), (375, base - 34, 8.4), (380, base - 58, 7.8), (386, base - 80, 7), (388, base - 106, 5), (396, base - 136, 3)], 1),
                   ([(360, base + 3, 2), (366, base - 2, 3.6), (373, base - 12, 5)], 2), ([(401, base + 3, 2.2), (393, base - 2, 3.8), (383, base - 13, 6)], 3),
                   ([(379, base - 56, 6.4), (366, base - 78, 4.8), (350, base - 98, 3.4), (332, base - 126, 1.6)], 4),
                   ([(384, base - 74, 6), (404, base - 98, 4.4), (424, base - 116, 3), (438, base - 136, 2)], 5),
                   ([(372, base - 72, 4), (374, base - 104, 3.4), (366, base - 146, 1.8)], 6)):
        m = tube(cv, pts, B, 810 + s, 1.4)
        wood |= m
    put(cv, wood & ~moved(wood, 2, 1) & moved(wood, 1, 0), NIGHT[3])
    put(cv, wood & ~moved(wood, 1, 0), NIGHT[4])
    ring = np.zeros_like(wood)
    for q in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring |= moved(wood, *q)
    put(cv, ring & ~wood, INK)
    for c in ((330, 200, 26, 16, (52, 88), 2.0, 821, 17), (446, 214, 32, 18, (74, 118), 1.7, 822, 36), (404, 196, 34, 18, (34, 62), 1.9, 823, 34),
              (366, 184, 34, 19, (34, 58), 2.3, 824, 36), (350, 214, 21, 12, (40, 74), 2.6, 826, 16), (384, 214, 24, 12, (24, 46), 2.0, 828, 22), (424, 226, 24, 13, (54, 96), 1.7, 827, 20)):
        willow_clump(cv, *c)
    twig = np.round(spline([(326, 186, 0), (314, 181, 0), (303, 184, 0), (295, 194, 0)], 12)[:, :2]).astype(int)  # 달 앞으로 휘어 나온 잔가지
    for i, (x, y) in enumerate(twig):
        cv.rect(int(x), int(y), 2, 2 + (i % 5 < 3), TEAL[1]).px(int(x), int(y) - (i % 4 < 2), TEAL[2])
    for i, (x, y, ln) in enumerate(((294, 194, 40), (298, 188, 66), (303, 184, 50), (307, 182, 78), (311, 182, 60))):
        strand(cv, x, y, ln, 3.4 - i * 0.2, i * 1.3, -2.0)
    for x, y, k, c in ((333, 262, 12, (RED[0], RED[2], RED[3], FIRE[4])), (356, 276, 16, (BRASS[1], BRASS[2], BRASS[3], FIRE[4])), (399, 270, 14, (TEAL[0], TEAL[2], TEAL[3], P["heal"][3])),
                       (424, 290, 12, (RED[0], RED[2], RED[3], FIRE[4]))):
        lantern(cv, x, y, k, c)
    for x, y, k in ((346, 262, 8), (366, 268, 10), (411, 268, 10)):
        note(cv, x, y, k)


# ---------------------------------------------------------------- 네 사람

NIGHTFALL = {
    STEEL[4]: BLUE[4], STEEL[3]: STEEL[2], STEEL[2]: STEEL[1], STEEL[1]: STEEL[0], STEEL[0]: NIGHT[1],
    LACQ[4]: LACQ[3], LACQ[3]: LACQ[2], LACQ[2]: LACQ[1], LACQ[1]: LACQ[0], LACQ[0]: INK,
    PURPLE[3]: PURPLE[2], PURPLE[2]: PURPLE[1], PURPLE[1]: PURPLE[0], PURPLE[0]: VOID[1],
    IVORY[3]: STEEL[4], IVORY[2]: STEEL[3], IVORY[1]: NIGHT[4], IVORY[0]: NIGHT[3],
    HAIR[3]: HAIR[2], HAIR[2]: HAIR[1], HAIR[1]: HAIR[0], HAIR[0]: INK,
    BRASS[3]: BRASS[2], BRASS[2]: BRASS[1], BRASS[1]: BRASS[0],
    RED[2]: RED[1], RED[1]: RED[0],
}


def moonlit(a: Art) -> Cv:
    """밤빛으로 낮추고, 달을 보는 위쪽 가장자리에 빛 테를 두른 뒤 외곽선을 친다"""
    cv = a.cv.recolor(NIGHTFALL)
    m = solid(cv)
    top = m & ~moved(m, 0, 1)
    slope = m & moved(m, 0, 1) & (~moved(m, 1, 0) | ~moved(m, -1, 0)) & ~moved(m, 0, 2)
    put(cv, top, BLUE[4])
    put(cv, slope, NIGHT[4])
    return cv.outline(INK)


FW, FH = 56, 56  # 앉은 자리 아래 끝 y=52, 가운데 x=28
MID = 28


def seat(a: Art, rx: float, ramp: Sequence[str], folds: int) -> None:
    """바닥에 퍼진 옷자락. 아래는 땅에 닿아 납작하다"""
    m = a.ell(MID, 49, rx, 7.5, ramp, clip=a.yy < 52)
    for i in range(folds):
        q = -1 + 2 * (i + 0.5) / folds
        a.line([(MID + q * rx * 0.72, 46), (MID + q * rx * 0.95, 52)], ramp[0], m)


def sleeve(a: Art, s: int, y: float, out: float, ramp: Sequence[str], r: float) -> None:
    """무릎으로 내려놓은 팔"""
    a.limb([(MID + s * (out - 3.4), y), (MID + s * out, y + 6), (MID + s * (out - 1), y + 11.5)], [r * 0.9, r, r * 0.85], ramp, sep=INK)


def sit_warrior() -> Cv:
    """무쇠주먹. 넓은 등, 미늘 갑옷, 붉은 깃털"""
    a = Art(FW, FH)
    L, S, B = LACQ, STEEL, BRASS
    seat(a, 15.5, L[:4], 7)
    for s in (-1, 1):
        sleeve(a, s, 35, 14.6, L[1:4], 3.2)
        a.ell(MID + s * 13, 47.4, 2.4, 2, P["skin"][1:], sep=INK, full=True)
    m = a.ell(MID, 39, 11.4, 11.6, L[1:5], sep=INK, clip=a.yy < 48)
    for j in range(32, 47, 3):  # 미늘을 엮은 줄
        a.line([(13, j), (43, j)], L[1], m)
        for i in range(14 + (j // 3 % 2) * 2, 43, 4):
            a.px([p for p in ((i, j - 1), (i, j - 2)) if m[p[1], p[0]]], L[2])
    a.line([(13, 44), (43, 44)], B[3], m)
    a.line([(13, 45), (43, 45)], B[2], m)
    a.line([(13, 46), (43, 46)], L[0], m)
    for s in (-1, 1):
        q = a.ell(MID + s * 12, 34.6, 6.2, 5.6, L[1:], rot=s * 14, sep=INK, full=True)
        a.line([(MID + s * 6, 32), (MID + s * 18, 34)], L[1], q)
        a.line([(MID + s * 6, 36), (MID + s * 18, 38)], B[3], q)
        a.line([(MID + s * 6, 37), (MID + s * 18, 39)], B[1], q)
    n = a.poly([(20, 21), (36, 21), (38, 30), (18, 30)], S[2], sep=INK, full=True)  # 목 가리개
    for j in (24, 27, 30):
        a.line([(18, j), (38, j)], S[0], n)
        a.line([(18, j - 1), (38, j - 1)], S[3], n)
    a.line([(34, 21), (36, 30)], S[1], n)
    d = a.ell(MID, 17, 9.4, 9.4, S, clip=a.yy < 21)
    a.line([(18, 19), (38, 19)], B[3], d)
    a.line([(18, 20), (38, 20)], B[2], d)
    a.line([(28, 8), (28, 18)], S[2], d)
    a.line([(33, 9), (34, 18)], S[1], d)
    a.limb([(28.5, 9.5), (27, 5.6), (20, 4.4), (13, 7.6), (9, 13)], [1.5, 2.5, 2.8, 2.4, 0.8], RED[1:], sep=INK, full=True)
    return moonlit(a)


def sit_rogue() -> Cv:
    """그림자밟기. 푸른 두건 매듭과 바람에 날리는 목도리, 등에 엇갈린 단검"""
    a = Art(FW, FH)
    D, B = HAIR, BLUE
    seat(a, 12, D[:3], 4)
    a.limb([(17, 49), (14, 42), (18.5, 40)], [3.2, 3.1, 2.8], D[1:4], sep=INK)  # 세운 무릎
    m = a.limb([(22.5, 37), (33.5, 37)], [4.6, 4.6], D[1:4], sep=INK)
    m |= a.limb([(24, 43.5), (32, 43.5)], [5.6, 5.6], D[1:4], clip=a.yy < 49)
    a.line([(17, 46), (39, 46)], B[3], m)
    a.line([(17, 47), (39, 47)], B[2], m)
    a.limb([(35.5, 37), (39, 42.5), (36.5, 48)], [2.8, 2.8, 2.3], D[1:4], sep=INK)
    a.limb([(20.5, 37), (17, 40.5), (15.5, 43)], [2.6, 2.4, 2.1], D[1:4], sep=INK)
    for (x0, y0), (x1, y1) in (((35, 47), (22, 37)), ((21, 47), (34, 37))):  # 단검. 손잡이가 위로 온다
        a.line([(x0, y0 + 1), (x1, y1 + 1)], INK)
        a.line([(x0, y0), (x1, y1)], STEEL[4])
        g = 1 if x1 > x0 else -1
        a.line([(x1 - g * 2, y1 + 2), (x1, y1)], BRASS[2])
        a.px([(x1, y1), (x1 + g, y1 - 1)], BRASS[3])
    a.ell(MID, 24.4, 8.4, 9, B[:4], sep=INK)
    a.line([(33, 17), (35, 24)], B[1])
    a.ell(MID, 34, 8.6, 3.4, B[:4], sep=INK, full=True)  # 목도리
    a.line([(21, 35), (28, 36), (35, 34)], B[0])
    a.limb([(21, 34.4), (14, 32.5), (8, 35), (2.6, 32)], [2.7, 2.9, 2.4, 1], B[:4], sep=INK, full=True)
    a.line([(18, 34), (12, 34), (7, 36)], B[1])
    a.line([(20, 26), (24, 28), (32, 28), (36, 26)], B[0])  # 두건을 여민 끈
    a.poly([(26, 29), (23, 34), (26, 35), (28, 30)], B[3], sep=INK, full=True)
    a.poly([(29, 29), (31, 36), (33, 34), (31, 29)], B[2], sep=INK, full=True)
    a.ell(28.4, 28.4, 2.3, 1.9, B[1:5], sep=INK, full=True)
    return moonlit(a)


def sit_mage() -> Cv:
    """불장난금지. 작은 몸에 긴 땋은 머리와 붉은 댕기. 왼손으로 지팡이를 잡았다"""
    a = Art(FW, FH)
    V, D = PURPLE, HAIR
    seat(a, 12.4, V[:4], 6)
    m = a.ell(MID, 42, 7.8, 9, V[:4], sep=INK, clip=a.yy < 49)
    a.line([(18, 46), (38, 46)], BRASS[3], m)
    a.line([(18, 47), (38, 47)], BRASS[2], m)
    sleeve(a, 1, 38, 10, V[:4], 3)
    a.limb([(22, 39), (17.5, 39.4), (13.6, 36.6)], [2.8, 2.9, 3.4], V[:4], sep=INK)
    a.ell(13.2, 34.2, 1.9, 1.8, P["skin"][1:], sep=INK, full=True)
    a.ell(MID, 28.6, 9, 9, D[:4], sep=INK)
    for p in ([(24, 21), (21.5, 26), (21.5, 33)], [(28, 20), (27.5, 25)], [(33, 22), (34.8, 27), (34.4, 33)]):  # 머릿결
        a.line(p, D[0], a._alpha() & (a.yy < 36))
    a.line([(23, 24), (26, 22)], D[3])
    a.limb([(28.6, 35), (30, 40), (29.4, 45), (31.4, 48.6)], [2.9, 2.7, 2.3, 1.9], D[1:4], sep=INK, full=True)
    for j in (39, 42, 45):
        a.line([(27, j), (30, j + 2), (33, j)], D[0])
    a.limb([(31.4, 47.6), (33, 51)], [2.3, 1.6], RED[1:4], sep=INK, full=True)
    a.limb([(28.6, 36), (23.6, 34)], [0.9, 2.3], RED[1:4], sep=INK, full=True)
    a.limb([(28.6, 36), (33.6, 34.2)], [0.9, 2.3], RED[1:4], sep=INK, full=True)
    a.px([(28, 35), (29, 35), (28, 36), (29, 36)], RED[3])
    return moonlit(a)


def sit_taoist() -> Cv:
    """동동주한잔. 흰 도포, 혹이 솟은 검은 관과 늘어진 끈, 어깨에 걸친 먼지떨이"""
    a = Art(FW, FH)
    I, D = IVORY, HAIR
    seat(a, 13.4, I[:4], 6)
    sleeve(a, -1, 37, 11.4, I[:4], 3.4)
    m = a.ell(MID, 41, 9, 10, I[:4], sep=INK, clip=a.yy < 50)
    a.line([(28, 36), (28, 45)], I[1], m)
    a.line([(18, 46), (38, 46)], TEAL[3], m)
    a.line([(18, 47), (38, 47)], TEAL[2], m)
    a.line([(27, 48), (25, 52)], TEAL[3])
    a.line([(29, 48), (30, 51)], TEAL[2])
    a.limb([(35.6, 37), (39.8, 42), (36.8, 46)], [3.2, 3.5, 3], I[:4], sep=INK)
    a.ell(MID, 28.6, 7.8, 6.6, D[:3], sep=INK)  # 쪽 찐 뒷머리
    a.px([(20, 29), (20, 30), (36, 29), (36, 30)], P["skin"][1])
    a.poly([(24, 34), (32, 34), (33, 36), (23, 36)], I[3], sep=INK, full=True)  # 동정
    a.line([(24, 33), (32, 33)], P["skin"][1])
    # 관: 넓은 테 위에 둥근 혹이 왼쪽으로 치우쳐 솟는다
    a.ell(31.6, 16.4, 4.2, 4, D[1:4], sep=INK)
    a.ell(25.6, 14.6, 5, 5.2, D[1:], sep=INK, full=True)
    low = a.poly([(19, 19), (37, 19), (38, 25), (18, 25)], D[2], sep=INK, full=True)
    a.poly([(29, 20), (37, 20), (38, 25), (30, 25)], D[1])
    a.line([(19, 20), (30, 20)], D[3], low)
    a.line([(18, 25), (38, 25)], D[0], low)
    for x0, x1 in ((26, 25), (30, 31)):  # 관 끈
        a.line([(x0, 26), (x1, 40)], D[1])
        a.line([(x0 + 1, 26), (x1 + 1, 39)], D[3] if x0 < 28 else D[2])
    return moonlit(a)


SEATS = (("warrior", 248), ("rogue", 279), ("mage", 308), ("taoist", 337))


def people(cv: Cv) -> None:
    draw = {"warrior": sit_warrior, "rogue": sit_rogue, "mage": sit_mage, "taoist": sit_taoist}
    for who, x in SEATS:
        b = crest(x) + 4
        shade(cv, x - 12, x + 12, b, 26, (x - MOON[0]) * 0.012)
    # 지팡이는 주술사 손 뒤에 선다
    s = Cv(16, 60)
    s.rect(7, 12, 2, 46, DIRT[2]).rect(8, 12, 1, 46, DIRT[0])
    s.grid(2, 1, ["...a..a....", "..ab..ba...", ".ab....ba..", ".ab....ba..", ".ab....bb..", "..ab..bb...", "...abbb....", "....ab.....", "....ab....."], {"a": DIRT[3], "b": DIRT[1]})
    s.oval(4, 2, 7, 7, FIRE[1]).oval(5, 2, 5, 6, FIRE[2]).oval(5, 3, 4, 4, FIRE[3]).rect(6, 3, 2, 2, FIRE[4])
    cv.paste(s.outline(), 285, crest(293) - 54)
    for who, x in SEATS:
        cv.paste(draw[who](), x - MID, crest(x) + 4 - 52)
    # 칼: 왼쪽 끝에 비스듬히 꽂혀 있다
    k = Cv(20, 44)
    for j in range(24):
        cx = 10 + round(j * 0.12)
        k.px(cx - 1, 14 + j, BLUE[4]).px(cx, 14 + j, STEEL[3]).px(cx + 1, 14 + j, STEEL[1])
    k.rect(6, 12, 8, 2, BRASS[2]).rect(6, 12, 3, 1, BRASS[3]).rect(9, 5, 2, 7, LACQ[2]).px(9, 5, LACQ[4]).rect(8, 3, 4, 2, BRASS[2])
    cv.paste(k.outline(), 217, crest(228) - 34)
    # 먼지떨이: 도사가 오른손에 들었다. 흰 털이 밖으로 휘어 늘어진다
    w = Cv(26, 40)
    w.line([(5, 34), (10, 13)], DIRT[1], 2).line([(5, 34), (10, 13)], DIRT[3])
    hair = Art(26, 40)
    hair.limb([(10, 10), (14, 6.4), (18.6, 9.4), (20, 17), (18.6, 25)], [1.6, 2.8, 3.6, 3.4, 1.0], [NIGHT[4], STEEL[3], STEEL[4], WHITE])
    for q in ([(15, 7), (17, 12), (17, 20)], [(19, 9), (20, 15), (19, 23)]):
        hair.line(q, NIGHT[4])
    w.paste(hair.cv, 0, 0)
    w.rect(9, 11, 3, 2, BRASS[2]).px(9, 11, BRASS[3])
    cv.paste(w.outline(), 340, crest(348) - 40)
    h = Art(12, 12)
    h.ell(5, 5, 2, 1.9, P["skin"][1:])
    cv.paste(h.outline().cv, 342, crest(348) - 14)
    # 동동주 호리병과 잔
    g = Cv(20, 22)
    g.oval(2, 9, 10, 10, DIRT[2]).oval(3, 10, 6, 6, DIRT[3]).oval(4, 11, 3, 3, DIRT[5]).oval(4, 4, 6, 6, DIRT[2]).oval(5, 4, 3, 4, DIRT[4]).rect(6, 1, 3, 3, LACQ[2]).rect(4, 9, 6, 1, RED[2])
    g.rect(14, 15, 5, 3, IVORY[2]).rect(14, 15, 5, 1, WHITE).rect(15, 18, 3, 1, IVORY[1])
    cv.paste(g.outline(), 356, crest(364) - 13)


def pampas(cv: Cv, x: int, base: int, h: int, lean: float, seed: int) -> None:
    """앞쪽 억새 한 줄기"""
    r = rng(seed)
    pts = []
    for j in range(h):
        t = j / h
        pts.append((round(x + lean * h * t * t), base - j))
    for i, (px, py) in enumerate(pts):
        cv.px(px, py, NIGHT[1] if i % 7 else WATER[1])
    side = 1 if lean > 0 else -1
    bx, by = pts[int(h * 0.62)]
    hairs = 9
    for k in range(hairs):  # 이삭. 가는 털이 한곳에서 부챗살로 퍼져 바람 쪽으로 처진다
        q = k / (hairs - 1)
        ln = h * (0.44 - 0.17 * q) * r.uniform(0.85, 1.1)
        ang = math.radians(84 - 46 * q + r.uniform(-4, 4))
        fx, fy = bx + side * q * 1.5, by + q * 4
        for j in range(int(ln)):
            t = j / ln
            cv.px(round(fx), round(fy), [NIGHT[2], NIGHT[3], NIGHT[4], BLUE[4]][min(3, int((1 - q) * 1.6 + t * 1.9))] if q < 0.8 else NIGHT[2])
            fx += side * math.cos(ang)
            fy -= math.sin(ang)
            ang -= 0.030 + 0.035 * t
    for q in range(3):  # 밑동에서 활처럼 휘는 긴 잎
        s = -1 if q == 1 else 1
        ln, sweep = h * r.uniform(0.34, 0.62), r.uniform(0.35, 0.8)
        for j in range(int(ln)):
            t = j / ln
            cv.px(round(x + s * sweep * ln * t * t), round(base - 6 - ln * (t - 0.32 * t ** 3)), WATER[0] if t < 0.55 else WATER[1] if t < 0.9 else TEAL[1])


def sotdae(cv: Cv, x: int, h: int, bird: int) -> None:
    """솟대. 장대 끝에 나무 오리가 앉아 있다"""
    b = crest(x) + 4
    k = Cv(28, h + 14)
    lit = 1 if x < MOON[0] else 0
    k.rect(12, 10, 2, h + 3, ROCK[0]).rect(12 + lit, 10, 1, h + 3, NIGHT[3])
    k.rect(6, 9, 14, 1, ROCK[1])
    k.grid(3, 0, ["..aaa..............", ".akbba.............", "aabbbb.............", "...cbb..........aa.", "...cbbaaaaaa..aab..", "....cbbbbbbbaabbb..", "....ccbbbbbbbbcc...", ".....cccccccc......", ".......cc.cc......."],
           {"a": BLUE[4], "b": NIGHT[3], "c": NIGHT[2], "k": INK})
    if bird < 0:
        k = k.flip()
    cv.paste(k.outline(), x - 14, b - h - 13)


def title_near() -> Cv:
    cv = Cv(W, H)
    hill(cv)
    shade(cv, 374, 400, crest(376) + 6, 34, 0.5)
    sotdae(cv, 96, 74, 1)
    sotdae(cv, 118, 60, -1)
    tree = Cv(W, H)
    willow(tree)
    x, y = mesh(W, H)
    put(tree, (y > np.array([crest(i + 8) + 5 for i in range(W)])) & (np.abs(x - 380) < 40), None)
    cv.paste(tree, 8, 0)
    r = rng(91)
    for x in range(364, 416):  # 밑동을 덮는 풀
        for j in range(1 + int(r.integers(0, 4))):
            cv.px(x, crest(x) + 7 - j, [TEAL[0], LEAF[1], TEAL[1], TEAL[1]][j] if x < 392 else [WATER[0], LEAF[0], TEAL[0], TEAL[0]][j])
    people(cv)
    r = rng(90)
    for i in range(46):
        left = i % 2 == 0
        q = r.random() ** 1.5
        x = round(q * 120) if left else W - 1 - round(q * 120)
        pampas(cv, x, H + 6, round(78 - q * 40 + r.random() * 16), (0.22 + r.random() * 0.25) * (1 if left else -1) * (1 if r.random() < 0.8 else -0.6), 900 + i)
    return cv


# ---------------------------------------------------------------- 제목 글씨

LW, LH = 230, 72
# 획 = (붓이 지나는 점과 굵기, 마른 붓 자국이 시작되는 비율)
Stroke = tuple[list[tuple[float, float, float]], float]


def ring(cx: float, cy: float, rx: float, ry: float, r: float) -> Stroke:
    """이응. 왼쪽 위에서 붓을 대고 돌아온다"""
    pts = []
    for i in range(15):
        a = math.radians(-128 - i * 26.5)
        k = r * (1.0 + 0.30 * math.cos(math.radians(i * 26.5 - 60)))
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), k))
    return pts, 9


GLYPHS: list[tuple[int, list[Stroke]]] = [
    (3, [  # 섭
        ([(17, 2, 2.6), (20, 6, 4.4), (16, 17, 3.4), (9, 26, 2.4), (0, 34, 0.7)], 9),
        ([(17, 15, 2.0), (22, 21, 3.2), (28, 27, 4.4), (32, 29, 2.4)], 9),
        ([(27, 14, 2.6), (33, 13, 2.4), (40, 11, 2.4)], 9),
        ([(41, -1, 2.6), (44, 4, 5.4), (44, 15, 3.4), (43, 27, 2.8), (42, 35, 0.9)], 9),
        ([(12, 37, 2.4), (15, 41, 4.4), (15, 51, 3.4), (16, 61, 3.2)], 9),
        ([(40, 35, 2.4), (43, 39, 4.6), (42, 51, 3.4), (40, 62, 3.0), (39, 67, 0.9)], 9),
        ([(17, 48, 2.2), (28, 47, 2.0), (40, 46, 2.4)], 9),
        ([(17, 60, 3.0), (28, 59, 2.5), (39, 58, 2.8)], 9),
    ]),
    (54, [  # 종
        ([(7, 10, 2.6), (12, 7, 4.2), (27, 6, 2.8), (40, 3, 4.4), (45, 6, 2.2)], 9),
        ([(28, 8, 2.8), (24, 15, 3.6), (15, 23, 2.5), (3, 30, 0.7)], 9),
        ([(25, 15, 2.0), (33, 19, 3.2), (43, 24, 4.6), (48, 26, 2.2)], 9),
        ([(28, 24, 2.6), (27, 34, 2.8)], 9),
        ([(0, 37, 2.2), (5, 39, 4.8), (21, 37, 2.8), (39, 34, 3.8), (52, 33, 3.0)], 0.60),
        ring(26, 54, 13.5, 9.4, 3.3),
    ]),
    (104, [  # 전
        ([(4, 11, 2.4), (8, 8, 4.2), (20, 7, 2.8), (29, 4, 4.0), (33, 7, 2.0)], 9),
        ([(20, 9, 2.8), (16, 18, 3.6), (8, 28, 2.4), (-2, 37, 0.7)], 9),
        ([(16, 18, 2.0), (22, 24, 3.2), (29, 30, 4.4), (33, 32, 2.2)], 9),
        ([(28, 20, 2.8), (34, 19, 2.4), (41, 17, 2.4)], 9),
        ([(43, -1, 2.8), (46, 4, 5.8), (46, 17, 3.6), (45, 33, 2.8), (44, 48, 0.8)], 9),
        ([(9, 40, 2.4), (12, 44, 4.4), (12, 53, 3.4), (16, 61, 4.0), (30, 62, 3.0), (42, 59, 3.8), (49, 54, 1.0)], 9),
    ]),
    (155, [  # 야
        ring(13, 31, 11.2, 15.4, 3.5),
        ([(32, -1, 2.8), (35, 5, 6.2), (35, 21, 4.0), (35, 42, 3.4), (34, 56, 2.4), (32, 67, 0.7)], 9),
        ([(36, 24, 3.0), (44, 23, 2.8), (52, 19, 4.4), (56, 20, 2.2)], 9),
        ([(36, 41, 3.0), (43, 41, 3.2), (56, 39, 3.6)], 9),
    ]),
]


def brush(mask: np.ndarray, dry: np.ndarray, st: Stroke, ox: float, oy: float, seed: int) -> None:
    """기울어진 붓끝으로 한 획을 긋는다. dry에는 마른 붓이 비운 줄을 남긴다"""
    pts, from_t = st
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    s = spline([(px * 0.92 + ox, py * 0.93 + oy, r * 0.90) for px, py, r in pts], 24)
    r = np.maximum(s[:, 2], 0.5)
    dx, dy = x[..., None] - s[:, 0], y[..., None] - s[:, 1]
    # 붓끝은 오른쪽 위로 기운 타원이라 가로획보다 세로획이 굵다
    u, v = dx * 0.80 - dy * 0.60, dx * 0.60 + dy * 0.80
    k = np.hypot(u / 1.24, v / 0.74) / r
    j = k.argmin(-1)
    kk = np.take_along_axis(k, j[..., None], -1)[..., 0]
    wob = (fbm(x, y, 5, 5, seed, 2) - 0.5) * 0.22
    m = kk + wob <= 1
    t = j / (len(s) - 1)
    g = np.gradient(s[:, :2], axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    side = -np.take_along_axis(dx, j[..., None], -1)[..., 0] * g[j, 1] + np.take_along_axis(dy, j[..., None], -1)[..., 0] * g[j, 0]
    lane = rng(seed).random(40)[np.clip(np.round(side + 20).astype(int), 0, 39)]
    gone = m & (t > from_t + lane * 0.42) & (lane < 0.60)  # 끝에서 붓이 갈라진다
    dry[m] = False
    mask |= m
    dry |= gone


def title_logo() -> Cv:
    cv = Cv(LW, LH)
    mask, dry = np.zeros((LH, LW), bool), np.zeros((LH, LW), bool)
    for g, (ox, strokes) in enumerate(GLYPHS):
        one, gone = np.zeros_like(mask), np.zeros_like(mask)
        for i, st in enumerate(strokes):
            brush(one, gone, st, ox, 4, 1000 + g * 20 + i)
        halo = np.zeros_like(mask)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                halo |= moved(one, dx, dy)
        mask = mask & ~halo | one  # 앞 글자와 닿는 자리는 틈을 낸다
        dry |= gone
    mask &= ~dry
    y, x = np.mgrid[0:LH, 0:LW]
    # 마지막 글자의 아래 곁줄기가 네모난 점으로 흩어진다. 뿌리는 붙어 있고 끝으로 갈수록 잘고 성기다
    r = rng(1104)
    left = 155 + 40
    mask &= ~((x >= left) & (y > 31))
    glitch = np.zeros((LH, LW), int)
    for i, cx in enumerate(range(left, LW - 4, 4)):
        t = i / 8
        for row in range(-4, 6):
            cy = 40 + row * 4 - round(t * 6)
            core = row in (0, 1)
            p = min(1.0, 1.5 - t * 1.25) if core else 0.78 * math.exp(-((abs(row - 0.5) - 1) / 2.0) ** 2) * min(1, t * 1.6) * (1.2 - t * 0.7)
            if r.random() < p:
                k = 4 if core and t < 0.5 else 3 if r.random() < 1.2 - t * 0.7 else 2
                mask[cy:cy + k, cx:cx + k] = True
                if t >= 0.3 and r.random() < 0.36:
                    glitch[cy:cy + k, cx:cx + k] = 1 + (r.random() < 0.45)
    # 글자 면: 위는 달빛, 아래로 갈수록 놋쇠빛
    n = fbm(x.astype(float), y.astype(float), 9, 3, 1101, 2) - 0.5
    lev = np.clip(np.floor(4.0 - (y / LH) ** 1.6 * 3.1 + n * 1.1), 0, 3).astype(int)
    face = [BRASS[2], BRASS[3], PAPER[3], IVORY[3]]
    for i, c in enumerate(face):
        put(cv, mask & (lev == i), c)
    put(cv, mask & ~moved(mask, 0, 1) & ~moved(mask, 1, 0), WHITE)
    put(cv, mask & ~moved(mask, 0, 1) & (lev < 3) & moved(mask, 1, 0), IVORY[3])
    low = mask & ~moved(mask, 0, -1)
    put(cv, low & (lev >= 2), PAPER[2])
    put(cv, low & (lev < 2), BRASS[1])
    put(cv, mask & (glitch == 1), VOID[3])
    put(cv, mask & (glitch == 2), VOID[4])
    # 두께와 외곽선
    base = mask.copy()
    under = Cv(LW, LH)
    thick = moved(base, 1, 1) | moved(base, 1, 2) | moved(base, 0, 1) | moved(base, 0, 2)
    ink = np.zeros_like(base)
    for m in (base, thick):
        for q in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            ink |= moved(m, *q)
    put(under, ink, INK)
    put(under, thick & ~moved(base, 0, 1), LACQ[0])
    put(under, moved(base, 0, 1) | moved(base, 1, 1), LACQ[2])
    under.paste(cv, 0, 0)
    return under


# ---------------------------------------------------------------- 사냥터 지도

MW, MH = 288, 300
SPOTS: dict[str, tuple[int, int]] = {
    "town": (56, 246), "meadow": (146, 250), "ratden": (232, 226), "foxden": (238, 154),
    "goblin": (160, 164), "haunt": (54, 158), "lake": (74, 84), "void": (176, 58),
}
# 길이 지나는 점. 이름은 그곳의 발치
TRAIL: list[str | Pt] = ["town", (100, 268), "meadow", (188, 266), "ratden", (262, 194), "foxden", (204, 176), "goblin",
                         (112, 186), "haunt", (24, 126), "lake", (124, 104), "void"]


def map_paper() -> Cv:
    """낡은 한지. 가장자리는 닳고, 하늘문 쪽 귀퉁이는 네모나게 지워진다"""
    cv = Cv(MW, MH)
    x, y = mesh(MW, MH)
    edge = np.minimum(np.minimum(x, MW - 1 - x), np.minimum(y, MH - 1 - y))
    rag = fbm(x, y, 7, 7, 1200, 3) * 5 + fbm(x, y, 34, 34, 1201, 1) * 5
    m = edge > rag - 1.5
    r = rng(1202)
    for cy in range(0, 72, 6):
        for cx in range(MW - 72, MW, 6):
            q = ((MW - cx) + cy * 1.1) / 74
            if r.random() > q * 1.45 - 0.42:
                m[cy:cy + 6, cx:cx + 6] = False
    n = fbm(x, y, 40, 34, 1203, 3)
    fine = fbm(x, y, 5, 2.4, 1204, 2)
    lev = 2.75 + (n - 0.5) * 2.4 + (fine - 0.5) * 0.7
    d = edge - rag
    lev = np.where(d < 14, lev - np.clip((14 - d) / 9, 0, 1.6), lev)
    lay(cv, tidy(np.clip(np.floor(lev), 0, 3), 3), PAPER, m)
    a = solid(cv)
    for fx in (96, 192):  # 접은 자국
        put(cv, a & (np.abs(x - fx) < 0.6) & (fine > 0.36), PAPER[1])
        put(cv, a & (np.abs(x - fx - 1) < 0.6) & (fine > 0.5), PAPER[3])
    for fy in (100, 200):
        put(cv, a & (np.abs(y - fy) < 0.6) & (fine > 0.36), PAPER[1])
        put(cv, a & (np.abs(y - fy - 1) < 0.6) & (fine > 0.5), PAPER[3])
    for _ in range(90):  # 닥나무 실
        px, py, ln = int(r.integers(8, MW - 12)), int(r.integers(8, MH - 8)), int(r.integers(2, 6))
        for j in range(ln):
            if a[py + j // 3, px + j]:
                cv.px(px + j, py + j // 3, PAPER[1] if px % 3 else PAPER[3])
    rim_ = a & ~(moved(a, 1, 0) & moved(a, -1, 0) & moved(a, 0, 1) & moved(a, 0, -1))
    put(cv, moved(rim_, 0, -1) & a, DIRT[3])
    put(cv, rim_, DIRT[1])
    return cv


def map_peak(cv: Cv, x: int, y: int, w: int, h: int, seed: int, tint: Sequence[str]) -> None:
    """먹선으로 그린 산. 왼쪽은 종이빛, 오른쪽은 옅은 채색"""
    r = rng(seed)
    top = []
    for i in range(-w, w + 1):
        u = abs(i) / w
        top.append(round(h * (1 - u) ** 1.08 * (1 + 0.10 * math.sin(i * 0.9 + seed)) + r.uniform(0, 1.0)))
    for i in range(-w, w + 1):
        t = top[i + w]
        for j in range(t + 1):
            v = j / max(1, h)
            fold = math.sin((i * 0.8 + j * 0.45) * 0.62 + seed)
            k = (1 if i > -j * 0.12 else 0) + (fold > 0.55) - (v < 0.12)
            cv.px(x + i, y - j, tint[int(np.clip(k, 0, 2))])
        cv.px(x + i, y - t, DIRT[0])
        if 0 < i + w and abs(top[i + w] - top[i + w - 1]) > 1:
            lo, hi = sorted((top[i + w], top[i + w - 1]))
            for j in range(lo, hi):
                cv.px(x + i - (top[i + w] < top[i + w - 1]), y - j, DIRT[0])
    for j in range(2, int(h * 0.55)):  # 산등 줄기
        if j % 7 != 3:
            cv.px(x + round(math.sin(j * 0.5 + seed) * 1.2 + j * 0.16), y - h + j + 1, DIRT[1])


def map_pine(cv: Cv, x: int, y: int) -> None:
    cv.rect(x, y - 2, 1, 3, DIRT[0])
    cv.grid(x - 3, y - 8, ["...k...", "..kgk..", ".kgsgk.", "..ksk..", ".kgssk.", "kgsssgk", ".kkkkk."], {"k": LEAF[0], "g": GRASS[4], "s": LEAF[2]})


def map_grass(cv: Cv, x: int, y: int) -> None:
    cv.dots([(x, y), (x, y - 1), (x + 2, y), (x + 2, y - 1), (x + 2, y - 2), (x + 4, y)], GRASS[3])


def foot(name: str) -> Pt:
    x, y = SPOTS[name]
    return x, y + 15


def map_river(cv: Cv) -> np.ndarray:
    x, y = mesh(MW, MH)
    s = spline([(80, 96, 3.2), (98, 112, 3.4), (110, 134, 3.6), (104, 160, 3.8), (92, 186, 4.0), (96, 212, 4.4), (108, 238, 4.6), (102, 266, 5.2), (92, 300, 6.4)], 30)
    dist = np.min(np.hypot(x[..., None] - s[:, 0], y[..., None] - s[:, 1]) - s[:, 2], -1)
    a = solid(cv)
    m = (dist < 0) & a
    put(cv, (dist < 2.2) & a, PAPER[1])
    put(cv, (dist < 1.1) & a, WATER[1])
    put(cv, m, WATER[3])
    put(cv, m & (dist > -1.4) & moved(~m, 1, 0), WATER[2])
    wave = np.sin(y * 0.75 + np.sin(x * 0.9) * 1.6) > 0.86
    put(cv, m & wave & (dist < -1.2), WATER[4])
    return m


def map_trail(cv: Cv, river: np.ndarray) -> None:
    """붉은 점선 길. 강을 만나면 나무다리를 놓는다"""
    pts = [foot(p) if isinstance(p, str) else p for p in TRAIL]
    s = spline([(px, py, 1) for px, py in pts], 60)[:, :2]
    seg = np.hypot(*np.diff(s, axis=0).T)
    at = np.concatenate([[0], np.cumsum(seg)])
    run = np.arange(0, at[-1], 0.5)
    q = np.stack([np.interp(run, at, s[:, 0]), np.interp(run, at, s[:, 1])], 1)
    wet = [bool(river[min(MH - 1, round(py)), min(MW - 1, round(px))]) for px, py in q]
    for (px, py) in q[::3]:  # 다져진 길바닥
        cv.oval(round(px) - 3, round(py) - 2, 7, 5, PAPER[1])
    for (px, py) in q[::3]:
        cv.oval(round(px) - 2, round(py) - 1, 5, 3, PAPER[3])
    for k, (px, py) in enumerate(q):
        if (k * 0.5) % 8 < 4.5 and not wet[k]:
            cv.rect(round(px), round(py), 2, 2, RED[1])
    k = 0
    while k < len(q):
        if wet[k]:
            e = k
            while e < len(q) and wet[e]:
                e += 1
            x0, x1 = sorted((round(q[k][0]), round(q[min(e, len(q) - 1)][0])))
            if x1 - x0 >= 4:
                y0 = round((q[k][1] + q[min(e, len(q) - 1)][1]) / 2)
                b = Cv(MW, MH)
                for i in range(x0 - 4, x1 + 5):
                    t = (i - x0 + 4) / (x1 - x0 + 8)
                    up = round(math.sin(t * math.pi) * 3)
                    b.rect(i, y0 - 2 - up, 1, 5, DIRT[4] if (i - x0) % 3 else DIRT[2]).px(i, y0 + 2 - up, DIRT[1])
                cv.paste(b.outline(DIRT[0]), 0, 0)
            k = e
        k += 1


def spot_town(a: Art) -> None:
    """버들골: 큰 버드나무와 초가"""
    a.limb([(24, 40), (23, 30), (25, 20)], [2.8, 2.2, 1.6], DIRT[:3])
    G = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    for i in range(11, 39):  # 뒤쪽 가지
        u = (i - 24.5) / 14
        for j in range(12 + round(5 * u ** 4), 24 + int(5 * abs(math.sin(i * 1.3)) + 3 * abs(u))):
            a.cv.px(i, j, G[0])
    for cx, cy, rx, ry in ((32, 13.5, 6.6, 6), (17, 13.5, 6.6, 6), (24.5, 9, 10, 7.4)):
        a.ell(cx, cy, rx, ry, G, sep=LEAF[0])
    for i in range(8, 42):  # 앞쪽 가지. 셋에 하나는 비워 가닥이 보이게 한다
        if i % 3 == 2:
            continue
        u = (i - 24.5) / 16.5
        y0 = 8 + round(5 * u * u + 8 * u ** 6) + (i % 3)
        ln = round((9 + 11 * abs(u) ** 0.7 - 7 * u ** 6) * (0.82 + 0.3 * math.sin((i // 3) * 2.1)))
        for j in range(ln):
            v = 3.3 - (u + 1) * 0.9 - 1.5 * j / ln + (0.7 if i % 3 == 0 else -0.3) + (0.9 if j >= ln - 2 else 0)
            a.cv.px(i, y0 + j, G[int(np.clip(v, 0, 4))])
    for cx, by, k in ((11, 42, 9), (37, 43, 9)):
        a.poly([(cx - k + 3, by - 7), (cx + k - 3, by - 7), (cx + k - 3, by), (cx - k + 3, by)], PAPER[2], sep=INK, full=True)
        a.line([(cx - k + 3, by), (cx + k - 3, by)], DIRT[1])
        a.line([(cx - 4, by - 6), (cx - 4, by)], DIRT[1])
        a.poly([(cx - 1, by - 5), (cx + 3, by - 5), (cx + 3, by - 1), (cx - 1, by - 1)], FIRE[3])
        a.line([(cx + 1, by - 5), (cx + 1, by - 1)], DIRT[1])
        a.ell(cx, by - 8, k, 5.4, DIRT[1:6], sep=INK, clip=a.yy < by - 5.5)
        a.line([(cx - k, by - 6), (cx + k, by - 6)], DIRT[1])


def spot_meadow(a: Art) -> None:
    """성 밖 풀밭: 둥근 언덕과 나무, 갈기를 세운 멧돼지"""
    a.ell(31, 39, 15, 12, GRASS[1:6], clip=a.yy < 43)
    a.limb([(33, 29), (33, 20)], [1.7, 1.4], DIRT[:3], sep=INK)
    for q in ((37, 15, 6, 5), (29, 16, 6, 5), (33, 11, 7, 6)):
        a.ell(*q, LEAF, sep=LEAF[0])
    a.ell(15, 43, 14, 12, GRASS[1:6], sep=GRASS[0], clip=a.yy < 43)
    for x, y, c in ((7, 38, RED[2]), (20, 38, BRASS[3]), (38, 37, RED[2]), (30, 40, IVORY[3]), (42, 40, BRASS[3])):
        a.px([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], c)
        a.px([(x, y)], DIRT[1])
    F = DIRT[1:5]
    for x in (13, 25):
        a.limb([(x, 25), (x, 31)], [2, 1.5], DIRT[:2], sep=INK, full=True)
    for x, y in ((9, 16), (12, 14), (15, 13), (18, 13), (21, 14), (24, 16)):  # 곤두선 갈기
        a.poly([(x - 2, y + 5), (x + 2, y - 5), (x + 3, y + 5)], HAIR[2], sep=HAIR[0])
    a.ell(19, 22.6, 9.8, 7, F, sep=INK, full=True)
    a.limb([(21.6, 27), (21, 32)], [2.4, 1.8], F[:3])
    a.limb([(10.6, 27), (10, 32)], [2.4, 1.8], F[:3], sep=INK, full=True)
    a.limb([(12, 21), (7, 23.4), (3, 25)], [6, 4.4, 2.7], F, sep=INK, full=True, bias=0.1)
    a.poly([(12, 18), (17, 12), (17, 20)], DIRT[2], sep=INK, full=True)
    a.poly([(1, 24), (2, 24), (2, 27), (1, 27)], SKIN[2], sep=INK)
    a.line([(7, 18), (11, 20)], IVORY[2])
    a.px([(9, 21), (10, 21)], BRASS[3])
    a.px([(8, 20), (8, 21), (9, 20)], INK)
    a.line([(14, 23), (13, 26)], IVORY[1])
    a.poly([(10, 27), (6, 28), (4, 25), (5, 20), (6, 24), (8, 26)], IVORY[3], sep=DIRT[0], full=True)


def cave(a: Art, ramp: Sequence[str], seed: int, dark: str) -> None:
    """굴 어귀. 큰 바위를 쌓고 가운데를 비운다"""
    r = rng(seed)
    low = a.yy < 43
    a.ell(24, 30, 17, 18, ramp[:3], clip=low)
    for cx, cy, rx, ry in ((13, 20, 7, 6), (36, 21, 7.4, 6.4), (25, 14, 8.6, 6), (18, 14.5, 5, 4.4), (32, 15.5, 5, 4.4),
                           (8.5, 30, 6, 6.6), (40, 31, 6, 6.6), (6.5, 39, 6, 5.6), (41.5, 40, 6, 5.4), (13, 25, 4, 3.6), (36, 26, 4, 3.6)):
        a.ell(cx, cy, rx, ry, ramp, rot=r.uniform(-20, 20), sep=ramp[0], full=True, clip=low)
    for q in ([(12, 17), (15, 20), (14, 23)], [(38, 19), (36, 22)], [(26, 11), (24, 14)], [(8, 28), (10, 32)], [(41, 29), (39, 33)]):
        a.line(q, ramp[1])
    a.ell(24, 33, 10.5, 12, [dark], sep=INK, full=True, clip=low)
    a.poly([(14, 33), (34, 33), (34, 42), (14, 42)], dark)


def spot_ratden(a: Art) -> None:
    """쥐굴: 갓 쓰고 흰 옷 입은 쥐대감과 어둠 속 붉은 눈"""
    cave(a, ROCK[1:], 1310, INK)
    a.ell(22, 25, 14, 9, [INK])  # 갈색 얼굴이 바위에 묻히지 않게 어둠을 넓힌다
    for x, y in ((14, 32), (31, 32)):
        a.px([(x, y), (x + 3, y)], RED[2])
        a.px([(x, y - 1), (x + 3, y - 1)], RED[3])
    F = [HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
    a.limb([(33, 41), (39, 42), (43, 38), (40, 34), (44, 31)], [1.4, 1.2, 1, 0.8, 0.5], SKIN[:3], sep=INK, full=True)
    a.ell(25, 40, 10.4, 10.6, IVORY, sep=INK, clip=a.yy < 43, full=True)
    a.line([(21, 30), (25, 36), (30, 30)], IVORY[1])
    a.poly([(16, 38), (34, 38), (35, 40), (15, 40)], RED[2])
    a.line([(15, 40), (35, 40)], RED[1])
    a.ell(32, 20, 3.6, 3.8, SKIN[:3], sep=INK, full=True)
    a.limb([(25, 23), (19, 24.6), (13, 25.4)], [6.6, 4.8, 2.2], F, sep=INK, full=True, bias=0.12)
    a.ell(11.6, 24.4, 1.6, 1.5, SKIN[1:])
    a.px([(17, 21), (18, 21), (19, 21), (18, 22), (19, 22)], IVORY[3])
    a.px([(17, 22), (17, 20), (18, 20), (19, 20), (20, 20)], INK)
    a.px([(14, 28), (15, 28), (14, 29), (15, 29)], WHITE)
    a.line([(15, 26), (11, 28), (9, 31)], IVORY[2])
    a.ell(25, 15, 12, 2.5, [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)
    a.poly([(21, 14), (22, 6), (29, 6), (30, 14)], HAIR[1], sep=INK, full=True)
    a.line([(23, 7), (22, 12)], HAIR[3])
    a.line([(21, 13), (30, 13)], INK)


def spot_foxden(a: Art) -> None:
    """여우굴: 보랏빛 굴에서 내민 흰 구미호 얼굴과 여우불"""
    cave(a, [PURPLE[0], PURPLE[1], STEEL[1], PURPLE[2], IVORY[1]], 1320, VOID[1])
    F = IVORY[1:]
    a.ell(24, 41, 8, 9, IVORY[:3], sep=INK, clip=a.yy < 43, full=True)
    for s in (-1, 1):
        a.poly([(24 + s * 2, 19), (24 + s * 9, 7), (24 + s * 10, 21)], F[2 if s < 0 else 1], sep=INK, full=True)
        a.poly([(24 + s * 5, 17), (24 + s * 8, 11), (24 + s * 8, 19)], RED[2])
    jaw = [(15, 25), (33, 25), (29, 31), (25, 34), (23, 34), (19, 31)]
    a.poly(jaw, INK, sep=INK, full=True)
    a.ell(24, 23.5, 9.8, 7.4, F, sep=INK, full=True)
    a.poly(jaw, IVORY[3])
    a.poly([(33, 25), (27, 27), (25, 34), (29, 31)], IVORY[2])
    a.line([(17, 21), (20, 23), (21, 23)], INK)
    a.line([(31, 21), (28, 23), (27, 23)], INK)
    a.px([(18, 23), (19, 23), (29, 23), (30, 23)], BRASS[2])
    a.px([(17, 23), (31, 23), (24, 18), (24, 19)], RED[2])
    a.poly([(23, 30), (25, 30), (24, 31)], INK)
    a.line([(20, 35), (24, 39), (28, 35)], RED[2])
    B = P["foxfire"]
    for x, y in ((6, 18), (42, 16)):
        a.limb([(x, y), (x + 0.6, y - 4), (x - 0.6, y - 8)], [2.7, 1.8, 0.6], B[:3])
        a.ell(x, y, 1.4, 1.4, [B[3]])


def spot_goblin(a: Art) -> None:
    """도깨비 고개: 장승 한 쌍과 방망이"""
    a.ell(24, 42, 20, 7, GRASS[1:5], clip=a.yy < 43)
    for x, hat, col in ((13, True, LACQ), (35, False, DIRT)):
        a.limb([(x, 46), (x, 14)], [4.6, 4.8], [col[0], col[1], col[2], col[3]], sep=INK, clip=a.yy < 43)
        if hat:
            a.poly([(x - 7, 12), (x + 7, 12), (x + 7, 10), (x - 7, 10)], HAIR[1], sep=INK, full=True)
            a.poly([(x - 4, 10), (x + 4, 10), (x + 3, 5), (x - 3, 5)], HAIR[2], sep=INK, full=True)
        else:
            a.ell(x, 10, 5.4, 4, HAIR[:3], sep=INK, full=True)
            a.line([(x - 6, 9), (x + 6, 9)], RED[2])
        a.ell(x - 2.4, 17, 2, 2.2, [IVORY[3]], sep=INK, full=True)
        a.ell(x + 2.4, 17, 2, 2.2, [IVORY[3]], sep=INK, full=True)
        a.px([(x - 2, 17), (x + 2, 17), (x - 2, 18), (x + 2, 18)], INK)
        a.ell(x, 21.5, 1.8, 1.8, [col[4]], sep=col[0], full=True)
        a.poly([(x - 3, 25), (x + 3, 25), (x + 3, 28), (x - 3, 28)], RED[1])
        for i in (-3, -1, 1, 3):
            a.px([(x + i, 25), (x + i, 28)], IVORY[3])
        a.line([(x, 31), (x, 40)], IVORY[2])
        a.px([(x - 1, 33), (x + 1, 36)], IVORY[2])
    B = P["foxfire"]
    a.limb([(24, 29), (24.8, 24), (23, 18)], [3.6, 2.6, 0.7], B[:3], sep=B[0], full=True)
    a.ell(24, 29, 2, 2.2, [B[3]])
    a.px([(23, 29), (25, 29)], INK)
    a.limb([(19, 41), (29, 36)], [1.3, 2.8], DIRT[1:5], sep=INK, full=True)
    a.px([(27, 35), (30, 34), (29, 38), (25, 38)], DIRT[5])


def spot_haunt(a: Art) -> None:
    """달 없는 절: 기운 기와지붕, 부적, 꺼져 가는 등"""
    a.poly([(8, 38), (40, 38), (43, 43), (5, 43)], ROCK[3], sep=INK)
    a.line([(8, 38), (40, 38)], ROCK[5])
    a.line([(6, 41), (42, 41)], ROCK[1])
    a.poly([(10, 24), (38, 24), (38, 37), (10, 37)], PURPLE[0])
    for x in (11, 19, 29, 37):
        a.line([(x, 24), (x, 37)], LACQ[2])
        a.line([(x + 1, 24), (x + 1, 37)], LACQ[0])
    a.poly([(21, 26), (28, 26), (28, 37), (21, 37)], INK)
    a.px([(23, 30), (26, 30), (23, 31), (26, 31)], IVORY[3])
    for x, y in ((14, 27), (32, 29)):
        a.poly([(x, y), (x + 3, y), (x + 3, y + 6), (x, y + 6)], BRASS[3])
        a.line([(x + 1, y + 1), (x + 2, y + 3)], RED[2])
        a.line([(x + 2, y + 3), (x + 1, y + 5)], RED[2])
    for x in range(3, 46):
        u = (x - 24) / 21
        lift = round(abs(u) ** 3 * 5)
        t = 24 - lift - round(12 * max(0, 1 - abs(u)) ** 0.62) - 1
        if x in (31, 32, 33):  # 무너진 자리
            t += 4
        for y in range(t, 25 - lift):
            v = (y - t) / 12
            g = (x - round(u * (1 - v) * 4)) % 4 == 0
            a.cv.px(x, y, STEEL[0] if g else STEEL[1] if u > 0.1 or v > 0.6 else STEEL[2])
        a.cv.px(x, 24 - lift, NIGHT[0])
    a.poly([(16, 9), (31, 9), (31, 11), (16, 11)], STEEL[3], sep=STEEL[0])
    a.line([(16, 11), (31, 11)], STEEL[1])
    a.cv.grid(33, 4, ["...kk..", "..kkkby", ".kkkk..", "kkkk...", "..y...."], {"k": INK, "b": INK, "y": BRASS[2]})  # 까마귀


def spot_lake(a: Art) -> None:
    """이무기 늪: 물에서 솟은 긴 몸"""
    a.ell(24, 36, 21, 8.4, WATER[1:4])
    a.ell(24, 35.4, 18, 6.2, [WATER[2], WATER[3]])
    S = BLUE[:4]
    for x, h in ((37, 8), (28, 12)):
        a.limb([(x - 5, 37), (x - 3, 37 - h * 0.8), (x + 1, 37 - h), (x + 4, 37 - h * 0.6), (x + 5, 37)], [2.6, 2.9, 3, 2.7, 2.2], S, sep=INK, full=True, bias=0.12)
    for q in ([(17, 9), (25, 7), (20, 14)], [(19, 13), (27, 14), (20, 19)], [(20, 18), (26, 21), (21, 25)]):  # 목 뒤 지느러미
        a.poly(q, TEAL[2], sep=INK, full=True)
        a.line([q[0], q[1]], TEAL[3])
    a.limb([(16, 38), (19, 30), (17, 22), (12, 16)], [3.6, 3.9, 3.6, 3.4], S, sep=INK, full=True, bias=0.12)
    a.limb([(14.4, 37), (16.6, 30), (14.6, 22.6)], [1.4, 1.6, 1.4], TEAL[2:])
    a.limb([(13, 16), (8, 18.4), (4.6, 18.6)], [2.8, 1.8, 1.2], TEAL[2:], sep=INK, full=True)
    a.limb([(14, 11), (9, 12.6), (4, 14)], [4.8, 3.6, 2.1], S, sep=INK, full=True, bias=0.2)
    a.px([(4, 17), (6, 17), (8, 17)], WHITE)
    a.limb([(15, 7), (19, 3)], [1.2, 0.6], BRASS[1:3], sep=INK, full=True)
    a.line([(8, 9), (12, 11)], INK)
    a.px([(9, 10), (9, 11), (10, 11), (11, 11)], BRASS[3])
    a.line([(4, 13), (1, 8)], IVORY[2])
    a.line([(6, 19), (3, 25)], IVORY[2])
    for x, y in ((17, 39), (24, 38), (33, 38), (41, 37)):
        a.line([(x - 3, y), (x + 3, y)], WATER[4])
    for x, y in ((9, 38), (31, 42)):
        a.ell(x, y, 3.6, 1.5, LEAF[2:4], sep=INK, full=True)
        a.ell(x, y - 2.4, 2.4, 1.9, P["rose"], sep=INK, full=True)
        a.px([(x, y - 3)], WHITE)


def spot_void(a: Art) -> None:
    """하늘문: 구름 위 돌문. 한쪽이 네모나게 지워진다"""
    for x, y, rx, ry in ((9, 40, 8, 5), (39, 40, 8, 5), (18, 42, 9, 4.5), (31, 42, 9, 4.5)):
        a.ell(x, y, rx, ry, [NIGHT[4], IVORY[2], IVORY[3]], sep=NIGHT[3], clip=a.yy < 45)
    a.poly([(14, 16), (34, 16), (34, 38), (14, 38)], VOID[0])
    a.poly([(16, 17), (32, 17), (32, 38), (16, 38)], VOID[1])
    a.ell(24, 29, 6, 9, [VOID[2]])
    a.ell(24, 30, 3, 6, [WATER[2]])
    a.ell(24, 31, 1.4, 4, [P["foxfire"][3]])
    a.px([(18, 20), (29, 22), (20, 34), (30, 35), (25, 19)], WHITE)
    for x in (10, 34):
        a.poly([(x, 15), (x + 4, 15), (x + 4, 39), (x, 39)], STEEL[2], sep=INK, full=True)
        a.line([(x, 15), (x, 39)], STEEL[4])
        a.line([(x + 4, 15), (x + 4, 39)], STEEL[1])
        for y in (21, 27, 33):
            a.line([(x, y), (x + 4, y)], STEEL[1])
    a.poly([(8, 11), (40, 11), (40, 14), (8, 14)], STEEL[2], sep=INK, full=True)
    a.line([(8, 11), (40, 11)], STEEL[4])
    for x in range(4, 45):
        u = (x - 24) / 20
        lift = round(abs(u) ** 3 * 4)
        t = 9 - lift - round(6 * max(0, 1 - abs(u)) ** 0.6)
        for y in range(t, 10 - lift):
            a.cv.px(x, y, BLUE[1] if x % 3 == 0 else BLUE[3] if y < t + 2 and x < 26 else BLUE[2])
    r = rng(1340)
    for cy in range(0, 30, 3):  # 오른쪽 위가 지워진다
        for cx in range(33, 48, 3):
            q = (cx - 33) / 15 - cy / 26
            if r.random() < q * 1.5 + 0.12:
                a.cv.rect(cx, cy, 3, 3, None)
    for x, y, c in ((40, 3, VOID[3]), (44, 8, BLUE[3]), (43, 15, STEEL[3]), (38, 0, BLUE[2]), (45, 20, VOID[4])):
        a.cv.rect(x, y, 2, 2, c)


def worldmap() -> Cv:
    cv = map_paper()
    paper = solid(cv)
    ground = cv.copy()
    # 곳마다 땅빛을 옅게 물들인다
    x, y = mesh(MW, MH)
    n = fbm(x, y, 9, 6, 1210, 3) - 0.5
    for name, c, d in (("town", GRASS[5], GRASS[4]), ("meadow", GRASS[5], GRASS[4]), ("ratden", DIRT[3], DIRT[2]), ("foxden", IVORY[1], ROCK[4]),
                       ("goblin", GRASS[5], GRASS[4]), ("haunt", IVORY[1], ROCK[4]), ("lake", TEAL[3], TEAL[2]), ("void", IVORY[2], STEEL[3])):
        sx, sy = SPOTS[name]
        q = np.hypot((x - sx) / 34, (y - sy - 10) / 20) + n * 0.9
        put(cv, (tidy((q < 0.98).astype(int), 2) > 0) & paper, PAPER[1])
        put(cv, (tidy((q < 0.84).astype(int), 2) > 0) & paper, c)
        put(cv, (tidy((q < 0.52).astype(int), 2) > 0) & paper, d)
    far = [PAPER[3], PAPER[1], GRASS[5]]
    cold = [PAPER[3], IVORY[1], NIGHT[4]]
    for i, (px, py, w, h, t) in enumerate(((250, 96, 17, 26, cold), (228, 104, 20, 34, cold), (268, 112, 14, 22, cold), (246, 114, 16, 18, far), (120, 44, 15, 24, cold), (102, 50, 12, 17, cold),
                                           (28, 52, 12, 20, cold), (42, 44, 10, 14, cold), (200, 116, 13, 17, far), (178, 122, 11, 12, far), (24, 206, 12, 17, far), (40, 210, 10, 12, far),
                                           (194, 212, 13, 18, far), (176, 216, 11, 13, far), (144, 214, 10, 12, far), (270, 270, 12, 16, far), (254, 276, 10, 12, far))):
        map_peak(cv, px, py, w, h, i + 3, t)
    river = map_river(cv)
    map_trail(cv, river)
    for px, py in ((128, 128), (138, 132), (150, 126), (28, 104), (18, 110), (214, 194), (190, 192), (74, 212), (126, 206), (66, 200), (206, 276), (216, 280), (184, 286), (262, 128), (76, 126), (34, 276), (24, 282), (130, 82), (20, 232)):
        map_pine(cv, px, py)
    for px, py in ((120, 282), (150, 284), (70, 278), (46, 282), (232, 268), (128, 152), (136, 192), (210, 132), (84, 176), (150, 96), (122, 222), (170, 234), (16, 186), (262, 246)):
        map_grass(cv, px, py)
    draw = {"town": spot_town, "meadow": spot_meadow, "ratden": spot_ratden, "foxden": spot_foxden,
            "goblin": spot_goblin, "haunt": spot_haunt, "lake": spot_lake, "void": spot_void}
    for name, (sx, sy) in SPOTS.items():
        a = Art(48, 48)
        draw[name](a)
        cv.paste(a.outline().cv, sx - 24, sy - 24)
    # 종이 밖으로 나간 붓질을 지운다
    out = arr(cv)
    keep = paper.copy()
    vx, vy = SPOTS["void"]
    keep[vy - 24:vy + 24, vx - 24:vx + 24] = True
    out[~keep] = 0
    edge_ = paper & (arr(ground)[:, :, :3] == np.array(rgba(DIRT[1])[:3])).all(-1)
    out[edge_] = rgba(DIRT[1])
    cv.im = Image.fromarray(out, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)
    # 지워진 귀퉁이에서 떨어져 나온 조각
    for px, py, k, c in ((252, 22, 4, PAPER[2]), (266, 44, 3, PAPER[1]), (272, 26, 3, PAPER[3]), (258, 14, 3, VOID[3]), (276, 54, 2, VOID[4]), (240, 12, 3, PAPER[2]), (280, 40, 2, PAPER[1]), (268, 10, 2, PAPER[2])):
        cv.rect(px, py, k, k, c)
    return cv


# ---------------------------------------------------------------- 상징과 미리보기

def symbol(n: int, rounded: bool) -> Cv:
    """달과 늘어진 버들가지"""
    cv = Cv(n, n)
    x, y = mesh(n, n)
    k = n / 48
    body = np.ones((n, n), bool)
    if rounded:
        c = 8 * k
        qx, qy = np.maximum(np.abs(x - (n - 1) / 2) - (n / 2 - c), 0), np.maximum(np.abs(y - (n - 1) / 2) - (n / 2 - c), 0)
        body = np.hypot(qx, qy) <= c
    mx, my, r = round(21.5 * k), round(27 * k), 15.5 * k
    d = np.hypot(x - mx, y - my)
    lay(cv, np.clip(np.floor(3.4 - (d - r) / (4.6 * k)), 0, 3), [NIGHT[0], BLUE[0], BLUE[1], BLUE[2]], body)
    for sx, sy in ((6, 8), (41, 43), (5, 42), (12, 5), (43, 27)):
        cv.px(round(sx * k), round(sy * k), BLUE[4])
    e = np.hypot(x - mx + r * 0.12, y - my + r * 0.14) / r
    lay(cv, np.where(e > 0.95, 0, np.where(e > 0.72, 1, 2)), [PAPER[2], PAPER[3], GLOW], d <= r)
    for ex, ey, er in ((-5, -4, 2.6), (3, 5, 3.4), (-6, 6, 1.8), (4, -6, 1.6)):
        put(cv, np.hypot(x - mx - round(ex * k), y - my - round(ey * k)) < er * k, PAPER[2])
    # 오른쪽 위에서 넘어온 가지. 달 앞의 잎은 어둡게, 밤하늘 앞의 잎은 밝게 찍는다
    bright = d <= r
    bough = spline([(50 * k, 6 * k, 1), (40 * k, 4 * k, 1), (30 * k, 5 * k, 1), (21 * k, 9 * k, 1)], 40)[:, :2]
    for px, py in bough:
        cv.rect(round(px), round(py), 2, 2 + (px > 36 * k), ROCK[1])
    for px, py in bough:
        cv.px(round(px), round(py), ROCK[4])
    for i, (sx, sy, ln) in enumerate(((44, 5, 36), (37, 4, 31), (30, 6, 22), (23, 8, 11))):
        m = round(ln * k)
        for j in range(m):
            t = j / m
            px, py = round(sx * k + math.sin(t * 2.4 + i) * 1.2 * k - t * 2.5 * k), round(sy * k) + j
            on = 0 <= px < n and 0 <= py < n and bright[py, px]
            stem, leaf, tip = (LEAF[0], LEAF[1], LEAF[2]) if on else (LEAF[2], LEAF[3], LEAF[4])
            cv.px(px, py, stem)
            if j % 4 == 1 and j < m - 3:  # 좁은 잎이 번갈아 비스듬히 처진다
                s = 1 if (j // 4 + i) % 2 else -1
                for q, dy, c in ((1, 0, leaf), (1, 1, leaf), (2, 1, tip), (2, 2, leaf), (2, 3, tip), (3, 3, leaf), (3, 4, tip)):
                    cv.px(px + s * q, py + dy, c)
        cv.px(px, py + 1, tip).px(px, py + 2, tip)
    a = arr(cv)
    a[~body] = 0
    cv.im = Image.fromarray(a, "RGBA")
    cv.d = ImageDraw.Draw(cv.im)
    if rounded:
        put(cv, body & ~(moved(body, 1, 0) & moved(body, -1, 0) & moved(body, 0, 1) & moved(body, 0, -1)), INK)
    return cv


def og(layers: dict[str, Cv], logo: Cv) -> Image.Image:
    """링크 미리보기. 400x210 장면을 세 배로 키운다"""
    cv = Cv(400, 210)
    cv.paste(layers["title_sky"], -8, -152)
    cv.paste(layers["title_far"], -203, -146)
    cv.paste(layers["title_mid"], -8, -172)
    cv.paste(layers["title_near"], -8, -186)
    cv.paste(logo, 4, 8)
    return grow(cv.im, 3)


def grow(im: Image.Image, k: int) -> Image.Image:
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


# ---------------------------------------------------------------- 검사와 저장

SIZES = {
    "title_sky.png": (640, 440), "title_far.png": (640, 440), "title_mid.png": (640, 440), "title_near.png": (640, 440),
    "title_logo.png": (LW, LH), "worldmap.png": (288, 300), "og.png": (1200, 630), "favicon2.png": (48, 48), "icon2-180.png": (180, 180),
    "icon2-192.png": (192, 192), "icon2-512.png": (512, 512),
}
OPAQUE = {"title_sky.png", "og.png", "icon2-180.png", "icon2-192.png", "icon2-512.png"}


def check(name: str, im: Image.Image) -> None:
    """크기, 공용 색, 반투명을 검사한다. 어긋나면 멈춘다"""
    if im.size != SIZES[name]:
        raise SystemExit(f"{name}: 크기 {im.size}, 기대 {SIZES[name]}")
    if bad := off_palette(im):
        raise SystemExit(f"{name}: 공용 색 밖 {bad}")
    alphas = set(np.unique(np.array(im)[:, :, 3]).tolist())
    want = {255} if name in OPAQUE else {0, 255}
    if alphas != want:
        raise SystemExit(f"{name}: 알파 {sorted(alphas)}, 기대 {sorted(want)}")


def check_map() -> None:
    names = list(SPOTS)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if math.dist(SPOTS[a], SPOTS[b]) < 44:
                raise SystemExit(f"지도: {a}와 {b}가 너무 가깝다")


def main() -> None:
    layers = {"title_sky": title_sky(), "title_far": title_far(), "title_mid": title_mid(), "title_near": title_near()}
    logo = title_logo()
    made = {f"{k}.png": v.im for k, v in layers.items()} | {
        "title_logo.png": logo.im, "worldmap.png": worldmap().im, "og.png": og(layers, logo),
        "favicon2.png": symbol(48, True).im, "icon2-180.png": grow(symbol(60, False).im, 3),
        "icon2-192.png": grow(symbol(64, False).im, 3), "icon2-512.png": grow(symbol(64, False).im, 8),
    }
    check_map()
    for name, im in made.items():
        check(name, im)
    for name, im in made.items():
        save(im, name)
    (SHEETS / "worldmap.json").write_text(json.dumps({k: list(v) for k, v in SPOTS.items()}), encoding="utf-8")
    if "--preview" in sys.argv:
        to = Path(sys.argv[sys.argv.index("--preview") + 1])
        for name, im in made.items():
            preview(im, to / name, 1 if name == "og.png" else 2 if im.width == 640 else 4, bg=BLUE[0])
    print("저장:", ", ".join(made))


if __name__ == "__main__":
    main()
