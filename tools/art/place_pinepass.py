"""솔바위 고개(pinepass)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_pinepass.py [미리보기 폴더]
- 출력: public/assets/의 tiles_pinepass·props_pinepass(png, json)와 bg_pinepass.png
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
from region_goblin import shade_oval
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, pebble, rim, rng, spots,
                   tube, vnoise, worley)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, TEAL, LACQ = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["teal"], PAL["lacquer"]
SKIN, ROSE, PURPLE, BLUE, NIGHT = PAL["skin"], PAL["rose"], PAL["purple"], PAL["blue"], PAL["night"]
BRASS, RED, FIRE, FOX, GLOW = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"], PAL["glow"][0]

ID = "pinepass"
SEAT = (158, 142)

# 어두운 색에서 밝은 색 순서. 바위의 그늘은 노을 진 하늘의 보라를 머금는다
GRANITE = [PURPLE[0], PURPLE[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
SHADY = [INK, PURPLE[0], PURPLE[0], PURPLE[1], HAIR[2], IVORY[0]]
BARK = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[2]]
NEEDLE = [LEAF[0], LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
ROOT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
STRAW = [DIRT[0], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
# 오방색. (어두운, 바탕, 밝은)
FIVE = [(BLUE[1], BLUE[2], BLUE[3]), (RED[1], RED[2], RED[3]), (BRASS[1], BRASS[2], BRASS[3]), (IVORY[1], IVORY[2], IVORY[3]), (TEAL[0], TEAL[1], TEAL[2])]

Pt = tuple[float, float]


def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """이미 있는 그림 위에 얹는다. 겹치는 자리에는 line 색 테두리를 두른다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline(line)) & alpha(cv) & ~alpha(one))
    return cv.paste(one, 0, 0)


def dome(rx: float, ry: float, seed: int, ramp: Sequence[str] = GRANITE, side: float = -1, bias: float = 0.0, power: float = 2.35,
         rough: float = 1.1, cracks: int = 1, line: str | None = INK) -> Cv:
    """비바람에 둥글게 닳은 바위 하나. 가운데는 (rx + 2, ry + 2). side는 빛이 오는 쪽(-1 왼쪽, 1 오른쪽)"""
    w, h = round(rx * 2) + 5, round(ry * 2) + 5
    cv = Cv(w, h)
    x, y = mesh(w, h)
    nx, ny = (x - rx - 2) / rx, (y - ry - 2) / ry
    r = rng(seed)
    ang = np.arctan2(ny, nx) / np.pi * 4 + 4
    knots = 1 + r.random((1, 8)) * 0.13
    d = (np.abs(nx) ** power + np.abs(ny) ** power) * vnoise(ang, ang * 0, knots)
    m = d < 1
    nz = np.sqrt(np.clip(1 - d, 0, 1))
    s = 0.40 + side * nx * 0.27 - ny * 0.36 + nz * 0.22
    big = min(rx, ry)
    n = fbm(x, y, max(3.0, big * 0.55), max(2.4, big * 0.36), seed + 1, 3) - 0.5
    lev = s * len(ramp) + n * rough + bias
    # 껍질처럼 벗겨진 금. 바위 등을 따라 휜다
    for k in range(cracks):
        c, bow, x0 = r.uniform(-0.35, 0.45), r.uniform(0.25, 0.5), r.uniform(-0.9, -0.1)
        curve = c + bow * (nx + side * 0.2) ** 2 + (fbm(x, x * 0, 4, 9, seed + 5 + k, 2) - 0.5) * 0.22
        run = (nx > x0) & (nx < x0 + r.uniform(0.7, 1.1)) & (d < 0.9)
        t = np.round((ny - curve) * ry)
        lev = np.where(run & (t == 0), np.minimum(lev - 1.6, 1.6), np.where(run & (t == 1), lev + 0.8, lev))
    # 땅에서 되비친 빛이 그늘진 아랫배에 얇게 든다
    lev = np.where((d > 0.80) & (s < 0.32), np.maximum(lev, 1.0), lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 2), list(ramp), m)
    # 화강암의 검고 흰 알갱이
    for _ in range(round(rx * ry / 11)):
        px, py = int(r.integers(2, w - 2)), int(r.integers(2, h - 2))
        if d[py, px] < 0.75 and 2 <= lev[py, px] < len(ramp):
            cv.px(px, py, ramp[int(np.clip(math.floor(lev[py, px]) + (1 if r.random() < 0.4 else -1), 1, len(ramp) - 1))])
    return cv.outline(line) if line else cv


def put(cv: Cv, one: Cv, cx: float, cy: float) -> None:
    """가운데를 맞춰 얹는다"""
    paste_in(cv, one, round(cx - one.w / 2), round(cy - one.h / 2))


def burst(cv: Cv, x: float, y: float, ln: float, lev: float, ramp: Sequence[str], r: np.random.Generator, spread: float = 62) -> None:
    """솔잎 한 다발. 밑동에서 부챗살로 벌어지고 끝이 밝다"""
    for deg in (-spread, -spread * 0.5, 0, spread * 0.5, spread):
        a = math.radians(deg - 90 + r.uniform(-9, 9))
        n = max(2, round(ln * (1 - abs(deg) / 400) + r.uniform(-0.6, 0.6)))
        for i in range(n):
            c = lev + (i >= n - 1) * 0.9 - (i == 0) * 0.8 - deg / 150
            cv.px(round(x + math.cos(a) * i), round(y + math.sin(a) * i * 0.85), ramp[int(np.clip(math.floor(c), 0, len(ramp) - 1))])


def pads(cv: Cv, blobs: Sequence[tuple[float, float, float, float]], seed: int, ramp: Sequence[str] = NEEDLE, ln: float = 4, gap: float = 3.0,
         bias: float = 0.0, line: str | None = INK) -> None:
    """구름처럼 납작한 솔잎 층. blobs는 (가운데 x, 밑면 y, 반폭, 높이)를 뒤에서 앞으로"""
    r = rng(seed)
    for cx, foot, rx, tall in blobs:
        one = Cv(cv.w, cv.h)
        half = lambda q: math.sqrt(max(0.0, 1 - q * q))
        for i in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
            top = tall * 0.8 * half((i - cx) / rx)
            low = 1.5 * half((i - cx) / rx) + (i % 5 == 0) + (i % 3 == 0)
            one.rect(i, round(foot - top), 1, max(1, round(top + low)), ramp[0])
        rows = max(2, round(tall / (gap * 0.8)))
        for j in range(rows):
            v = 1 - j / (rows - 1) * 0.92
            wide = rx * half(v * 0.86) * 0.97
            for px in np.arange(cx - wide + (j % 2) * gap / 2, cx + wide + 0.1, gap):
                q = (px - cx) / rx
                lev = 1.2 + v * 2.7 - q * 0.9 + r.uniform(-0.5, 0.6) + bias
                burst(one, px + r.uniform(-0.7, 0.7), foot - v * tall * 0.72 * half(q * 0.95) + r.uniform(-0.6, 0.6), ln, lev, ramp, r)
        if line:
            over(cv, one, line)
        else:
            cv.paste(one, 0, 0)


def cone(cv: Cv, x: int, y: int, k: int = 0, line: str = INK) -> None:
    """솔방울. 비늘이 층층이 벌어졌다"""
    rows = [[
        "...kk...",
        "..kmmk..",
        ".klmdmk.",
        "klmdlmdk",
        "kmdlmdok",
        "klmdlmdk",
        ".kdomdk.",
        "..kkkk..",
    ], [
        "..kkkk...",
        ".klmlmkk.",
        "klmdlmdmk",
        "kmdlmdomk",
        "kldmdlmdk",
        ".kkodmkk.",
        "...kkk...",
    ]][k % 2]
    cv.grid(x, y, rows, {"k": line, "l": SKIN[2], "m": SKIN[1], "d": SKIN[0], "o": LACQ[1]})


# ---------------------------------------------------------------- 타일

RUST = (LACQ[4], SKIN[1], SKIN[0], SKIN[1], GRASS[4], SKIN[1], LACQ[4])
# 한 밑동에서 곧게 벌어진 두 가닥. 가닥이 굽거나 끝이 만나면 글자처럼 읽힌다
VEES = [["....aa", "..aa..", "aa....", "..aaaa"], ["...aaa", "aaa..."], ["aa....", "..aa..", "....aa", "aaaa.."], ["aa....", "..aaa."],
        ["....a", "...a.", ".aa..", "a...."], ["aaaa..", "....aa", "..aa..", "aa...."], ["aaa...", "...aaa"]]


def needle(cv: Cv, x: int, y: int, k: int, c: str, wrap: bool = False) -> None:
    """둘씩 붙은 마른 솔잎"""
    for dy, row in enumerate(VEES[k % len(VEES)]):
        for dx, ch in enumerate(row):
            if ch == "a":
                cv.px((x + dx) % T if wrap else x + dx, (y + dy) % T if wrap else y + dy, c)


def strewn(seed: int, var: int, gap: float, w: int, h: int, squash: float = 1.0) -> list[tuple[int, int, int]]:
    """타일을 도는 고른 자리 (x, y, 차례). w x h 그림이 타일 끝을 넘는 자리는 모든 번호가 같아 이어지고, 안쪽은 번호마다 흔들린다"""
    r, own = rng(seed), rng(seed, var + 1)
    pts: list[tuple[int, int]] = []
    for _ in range(1500):
        p = (int(r.integers(T)), int(r.integers(T)))
        far = lambda q: math.hypot(min(abs(p[0] - q[0]), T - abs(p[0] - q[0])), squash * min(abs(p[1] - q[1]), T - abs(p[1] - q[1])))
        if all(far(q) >= gap for q in pts):
            pts.append(p)
    out = []
    for i, (x, y) in enumerate(pts):
        if x + w <= T and y + h <= T:
            x, y = min(max(0, x + int(own.integers(-2, 3))), T - w), min(max(0, y + int(own.integers(-2, 3))), T - h)
            i = int(own.integers(100))
        out.append((x, y, i))
    return out


def patch(seed: int, var: int, cw: float, ch: float) -> np.ndarray:
    """0~1 얼룩. 타일 끝에 닿기 전에 잦아들어 넓게 깔아도 네모난 되풀이가 보이지 않는다"""
    x, y = mesh(T, T)
    return vnoise(x / cw, y / ch, rng(seed, var).random((16, 16))) - (1 - np.minimum(rim(reach=7), 1)) ** 2 * 0.7


def sand(var: int, plain: bool = False) -> Cv:
    """솔잎이 흩어진 금빛 모래흙"""
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[4])
    # 바람에 쓸린 모래결. 밝은 등과 어두운 골이 번갈아 놓인다
    for x, y, i in strewn(8101, var, 6.4, 8, 3, 1.5):
        # 타일 끝에 걸친 결은 칸마다 같은 자리에 되풀이되므로 옅은 색만 쓴다
        c = PAPER[1] if i % 3 or x + 8 > T or y + 3 > T else DIRT[3]
        for j, (off, ln) in enumerate(((2, 4), (0, 8), (1, 5))[: 2 + i % 2]):
            for k in range(ln):
                cv.px((x + off + k) % T, (y + j) % T, c)
    r = rng(8110, var)
    for _ in range(12):
        cv.px(int(r.integers(0, T)), int(r.integers(0, T)), DIRT[3] if r.random() < 0.55 else DIRT[5])
    for x, y, i in strewn(8120, var, 7.0, 6, 5):
        seam = x + 6 > T or y + 5 > T
        if seam or not plain and i % 4:
            needle(cv, x, y, i, DIRT[3] if seam else RUST[i % len(RUST)], True)
    if plain:
        return cv
    if var == 4:
        x, y = spots(8150 + var, 1, 4, T - 7, 1)[0]
        pebble(cv, x, y, [SKIN[0], IVORY[0], IVORY[1], IVORY[2]], big=True)
    return cv


FOOT = ["k.k.k.", "......", ".kkkk.", "kkkkkk", "kkkkkk", ".kkkk.", "..kkk.", "..kk..", ".kkkk.", ".kkkk.", "..kk.."]


def extra(var: int) -> Cv:
    cv = sand(6 + var, plain=True)
    if var == 0:
        cone(cv, 4, 5, 0, LACQ[0])
        cone(cv, 12, 12, 1, LACQ[0])
        cv.dots([(6, 13), (7, 13), (8, 13), (9, 13), (14, 19), (15, 19), (16, 19), (17, 19), (18, 19), (19, 18)], DIRT[3])
        for i, (x, y) in enumerate(((14, 4), (3, 16))):
            needle(cv, x, y, i, LEAF[2])
        return cv
    # 두 장사가 맞붙어 버틴 발자국. 뒤로 밀린 자국이 길게 남았다
    for x, y, flip in ((3, 2, False), (15, 4, True), (8, 12, False)):
        rows = [row[::-1] for row in FOOT] if flip else FOOT
        cv.grid(x, y + 1, rows, {"k": PAPER[3]}).grid(x, y, rows, {"k": SKIN[0]})
    for x, y, ln in ((2, 15, 4), (3, 17, 3), (16, 17, 5), (17, 19, 4)):
        cv.rect(x, y, ln, 1, DIRT[3]).rect(x, y + 1, ln, 1, DIRT[5])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """빗자루로 곱게 쓸어 둔 모랫길. 쓸린 결이 물결처럼 남았다"""
    cv = Cv(T, T).rect(0, 0, T, T, PAPER[2])
    lay(cv, clean((patch(8201, var, 8, 3) > 0.60).astype(float), 2), [PAPER[2], DIRT[5]])
    r = rng(8210, var)
    for k in range(6):
        y0 = k * 4 + 1
        for i in range(T):
            # 결의 양 끝 높이는 어느 번호나 같다
            yy = y0 + round(math.sin(i / T * 2 * math.pi + k * 1.1) * 0.9)
            if (i + k * 9) % 24 < (15 if k % 2 else 10):
                cv.px(i, yy % T, PAPER[1])
                if (i + k * 5) % 7 < 3:
                    cv.px(i, (yy + 1) % T, PAPER[3])
    if not plain and var in (1, 2):
        x, y = int(r.integers(4, 16)), int(r.integers(4, 16))
        needle(cv, x, y, var, RUST[var])
        if var == 2:
            cv.grid(12, 5, [".kkk", "kkkk", ".kk.", ".kk."], {"k": PAPER[1]}).grid(6, 13, ["kkk.", "kkkk", ".kk.", ".kk."], {"k": PAPER[1]})
    return cv


def lane_edge(mask: int) -> Cv:
    """길가로 쓸어 모은 솔잎. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    path, ground = lane(mask % 4, plain=True), sand(mask % 6, plain=mask % 2 == 0)
    x, y = mesh(T, T)
    n = vnoise(x / 6, y / 6, rng(8301).random((4, 4)))
    wob = 4.0 + (n - 0.5) * 3.6
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    # 두 변이 만나는 모서리는 둥글린다
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9 - np.hypot(x - cx, y - cy)), near)
    rest = clean((near < wob).astype(float), 2) > 0
    arr = np.where(rest[:, :, None], np.array(ground.im), np.array(path.im)).astype(np.uint8)
    cv = Cv(T, T).paste(Image.fromarray(arr, "RGBA"), 0, 0)
    # 쓸려 나간 모래가 얕은 둑을 이룬다
    gap = np.abs(near - wob)
    lay(cv, x * 0, [PAPER[3]], ~rest & (near - wob < 1.3))
    lay(cv, x * 0, [DIRT[3]], rest & (gap < 1.4))
    for i, (px, py) in enumerate(spots(8330 + mask, 60, 0, T - 5, 4.4)):
        q = (near - wob)[py + 1, px + 2]
        if -3.6 < q < -0.6:
            needle(cv, px, py, i, RUST[i % len(RUST)])
    return cv


def wall_top(var: int) -> Cv:
    """바위 위를 덮은 솔숲. 마른 잎이 쌓인 바닥 위로 솔잎 다발이 고개를 든다"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[0])
    for x, y, i in sorted(strewn(8406, var, 6.6, 13, 7, 1.25), key=lambda q: q[1]):
        # (x, y)는 다발의 왼쪽 위. 밑동은 그 아래 가운데다
        tip, body = [(LEAF[1], LEAF[0]), (LEAF[0], LEAF[0]), (GRASS[0], LEAF[0]), (LEAF[1], LEAF[0])][i % 4]
        # 뒤 다발과 엉키지 않게 부채꼴 바탕을 먼저 어둡게 판다
        for deg in range(-84, 85, 6):
            a = math.radians(deg - 90)
            for k in range(1, 8):
                cv.px(round(x + 6 + math.cos(a) * k) % T, round(y + 6 + math.sin(a) * k * 0.85) % T, HAIR[0])
        for deg in (-78, -47, -16, 16, 47, 78):
            a = math.radians(deg - 90)
            for k in range(1, 7):
                cv.px(round(x + 6 + math.cos(a) * k) % T, round(y + 6 + math.sin(a) * k * 0.85) % T, tip if k > 3 else body)
        cv.px((x + 6) % T, (y + 6) % T, HAIR[1])
    if var == 1:
        cv.grid(8, 11, [".mm.", "mdmd", "dmdk", ".kk."], {"m": HAIR[1], "d": LACQ[0], "k": INK})
    return cv


# 서로 샅바를 쥐고 머리를 맞댔다. 좌우가 같은 그림은 작게 보면 짐승의 얼굴로 읽히므로 키를 달리한다
WRESTLERS = [
    ".....ddd..........",
    "....ddddd..ddd....",
    "....ddddd.ddddd...",
    ".....ddd..ddddd...",
    "...ddd.....ddd....",
    "..dddddd.dddddd...",
    ".dddd.ddddd.dddd..",
    ".ddd...dd...dddd..",
    ".dddd.dddd..dddd..",
    ".rrrddd..dddrrrr..",
    ".rrrr.......rrrr..",
    ".ddddd......ddddd.",
    ".dd.ddd....ddd.dd.",
    ".dd..dd....dd..dd.",
    "ddd..ddd..ddd..ddd",
]


def carving(cv: Cv, x: int, y: int) -> None:
    """바위에 새긴 씨름꾼 둘. 파인 자리의 오른쪽 아래 턱에 빛이 걸리고, 샅바에는 붉은 칠이 남았다"""
    cv.grid(x + 1, y + 1, WRESTLERS, {"d": IVORY[2], "r": IVORY[2]}).grid(x, y, WRESTLERS, {"d": PURPLE[0], "r": RED[2]})


def wall_column(var: int) -> tuple[Cv, Cv]:
    """둥근 바위를 두 층으로 포갠 벽 두 칸(24x48). 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    wide = Cv(T * 3, h).rect(0, 0, T * 3, h, INK)

    def rock(cx: float, cy: float, rx: float, ry: float, seed: int, ramp: Sequence[str] = GRANITE, bias: float = 0.0, cracks: int = 1, power: float = 2.35) -> None:
        # 양옆 칸에도 같은 바위를 놓아 타일 끝에 걸친 바위가 이어진다
        one = dome(rx, ry, seed, ramp, bias=bias - 0.35, cracks=cracks, power=power)
        for k in range(3):
            put(wide, one, cx + 0.5 + k * T, cy + 0.5)

    # 두 칸이 만나는 줄에 보이는 뒤쪽 바위는 번호와 상관없이 같다
    rock(12, 24, 8, 8, 8501, SHADY, 0.4, 0)
    rock(0, 25, 8, 8, 8502, SHADY, 0.2, 0)
    # 위층. 타일 끝에 걸친 바위는 모든 번호가 함께 쓴다
    rock(0, 12.5, 8.5, 10, 8510, bias=-0.2)
    if var == 0:
        rock(12, 13, 7.6, 9.6, 8521)
    elif var == 1:
        rock(11.5, 11.7, 11.4, 12.0, 8522, bias=1.0, cracks=0, power=2.9)
    else:
        rock(15, 9.5, 6.6, 7.6, 8523)
        rock(9.5, 16.5, 6.6, 6.2, 8524, bias=0.2)
    # 아래층. 칸마다 바위의 수가 달라 위층과 어긋나게 쌓인 듯 보인다
    if var == 0:
        rock(11.5, 35.5, 11.6, 10.8, 8531, bias=0.1, cracks=2)
    elif var == 1:
        rock(18.5, 37, 5.6, 8.6, 8532)
        rock(6.8, 35.5, 7.4, 10.6, 8533)
    else:
        rock(5.5, 38, 5.8, 7.6, 8534)
        rock(16, 35.4, 7.8, 10.8, 8535, cracks=2)
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    if var == 1:
        carving(cv, 3, 6)

    # 바위 등을 덮고 늘어진 솔잎
    r = rng(8540, var)
    x, y = mesh(T, h)
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [4] + [int(v) for v in r.integers(2, 6, 5)] + [4])
    lay(cv, np.where(y < lip - 2, 0, 1.0), [LEAF[0], INK], y < np.round(lip)[None, :])
    for i, px in enumerate((0, 4, 8, 12, 16, 20)):
        for ox in (0, T):
            for deg in (-64, -30, 4, 36, 68):
                a = math.radians(90 + deg)
                n = 4 + (i + var) % 2 if i else 4
                for k in range(n):
                    cv.px(px + ox - (T if px + ox > T + 5 else 0) + round(math.cos(a) * k), 1 + round(math.sin(a) * k), LEAF[4] if k == n - 1 and deg > 0 else LEAF[2] if k > 1 else LEAF[1])
    cv.rect(0, 0, T, 1, LEAF[1])
    for i in range(0, T, 3):
        cv.px(i, 0, LEAF[2])
    if var == 2:
        cone(cv, 13, 2, 0)

    # 발치에 쓸려 쌓인 모래와 솔잎
    foot = [45] + [int(v) for v in r.integers(43, 47, 5)] + [45]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, HAIR[1] if j == bot[i] else DIRT[2] if j < 47 else DIRT[3])
    for i, px in enumerate((0, 5, 10, 14, 19)):
        needle(cv, px, 43 + (i + var) % 2, i + var, (LACQ[3], FOX[1], LEAF[2])[(i + var) % 3])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": sand(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품 부품

def braid(cv: Cv, pts: Sequence[Pt], half: float, line: str | None = INK, twist: float = 4.4, ramp: Sequence[str] = STRAW) -> None:
    """꼬아 만든 새끼줄. 두 가닥이 번갈아 보인다"""
    one = Cv(cv.w, cv.h)
    at = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln == 0:
            continue
        ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
        for k in range(round(ln * 2) + 1):
            s = k / 2
            for q in range(-round(half * 2), round(half * 2) + 1):
                v = q / 2
                ph = ((at + s) / twist + v / half * 0.32) % 1
                lev = 4 - (v / half + 1) * 1.1 - (ph < 0.24) * 1.8 + (ph > 0.6) * 0.6
                one.px(round(x0 + ux * s - uy * v), round(y0 + uy * s + ux * v), ramp[int(np.clip(round(lev), 0, 5))])
        at += ln
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def pole(cv: Cv, pts: list[tuple[float, float, float]], seed: int, ramp: Sequence[str] = WOOD, bark: float = 0.6) -> None:
    one = Cv(cv.w, cv.h)
    tube(one, pts, list(ramp), seed, bark)
    over(cv, one)


def rocks_at(cv: Cv, items: Sequence[tuple[float, float, float, float, int]], ramp: Sequence[str] = GRANITE) -> None:
    for cx, cy, rx, ry, seed in items:
        put(cv, dome(rx, ry, seed, ramp, cracks=0), cx + 0.5, cy + 0.5)


def tufts_at(cv: Cv, y: int, xs: Sequence[int], seed: int, ln: float = 4) -> None:
    """발치에 돋은 어린 솔잎"""
    r = rng(seed)
    one = Cv(cv.w, cv.h)
    for i, x in enumerate(xs):
        burst(one, x, y - i % 2, ln + i % 2, 3.0 + (i % 3) * 0.5, NEEDLE, r)
    over(cv, one)


def flame(cv: Cv, cx: float, foot: float, w: float, h: float, k: int, line: bool = True) -> None:
    """불길. k가 바뀌면 혀가 다른 쪽으로 쏠린다"""
    one = Cv(cv.w, cv.h)
    ph = k * 2.1
    tongues = [(0.0, 1.0, 1.0), (-0.30, 0.66 + 0.14 * math.sin(ph + 1), 0.62), (0.32, 0.62 + 0.16 * math.sin(ph + 3), 0.58)]
    for scale, c, drop in ((1.0, FIRE[1], 0), (0.80, FIRE[2], 0), (0.58, FIRE[3], 0), (0.32, FIRE[4], 1)):
        for off, tall, fat in tongues:
            hh, ww = h * tall * (scale * 0.9 + 0.1), w * fat * scale / 2
            for j in range(round(hh)):
                t = j / hh
                half = ww * (math.sin(math.pi * (0.28 + 0.72 * t)) ** 0.9 if t < 1 else 0)
                mid = cx + off * w * 0.8 + math.sin(t * 3.6 + ph + off * 5) * w * 0.13 * t * 1.6
                one.rect(round(mid - half), round(foot - drop - j), max(1, round(half * 2)), 1, c)
    if line:
        over(cv, one, LACQ[0])
    else:
        cv.paste(one, 0, 0)


# 뒷줄에 걸린 띠의 색. 그늘에 묻혀 앞줄의 틈을 메운다
DIM = [(BLUE[0], BLUE[0], BLUE[1]), (LACQ[1], RED[0], RED[1]), (DIRT[0], BRASS[0], DIRT[2]), (HAIR[1], HAIR[2], IVORY[0]), (LEAF[0], TEAL[0], TEAL[0])]


def belt(cv: Cv, x: float, y: int, ln: int, k: int, colors: Sequence[tuple[str, str, str]] = FIVE, line: str = INK, big: int = 0) -> None:
    """이긴 사람의 띠. 가로대에 리본으로 묶었고, 길이가 다른 두 자락이 벌어지며 너울거린다. (x, y)는 매듭의 가운데"""
    lo, md, hi = colors[k % 5]
    for way, n in ((1, round(ln * (0.68 + k % 3 * 0.06))), (-1, ln)) if k % 2 else ((-1, round(ln * (0.70 + k % 3 * 0.05))), (1, ln)):
        tail = Cv(cv.w, cv.h)
        for j in range(n):
            t = j / n
            half = 1.6 + min(1.0, t * 2.4) + big * 0.6
            mid = x + way * (1.6 + t * 3.0) + math.sin(j * 0.16 + k * 1.7 + way) * 1.7 * min(1, t * 2)
            turn = math.cos(j * 0.16 + k * 1.7 + way)
            a, b = round(mid - half), round(mid + half)
            for i in range(a, b + 1):
                # 끝은 비스듬히 잘렸다
                if j < n - (i - a if way > 0 else b - i):
                    tail.px(i, y + j, hi if i == a or i == a + 1 and turn > 0.3 else lo if i == b or i == b - 1 and turn < -0.3 else md)
            if n - 10 - big < j < n - 8 or n - 14 - big < j < n - 12:
                tail.rect(a, y + j, b - a + 1, 1, BRASS[2] if colors is FIVE and k % 5 != 2 else RED[2] if colors is FIVE else lo)
        over(cv, tail, line)
    if colors is not FIVE:
        return
    knot = Cv(cv.w, cv.h)
    cx = round(x)
    for way in (-1, 1):
        knot.poly([(cx, y), (cx + way * (5 + big), y - 3 - big), (cx + way * (6 + big), y), (cx + way * (5 + big), y + 2 + big)], md)
        knot.line([(cx + way * 2, y - 1), (cx + way * (4 + big), y - 2 - big)], hi).px(cx + way * 4, y, lo).px(cx + way * 3, y, lo)
    over(cv, knot, line)
    core = Cv(cv.w, cv.h)
    core.rect(cx - 1, y - 2, 3, 4 + big, md).rect(cx - 1, y - 2, 2, 1, hi).rect(cx + 1, y, 1, 2 + big, lo)
    over(cv, core, line)


def horns(cv: Cv, x: int, y: int, c: dict[str, str] | None = None) -> None:
    """장수풍뎅이의 뿔과 얼굴을 본뜬 왕의 표지. 17x17"""
    cv.grid(x, y, [
        ".kkk.........kkk.",
        "kyyyk.......kyybk",
        "kyyyyk.....kyyybk",
        ".kyyyyk...kyyybk.",
        "..kkyyykkkyybkk..",
        "....kyyyyyybk....",
        ".....kyyyybk.....",
        "......kyybk......",
        "......kyybk......",
        "...kkkkyybkkkk...",
        "..kyyyyyyyybbbk..",
        ".kyyyyyyyyyybbbk.",
        ".kyykkkyyykkkbbk.",
        ".kyyywkyyywkybbk.",
        ".kyyyyyyyyyybbbk.",
        "..kybbyyyybbbbk..",
        "...kkkkkkkkkkk...",
    ], c or {"k": INK, "y": BRASS[3], "b": BRASS[1], "w": IVORY[3]})


# ---------------------------------------------------------------- 소품

def pine() -> Cv:
    """허리가 휜 붉은 소나무. 아래 줄기는 거북 등처럼 갈라지고 위로 갈수록 붉다"""
    w, h = 72, 78
    cv = Cv(w, h)
    pads(cv, [(50, 34, 12, 9), (20, 21, 11, 8)], 8601, bias=-1.0)
    trunk = [(33, 74, 6.4), (29, 66, 5.4), (24, 57, 4.9), (23, 48, 4.5), (29, 40, 4.1), (37, 33, 3.6), (40, 25, 3.0), (36, 16, 2.3)]
    one = Cv(w, h)
    for pts, sd in (([(34, 74, 3.2), (43, 75, 1.6)], 1), ([(31, 74, 3.4), (20, 75, 1.8)], 2), ([(37, 34, 2.4), (47, 34, 1.9), (56, 38, 1.3)], 3),
                    ([(25, 49, 2.4), (16, 45, 1.8), (10, 41, 1.2)], 4), ([(39, 26, 2.0), (29, 24, 1.5), (22, 20, 1.1)], 5)):
        tube(one, pts, BARK[:5], 8610 + sd, 1.2)
    m = tube(one, trunk, BARK, 8620, 0.8)
    x, y = mesh(w, h)
    r = rng(8621)
    j = [(r.random((24, 24)) - 0.5) * 0.8 for _ in range(2)]
    *_, f1, f2, _, dy = worley(x / 4.2 + 1, y / 5.2 + 1, *j)
    low = np.clip((y - 34) / 26, 0, 1)
    arr = m & (f2 - f1 < 0.06 + 0.10 * low)
    lay(one, x * 0, [LACQ[0]], arr & (y > 30))
    # 밑동은 잿빛이 돈다
    lay(one, np.where(dy < 0, 1.0, 0.0), [HAIR[2], ROCK[4]], m & ~arr & (y > 56) & (fbm(x, y, 5, 4, 8622, 2) > 0.52) & (alpha(one)))
    over(cv, one)
    pads(cv, [(59, 41, 11, 9), (44, 40, 8, 6), (10, 44, 9, 8), (28, 28, 11, 8), (52, 24, 14, 11), (18, 26, 10, 7), (33, 18, 16, 12), (42, 10, 8, 6)], 8630)
    rocks_at(cv, [(14, 72, 7, 5, 8641), (48, 73, 6, 4, 8642)])
    tufts_at(cv, 75, (24, 28, 55), 8643)
    cone(cv, 36, 69, 1)
    return ink(cv)


def swirl(cv: Cv, cx: float, cy: float, rad: float) -> None:
    """세 갈래로 도는 태극"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy)
    a = (np.arctan2(y - cy, x - cx) / (2 * np.pi) + d / rad * 0.42) * 3 % 3
    lay(cv, np.floor(a), [RED[2], BRASS[2], BLUE[2]], d <= rad)
    lay(cv, np.floor(a), [RED[3], BRASS[3], BLUE[3]], (d <= rad) & (x - cx + (y - cy) < -rad * 0.55))


def drum() -> Cv:
    """씨름판의 큰북. 판이 벌어지면 울린다"""
    w, h = 50, 54
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 받침
    for a, b in (((12, 34), (7, 51)), ((36, 34), (43, 51))):
        pole(cv, [(*a, 2.4), (*b, 2.6)], 8701 + a[0])
    pole(cv, [(6, 45, 2.0), (44, 45, 2.0)], 8703)
    # 북통. 앞의 가죽에서 오른쪽 뒤로 깊다
    one = Cv(w, h)
    for k in range(13, -1, -1):
        bulge = math.sin(k / 13 * math.pi) * 1.4
        q = np.hypot((x - 19 - k) / (13.6 + bulge * 0.4), (y - 21 + k * 0.10) / (17.2 + bulge))
        t = (y - 21) / 17.2
        lev = 3.6 - (t + 1) * 1.7 - (x - 19) / 34 + (k in (3, 10)) * -1
        lay(one, np.clip(np.floor(lev), 0, 3), [RED[0], RED[1], RED[2], RED[3]], q <= 1)
    over(cv, one)
    # 구름무늬 띠와 놋쇠 못
    for t in np.linspace(-1.25, 1.25, 11):
        px, py = 19 + 10.5 + math.cos(t) * 14, 20 + math.sin(t) * 18
        cv.rect(round(px), round(py), 2, 2, BRASS[2]).px(round(px), round(py), BRASS[3])
    face = Cv(w, h)
    q = np.hypot((x - 18) / 13.6, (y - 21) / 17.2)
    lay(face, clean(np.clip(np.floor(2.7 - (x - 18) / 20 - (y - 21) / 18 + (fbm(x, y, 7, 6, 8710, 2) - 0.5) * 1.2), 0, 3)), [PAPER[1], PAPER[2], PAPER[3], IVORY[3]], q <= 1)
    lay(face, x * 0, [LACQ[1]], (q <= 1) & (q > 0.90))
    swirl(face, 18, 21, 8)
    over(cv, face)
    for t in np.linspace(0, 2 * math.pi, 15)[:-1]:
        cv.px(round(18 + math.cos(t) * 12.6), round(21 + math.sin(t) * 16.2), BRASS[3])
    # 걸쳐 둔 북채. 끝에 흰 솜을 감고 푸른 끈으로 묶었다
    pole(cv, [(26, 50, 1.4), (39, 27, 1.4)], 8720, [DIRT[1], DIRT[2], DIRT[4], DIRT[5]])
    one = Cv(w, h)
    one.oval(36, 17, 10, 11, IVORY[2]).oval(36, 17, 8, 8, IVORY[3]).line([(38, 27), (43, 27)], IVORY[1]).line([(37, 25), (41, 28)], BLUE[2], 2)
    over(cv, one)
    # 북 위의 매듭
    one = Cv(w, h)
    one.grid(12, 1, ["rr...rrr", "rRr.rRRr", ".rRrRrr.", "..rRr...", ".rr.rr.."], {"r": RED[2], "R": RED[3]})
    over(cv, one)
    rocks_at(cv, [(7, 50, 4.5, 2.6, 8731), (44, 50, 4.5, 2.6, 8732)])
    return ink(cv)


def banner(w: int, h: int, k: float, wide: int = 7, start: int = 0) -> Cv:
    """오방색을 층층이 이은 깃발. 오른쪽 가장자리에 불꽃 모양 술을 달았다"""
    cv = Cv(w + 12, h + 6)
    x, y = mesh(cv.w, cv.h)
    t = y / h
    s = (x - 3 - np.sin(t * 4.2 - k * 2.4) * 2.2 * t) / w
    sag = y - np.sin(s * 4 + k * 2.4) * 1.3
    tooth = np.abs((sag % 6) - 3) / 3 * 4.5
    fold = np.sin(s * 6.5 + t * 4 - k * 2.4)
    tone = 1.15 + fold * 0.75 - s * 0.35
    band = np.floor(sag / wide).astype(int) + start
    m = (s >= 0) & (s < 1) & (sag >= 0) & (sag < h)
    teeth = (s >= 1) & (x - (3 + np.sin(t * 4.2 - k * 2.4) * 2.2 * t) - w < tooth) & (sag >= 0) & (sag < h)
    lay(cv, np.clip(np.floor(tone), 0, 2), [LACQ[0], RED[0], RED[1]], teeth)
    for c in range(5):
        lay(cv, np.clip(np.floor(tone), 0, 2), list(FIVE[c]), m & (band % 5 == c))
    return cv


def flag(k: int) -> Cv:
    """오색 깃발. 두 장은 바람을 받는 자리가 다르다"""
    w, h = 34, 60
    cv = Cv(w, h)
    pole(cv, [(7, 57, 1.8), (7, 5, 1.4)], 8801)
    one = Cv(w, h)
    paste_in(one, banner(17, 35, float(k), 7), 5, 11)
    over(cv, one)
    pole(cv, [(5, 11, 1.2), (26, 10, 1.1)], 8802)
    for px in (9, 16, 23):
        cv.rect(px, 9, 2, 4, PAPER[3]).px(px + 1, 12, PAPER[0])
    # 창끝과 붉은 술
    one = Cv(w, h)
    one.poly([(7, 1), (9, 4), (7, 7), (5, 4)], BRASS[2]).line([(6, 3), (6, 5)], BRASS[3])
    over(cv, one)
    one = Cv(w, h)
    one.rect(4, 13, 4, 7, RED[2]).rect(4, 13, 1, 7, RED[3]).rect(7, 13, 1, 7, RED[1]).dots([(3, 19 + k), (5, 20), (7, 20 - k)], RED[1])
    over(cv, one)
    rocks_at(cv, [(3.5, 55, 3.5, 3, 8811), (12, 55, 5, 3.4, 8812), (7, 56.5, 4, 2.6, 8813)])
    return ink(cv)


def bale(cv: Cv, x0: float, y0: float, w: int, h: int, seed: int) -> None:
    """가로로 누인 쌀가마. 새끼줄 세 줄로 묶었다"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - x0 - w / 2) / (w / 2), (y - y0 - h / 2) / (h / 2)
    m = np.abs(nx) ** 5 + np.abs(ny) ** 2.6 < 1
    lev = 3.4 - ny * 1.5 - nx * 0.5 + (fbm(x, y, 7, 1.1, seed, 1) - 0.5) * 2.4
    lay(one, np.clip(np.floor(lev), 0, 5), STRAW, m)
    for q in (0.18, 0.5, 0.82):
        px = round(x0 + w * q)
        band = m & (np.abs(x - px - np.round(ny * ny * (q - 0.5) * -3)) < 1.2)
        lay(one, (y + x) % 3, [LACQ[1], DIRT[2], DIRT[4]], band)
    over(cv, one)


def bolt(cv: Cv, x0: int, y0: int, w: int, k: int, thick: int = 7) -> None:
    """둥글게 만 비단 한 필"""
    lo, md, hi = FIVE[k]
    one = Cv(cv.w, cv.h)
    for j in range(thick):
        c = hi if j == 1 else lo if j >= thick - 2 else md
        one.rect(x0 + (j in (0, thick - 1)), y0 + j, w, 1, c)
    for px in range(x0 + 5, x0 + w - 6, 5):
        one.dots([(px, y0 + 3), (px + 1, y0 + 2), (px + 2, y0 + 3), (px + 1, y0 + 4)], BRASS[3] if k != 2 else RED[2])
    # 말린 끝
    one.oval(x0 + w - 4, y0, 6, thick, IVORY[3]).oval(x0 + w - 3, y0 + 1, 4, thick - 2, md).rect(x0 + w - 2, y0 + 2, 1, thick - 4, IVORY[3])
    over(cv, one)


def prize() -> Cv:
    """장사에게 줄 상. 쌀가마 위에 비단을 쌓고 붉은 끈으로 묶었다"""
    w, h = 54, 50
    cv = Cv(w, h)
    bale(cv, 2, 32, 27, 15, 8901)
    bale(cv, 27, 33, 25, 14, 8902)
    bale(cv, 13, 20, 28, 15, 8903)
    bolt(cv, 8, 15, 18, 0)
    bolt(cv, 28, 15, 16, 4)
    bolt(cv, 17, 8, 19, 1)
    one = Cv(w, h)
    one.grid(17, 1, [".rrr.....rrr.", "rRRRr...rRRRr", "rRooRr.rRooRr", "rRRooRgRooRRr", ".rrRRgygRRrr.", "...rrgggrr...", "..rRr...rRr..", ".rRr.....rRr.", ".rr.......rr."],
             {"r": RED[1], "R": RED[2], "o": RED[3], "g": BRASS[2], "y": BRASS[3]})
    over(cv, one)
    # '大' 자를 쓴 종이. 배경을 뒤집어 이어도 바로 읽힌다
    one = Cv(w, h)
    one.rect(20, 22, 13, 15, IVORY[3]).rect(32, 22, 1, 15, IVORY[1]).rect(20, 36, 13, 1, IVORY[1])
    one.grid(22, 25, ["....s....", "....s....", "sssssssss", "....s....", "...sss...", "..ss.ss..", ".ss...ss.", "ss.....ss"], {"s": RED[1]})
    over(cv, one)
    tufts_at(cv, 47, (3, 27, 50), 8910, 3)
    return ink(cv)


def rope() -> Cv:
    """모래판을 두른 새끼줄과 말뚝"""
    w, h = 56, 30
    cv = Cv(w, h)
    for k, px in enumerate((6, 49)):
        pole(cv, [(px, 27, 3.0), (px, 6, 2.6)], 9001 + k, ROOT)
        one = Cv(w, h)
        one.oval(px - 3, 2, 7, 5, DIRT[5]).oval(px - 1, 3, 3, 3, DIRT[3]).px(px, 4, DIRT[5])
        over(cv, one)
    # 두 줄을 둘러야 짧은 토막만 보여도 울타리로 읽힌다
    for y0, sag in ((19, 3), (10, 4)):
        braid(cv, [(6 + 43 * t, y0 + sag * 4 * t * (1 - t)) for t in np.linspace(0, 1, 15)], 1.6, twist=4.0)
        for px in (6, 49):
            braid(cv, [(px - 3.5, y0), (px + 3.5, y0)], 1.6, twist=3.6)
    # 매어 둔 오색 헝겊
    for px, py, k in ((17, 12, 1), (27, 13, 2), (37, 12, 0)):
        one = Cv(w, h)
        lo, md, hi = FIVE[k]
        one.rect(px - 1, py - 1, 4, 5, md).rect(px - 1, py - 1, 1, 5, hi).rect(px + 2, py - 1, 1, 5, lo).rect(px - 2, py + 4, 2, 3, md).rect(px + 2, py + 4, 2, 4, lo)
        over(cv, one)
    rocks_at(cv, [(3.8, 26, 3, 2.2, 9011), (10.5, 26.6, 3.2, 1.8, 9012), (45, 26.4, 3.2, 2, 9013), (52, 26.2, 3, 2.2, 9014)])
    return ink(cv)


def torch(k: int) -> Cv:
    """통나무 셋을 엮은 화톳불 틀. 무쇠 바구니에서 관솔이 탄다"""
    w, h = 26, 54
    cv = Cv(w, h)
    pole(cv, [(15, 26, 1.6), (13, 51, 1.8)], 9101)
    pole(cv, [(17, 25, 1.7), (4, 51, 2.0)], 9102)
    pole(cv, [(9, 25, 1.7), (22, 51, 2.0)], 9103)
    braid(cv, [(8, 35), (18, 35)], 1.8, twist=3.2)
    # 바구니 뒤로 불길이 오른다
    for px, py, qx in ((6, 17, 9), (19, 16, 16), (13, 15, 13)):
        pole(cv, [(qx, 24, 1.4), (px, py, 1.3)], 9104 + px, [LACQ[0], LACQ[1], LACQ[2], LACQ[4]])
    flame(cv, 12.5, 20, 13, 18 + k % 2, k)
    one = Cv(w, h)
    one.poly([(3, 18), (22, 18), (18, 27), (7, 27)], STEEL[0]).rect(3, 18, 20, 2, STEEL[1]).rect(3, 18, 8, 1, STEEL[3])
    for px in (7, 11, 15, 19):
        one.line([(px, 20), (px + (12 - px) // 4, 26)], STEEL[1])
    for px, py in ((9, 22), (13, 21), (17, 22), (13, 24)):
        one.rect(px, py, 2, 2, FIRE[2 + (px + k) % 2])
    over(cv, one)
    cv.dots([[(4, 9), (20, 5)], [(21, 9), (6, 4)], [(5, 6), (19, 11)]][k], FIRE[3])
    return ink_sparks(cv, [[(4, 9), (20, 5)], [(21, 9), (6, 4)], [(5, 6), (19, 11)]][k])


def ink_sparks(cv: Cv, pts: Sequence[tuple[int, int]]) -> Cv:
    """떠오르는 불티에는 외곽선을 두르지 않는다"""
    cv.dots(pts, None)
    return ink(cv).dots(pts, FIRE[3])


def seat() -> Cv:
    """뿔장군의 자리. 너럭바위 위에 차양을 치고, 물리친 장사들의 띠를 빼곡히 걸었다.
    왕이 가운데를 가리므로 볼 것은 양옆과 머리 위에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = (w - 1) / 2
    # 뒤쪽 기둥과 띠를 거는 가로대
    for px in (27, 130):
        pole(cv, [(px, 112, 2.4), (px, 26, 2.2)], 9201 + px)
    lay(cv, x * 0, [LACQ[0]], (x > 28) & (x < 130) & (y > 32) & (y < 106))
    r = rng(9210)
    for i, px in enumerate(range(33, 128, 9)):
        belt(cv, px, 34, 62 + int(r.integers(0, 9)), [3, 0, 2, 4, 1][i % 5], DIM, LACQ[0])
    pole(cv, [(20, 44, 1.8), (137, 44, 1.8)], 9211)
    # 띠마다 길이가 다르다. 가지런하면 책장에 꽂힌 책으로 읽힌다
    for i, (px, ln) in enumerate(((34, 47), (49, 34), (64, 50), (79, 38), (94, 52), (109, 35), (124, 45))):
        belt(cv, px, 44, ln, (1, 2, 0, 3, 4, 1, 0)[i])
    # 너럭바위. 윗면은 달빛을 받아 밝고 앞면은 둥글게 말려 내려간다
    one = Cv(w, h)
    put(one, dome(75, 23, 9221, cracks=2, power=3.0, rough=1.0, bias=-0.1, line=None), mid + 0.5, 117)
    topface = np.hypot((x - mid) / 68, (y - 104) / 9.5) + (fbm(x, y, 9, 4, 9222, 2) - 0.5) * 0.10
    lay(one, clean(np.clip(np.floor(4.4 + (fbm(x, y, 14, 3, 9223, 3) - 0.5) * 3 - (x - mid) / 90), 3, 5), 2), GRANITE, topface < 1)
    lay(one, x * 0, [IVORY[1]], (topface >= 1) & (topface < 1.06) & (y > 104))
    over(cv, one)
    # 멍석
    mat = Cv(w, h)
    q = np.hypot((x - mid) / 44, (y - 104) / 6.4)
    lay(mat, np.where(q > 0.86, 1, 3 + ((np.floor(x / 3) + np.floor(y)) % 2) - (x > mid + 22)), STRAW, q <= 1)
    over(cv, mat)
    # 바위 앞면에 새긴 씨름꾼
    carving(cv, 20, 114)
    # 앞 기둥. 붉은 천을 감아 올렸다
    for px, lean in ((9, 1), (148, -1)):
        pole(cv, [(px, 132, 3.4), (px + lean, 24, 2.8)], 9230 + px)
        for j in range(34, 128, 11):
            for i in range(-3, 4):
                yy = j + round((i + 3) * 0.7)
                if alpha(cv)[yy, px + i] and i > -3 and i < 3:
                    cv.rect(px + i, yy, 1, 4, RED[3] if i < -1 else RED[2] if i < 2 else RED[1])
    # 차양. 뒤에서 앞으로 처지며 쪽빛과 흰 줄이 번갈아 간다
    roof = Cv(w, h)
    sag = np.sin((x - 4) / (w - 9) * np.pi)
    t = np.clip((y - 9 - sag * 2) / (17 + sag * 3), 0, 1.001)
    half = 56 + 19 * t
    u = (x - mid) / half
    m = (np.abs(u) <= 1) & (t > 0) & (t <= 1)
    k = np.floor((u + 1) * 6.5).astype(int)
    fold = np.sin((u + 1) * 6.5 * np.pi) * 0.4 + (0.5 - t) * 1.3 - u * 0.5 + (fbm(x, y, 11, 5, 9240, 2) - 0.5) * 1.4
    lev = np.clip(np.floor(1.5 + fold), 0, 2)
    lay(roof, lev, [BLUE[1], BLUE[2], BLUE[3]], m & (k % 2 == 0))
    lay(roof, lev, [IVORY[1], IVORY[2], IVORY[3]], m & (k % 2 == 1))
    over(cv, roof)
    # 앞자락. 세모꼴 오색 술이 달렸다
    front = np.round(26 + np.sin((np.arange(w) - 4) / (w - 9) * np.pi) * 5)
    drop = Cv(w, h)
    for i in range(4, w - 4):
        c = (i - 4) // 10
        j = (i - 4) % 10
        ln = 6 + round((1 - abs(j - 4.5) / 4.5) * 7)
        lo, md, hi = FIVE[[1, 2, 0, 3, 4][c % 5]]
        for q_ in range(ln):
            drop.px(i, int(front[i]) + q_, hi if j < 3 else lo if j > 7 else md)
        drop.rect(i, int(front[i]), 1, 3, RED[2]).px(i, int(front[i]), RED[3]).px(i, int(front[i]) + 3, BRASS[2])
    over(cv, drop)
    # 기둥 끝의 장식과 작은 깃발
    for px, way in ((9, 1), (148, -1)):
        one = Cv(w, h)
        one.oval(px - 3, 17, 7, 7, BRASS[2]).rect(px - 2, 18, 2, 2, BRASS[3]).px(px + 2, 22, BRASS[1]).rect(px - 1, 14, 3, 3, BRASS[1])
        over(cv, one)
    # 한가운데의 뿔 표지
    one = Cv(w, h)
    one.oval(round(mid) - 13, 5, 28, 28, LACQ[1]).oval(round(mid) - 12, 6, 26, 26, RED[1]).oval(round(mid) - 11, 7, 23, 22, RED[2])
    over(cv, one)
    horns(cv, round(mid) - 7, 10)
    # 양옆에 늘어뜨린 큰 띠와 발치의 솔가지
    for px, k_, ln in ((18, 2, 58), (140, 4, 60)):
        belt(cv, px, 45, ln, k_, big=1)
    rocks_at(cv, [(8, 133, 7, 6, 9251), (150, 133, 6.5, 6, 9252), (20, 136, 5, 3.4, 9253), (138, 136.5, 5.5, 3, 9254)])
    tufts_at(cv, 138, (14, 28, 32, 126, 131, 144), 9255, 5)
    cone(cv, 40, 132, 0)
    cone(cv, 110, 133, 1)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"pine": pine(), "drum": drum(), "prize": prize(), "rope": rope(), "seat": seat()}
    out |= {f"flag{i}": flag(i) for i in range(2)} | {f"torch{i}": torch(i) for i in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (240, 50, 39)
RING = (240, 181, 214, 66)
FAR = [PURPLE[0], PURPLE[1], NIGHT[2], NIGHT[3], NIGHT[4], NIGHT[4]]
MIDDLE = [PURPLE[0], PURPLE[1], HAIR[2], IVORY[0], IVORY[1], IVORY[2]]


def sky(cv: Cv) -> None:
    """쪽빛 밤이 내려앉고 산등에만 노을이 남은 하늘"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 90, 6, 9401, 3) - 0.5
    v = y + n * 17 - np.abs(x - 240) * 0.025
    lev = sum((v > c).astype(float) for c in (24, 40, 53, 63, 71, 78, 86))
    lay(cv, clean(np.where(y < 5, 0, lev), 3), [BLUE[0], BLUE[1], PURPLE[1], ROSE[0], ROSE[1], LACQ[4], FOX[2], FOX[3]])
    r = rng(9402)
    mx, my, mr = MOON
    d = np.hypot(x - mx, y - my)
    for _ in range(90):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 40))
        if d[sy, sx] > mr + 14:
            cv.px(sx, sy, [BLUE[3], PURPLE[3], BLUE[4], IVORY[2]][int(r.integers(4))])
    for sx, sy in ((132, 12), (176, 22), (322, 10), (360, 26), (110, 30)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], BLUE[4]).px(sx, sy, IVORY[3])
    # 달무리와 달
    for rad, step in ((mr + 13, {BLUE[0]: BLUE[1], BLUE[1]: PURPLE[1], PURPLE[1]: PURPLE[2], ROSE[0]: ROSE[1], ROSE[1]: ROSE[2]}), (mr + 6, {BLUE[1]: PURPLE[1], PURPLE[1]: PURPLE[2], PURPLE[2]: PURPLE[3], ROSE[1]: ROSE[2]})):
        m = (d + n * 16 < rad) & (y > 5)
        cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(cv.recolor(step).im), 0).astype(np.uint8), "RGBA"), 0, 0)
    face = fbm(x, y, 15, 12, 9403, 2)
    q = ((x - mx) * 0.6 + (y - my)) / mr
    lay(cv, clean(np.clip(2.0 - (face > 0.57) - (q > 0.95), 0, 2), 3), [FOX[3], GLOW, IVORY[3]], d < mr + 0.3)
    # 노을을 머금은 엷은 구름
    for cx, cy, w, hh, a, b in ((70, 44, 66, 3, ROSE[1], ROSE[2]), (150, 60, 54, 3, ROSE[2], FOX[3]), (338, 56, 58, 3, ROSE[1], ROSE[2]), (420, 40, 60, 3, PURPLE[2], ROSE[1]), (300, 70, 40, 2.4, ROSE[2], FOX[3])):
        c = fbm(x, y, 40, 4, 9404, 3)
        e = np.hypot((x - cx) / w, (y - cy) / hh) + (c - 0.5) * 1.5
        lay(cv, np.where(y < cy, 1.0, 0.0), [a, b], clean((e < 0.75).astype(float), 2) > 0)


def hill(cv: Cv, line: np.ndarray, ramp: Sequence[str], seed: int, low: int = 130) -> None:
    """산비탈 한 겹. 능선에 빛이 걸리고 골이 아래로 흐른다"""
    x, y = mesh(BW, BH)
    top = np.round(line + (fbm(x, x * 0, 11, 9, seed, 3)[0] - 0.5) * 7)[None, :]
    depth = y - top
    n = fbm(x + depth * np.sign(240 - x) * -0.8, y, 12, 16, seed + 1, 3)
    lev = 1.2 + (n - 0.5) * 3.4 - depth / 34 + (depth < 1.6) * 1.4
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 3), list(ramp), (depth >= 0) & (y < low))


def far_pines(cv: Cv, line: np.ndarray, xs: Sequence[int], seed: int, c: tuple[str, str, str], size: float) -> None:
    """능선에 선 작은 소나무들. 납작한 우산 꼴이다"""
    r = rng(seed)
    for px in xs:
        s = size * r.uniform(0.7, 1.25)
        foot = line[min(max(px, 0), BW - 1)] + 3
        lean = r.uniform(-0.3, 0.3)
        for j in range(round(s * 2.1)):
            cv.rect(round(px + lean * j), round(foot - j), 1 + (s > 6), 1, c[0] if j % 3 else c[1])
        for k, (dx, dy, wd) in enumerate(((0.75, 1.25, 0.8), (-0.75, 1.55, 0.85), (0.1, 2.1, 1.15))):
            cx, cy, half = px + lean * s * 2 + dx * s, foot - dy * s, wd * s
            for i in range(round(-half), round(half) + 1):
                t = round(math.sqrt(max(0, 1 - (i / half) ** 2)) * s * 0.42) + (i % 3 == 0)
                cv.rect(round(cx + i), round(cy - t), 1, t + 2, c[1]).px(round(cx + i), round(cy - t), c[2])


def expression(cv: Cv, cx: float, cy: float, s: float, mood: int, dark: str, lit: str) -> None:
    """바위의 금과 옹이가 얼굴처럼 보인다. s는 반지름쯤"""
    g = max(2, round(s * 0.36))
    e = max(2, round(s * 0.22))
    for way in (-1, 1):
        ex = round(cx + way * g)
        for i in range(-e, e + 1):
            up = round((1 - (i / e) ** 2) * e * 0.55)
            yy = round(cy) - (up if mood % 3 != 1 else 0) + (0 if mood % 3 != 2 else 2 * up)
            cv.px(ex + i, yy + 1, lit).px(ex + i, yy, dark)
            if s > 13:
                cv.px(ex + i, yy + 1, dark).px(ex + i, yy + 2, lit)
    half = max(2, round(s * (0.30 if mood % 2 else 0.20)))
    yy = round(cy + s * 0.42)
    for i in range(-half, half + 1):
        dip = round((1 - (i / half) ** 2) * half * 0.55)
        cv.px(round(cx) + i, yy + dip + 1, lit).px(round(cx) + i, yy + dip, dark)
        if s > 13:
            cv.px(round(cx) + i, yy + dip + 1, dark).px(round(cx) + i, yy + dip + 2, lit)
    if mood % 2 and s > 9:
        for i in range(-half + 1, half):
            for j in range(yy, yy + round((1 - (i / half) ** 2) * half * 0.55)):
                cv.px(round(cx) + i, j, dark)


def headband(one: Cv, rx: float, ry: float, k: int, way: int) -> None:
    """구경꾼 바위의 이마에 두른 띠"""
    lo, md, hi = FIVE[k % 5]
    m = alpha(one)
    x, y = mesh(one.w, one.h)
    nx = (x - rx - 2) / rx
    t = max(2, round(ry * 0.2))
    mid = ry + 2 - ry * 0.42 + nx * nx * ry * 0.16
    b = m & (y >= np.round(mid)) & (y < np.round(mid) + t)
    edge = b & (y == np.round(mid) + t - 1)
    lay(one, np.clip(np.floor(1.9 + nx * way * 1.2), 0, 2), [lo, md, hi], b & (np.abs(nx) < 0.96))
    lay(one, x * 0, [lo], edge & (np.abs(nx) < 0.96))
    kx, ky = round(rx + 2 + way * -0.62 * rx), round(ry + 2 - ry * 0.36)
    s = max(2, round(ry * 0.2))
    for q in range(s * 2):
        one.rect(kx - s + round(math.sin(q * 0.7) * 1.0), ky + q, max(1, s - 1), 1, md if q % 3 else lo)
        one.rect(kx + 1 - round(math.sin(q * 0.7) * 0.8), ky + round(q * 0.8), max(1, s - 1), 1, hi if q % 3 else md)
    one.rect(kx - 1, ky - 1, 3, t + 1, hi)


# 구경꾼 바위 (줄, x, 폭, 높이, 얼굴, 띠). 얼굴과 띠가 없으면 -1. 줄은 뒤에서 앞으로
CROWD: list[tuple[int, float, float, float, int, int]] = [
    (0, 178, 9, 8, -1, -1), (0, 158, 12, 11, 0, 2), (0, 134, 12, 10, 1, -1), (0, 109, 14, 14, 2, 1), (0, 80, 14, 12, -1, -1), (0, 52, 16, 15, 0, 4), (0, 20, 17, 16, 1, -1),
    (0, 303, 10, 9, 1, -1), (0, 323, 11, 11, 0, 0), (0, 346, 13, 11, -1, -1), (0, 371, 13, 14, 1, 3), (0, 399, 15, 13, 0, -1), (0, 430, 16, 16, 2, 1), (0, 462, 17, 16, -1, -1),
    (1, 150, 12, 9, -1, -1), (1, 124, 15, 13, 1, 0), (1, 92, 17, 14, 0, -1), (1, 57, 19, 18, 1, 1), (1, 18, 21, 19, 2, -1),
    (1, 331, 12, 9, 0, -1), (1, 357, 15, 13, 1, 2), (1, 389, 17, 15, 2, -1), (1, 425, 19, 18, 1, 4), (1, 463, 21, 20, 0, -1),
]
TIERS = [(262, 88), (240, 73)]


def tier_y(row: int, x: float) -> float:
    rx, ry = TIERS[row]
    return 177 - ry * math.sqrt(max(0.0, 1 - ((x - 240) / rx) ** 2))


def spectator(cv: Cv, i: int) -> None:
    row, cx, rx, ry, mood, tie = CROWD[i]
    foot = tier_y(row, cx)
    way = 1 if cx < 240 else -1
    one = dome(rx, ry, 9500 + i, [FAR, GRANITE][row], way, [0.0, -0.45][row], cracks=1 if mood < 0 else 0, line=PURPLE[0] if row == 0 else INK)
    if tie >= 0:
        headband(one, rx, ry, tie, way)
    if mood >= 0:
        expression(one, rx + 2 + way * rx * 0.14, ry + 2 + ry * (0.08 if tie < 0 else 0.18), min(rx, ry), mood, PURPLE[0], [NIGHT[4], IVORY[3]][row])
    put(cv, one, cx, foot - ry + 1)


def fire_stand(cv: Cv, x: int, foot: int, k: int, s: float = 1.0) -> None:
    """먼 화톳불"""
    ln = round(20 * s)
    cv.line([(x - round(5 * s), foot), (x + round(3 * s), foot - ln)], HAIR[0], 2).line([(x + round(5 * s), foot), (x - round(3 * s), foot - ln)], DIRT[1], 2)
    cv.rect(x - round(5 * s), foot - ln - 2, round(10 * s) + 1, 3, INK).rect(x - round(5 * s), foot - ln - 2, round(5 * s), 1, STEEL[2])
    flame(cv, x, foot - ln - 3, 11 * s, 17 * s, k)


def far_flag(cv: Cv, x: int, foot: int, tall: int, w: int, h: int, k: int, way: int = 1) -> None:
    """바위 사이에 꽂은 오색 깃발"""
    one = Cv(w + 30, tall + 6)
    px = 6
    one.rect(px, 3, 2, tall, HAIR[0]).rect(px, 3, 1, tall, DIRT[3])
    one.oval(px - 1, 1, 4, 4, BRASS[2]).px(px, 2, BRASS[3])
    cloth = banner(w, h, k * 0.9, max(4, h // 5), k)
    bx = Cv(one.w, one.h)
    paste_in(bx, cloth, px - 1, 6)
    over(one, bx, HAIR[0])
    one.outline(HAIR[0])
    paste_in(cv, one if way > 0 else one.flip(), x - px if way > 0 else x - (one.w - px), foot - one.h + 3)


def champion(cv: Cv) -> None:
    """달을 등지고 고갯마루에 버티고 선 뿔장군의 그림자. 뿔에 묶은 띠들이 바람에 날린다. 싸우는 왕의 검은 뿔이 앞에 겹치므로 먹빛을 쓰지 않는다"""
    cx, foot = 240, 97
    one = Cv(130, 100)
    ox, oy = 65, 95
    x, y = mesh(130, 100)
    dim = PURPLE[1]
    dark = [PURPLE[0], dim, dim]
    # 벌려 디딘 다리와 발
    for w in (-1, 1):
        tube(one, [(ox + w * 8, oy - 21, 7.5), (ox + w * 19, oy - 14, 6.0), (ox + w * 19, oy - 4, 4.2)], dark, 1)
        one.oval(ox + w * 21 - 8, oy - 6, 16, 6, dim)
        # 허리를 짚은 큰 팔. 팔꿈치 안쪽으로 달빛이 새어 나온다
        tube(one, [(ox + w * 13, oy - 47, 7.0), (ox + w * 29, oy - 44, 5.4), (ox + w * 31, oy - 38, 4.6), (ox + w * 18, oy - 26, 4.4)], dark, 2)
        # 알통을 자랑하는 작은 팔
        tube(one, [(ox + w * 13, oy - 51, 3.0), (ox + w * 24, oy - 57, 3.0), (ox + w * 23, oy - 66, 2.4)], dark, 3)
        one.oval(ox + w * 23 - 3, oy - 71, 7, 7, dim)
    # 등딱지와 머리
    one.oval(ox - 18, oy - 56, 37, 40, dim).oval(ox - 9, oy - 63, 19, 17, dim)
    # 끝이 거듭 갈라진 큰 뿔
    tube(one, [(ox, oy - 58, 3.6), (ox, oy - 74, 2.9)], dark, 4)
    for w in (-1, 1):
        tube(one, [(ox, oy - 74, 2.9), (ox + w * 9, oy - 80, 2.5), (ox + w * 14, oy - 88, 1.4)], dark, 5)
        tube(one, [(ox + w * 9, oy - 80, 2.2), (ox + w * 18, oy - 81, 1.2)], dark, 6)
    # 왼쪽 가장자리에만 걸린 빛
    m = alpha(one)
    lay(one, x * 0, [PURPLE[2]], m & ~np.roll(m, 1, 1) & (y > oy - 58))
    lay(one, x * 0, [PURPLE[0]], m & ~np.roll(m, -1, 1))
    for q in range(-14, -4):
        t = oy - 56 + round((1 - math.sqrt(1 - (q / 18.5) ** 2)) * 20)
        one.rect(ox + q, t + 3, 1, 2, PURPLE[2])
    one.line([(ox, oy - 44), (ox, oy - 28)], PURPLE[0])
    # 샅바
    one.poly([(ox - 16, oy - 27), (ox + 16, oy - 27), (ox + 17, oy - 21), (ox - 17, oy - 21)], RED[2]).rect(ox - 16, oy - 27, 33, 1, RED[3]).rect(ox - 17, oy - 21, 35, 1, RED[1])
    one.poly([(ox - 5, oy - 20), (ox + 5, oy - 20), (ox + 4, oy - 11), (ox - 4, oy - 11)], RED[2]).rect(ox - 2, oy - 20, 1, 9, RED[1]).rect(ox + 2, oy - 20, 1, 9, RED[1])
    # 부릅뜬 눈
    for w in (-1, 1):
        one.poly([(ox + w * 2, oy - 54), (ox + w * 7, oy - 57), (ox + w * 7, oy - 54), (ox + w * 4, oy - 53)], FIRE[3])
    # 뿔의 띠
    for i, c in enumerate((3, 1, 2, 0)):
        _, md, hi = FIVE[c]
        yy = oy - 76 + i * 4
        one.rect(ox - 4, yy, 9, 3, md).rect(ox - 4, yy, 9, 1, hi)
        for q in range(30 - i * 4):
            wave = math.sin(q * 0.36 + i * 1.2) * (0.5 + q * 0.06)
            one.rect(ox + 5 + q, yy + round(wave - q * (0.22 - i * 0.05)), 1, 3 if q < 24 - i * 4 else 2, hi if math.cos(q * 0.36 + i * 1.2) < 0 else md)
    paste_in(cv, one, cx - ox, foot - oy)


def garland(cv: Cv, a: Pt, b: Pt, sag: float) -> None:
    """소나무와 깃대를 잇는 줄에 매단 오색 세모 깃발"""
    n = round(b[0] - a[0])
    at = lambda i: (round(a[0] + i), round(a[1] + (b[1] - a[1]) * i / n + sag * 4 * i / n * (1 - i / n)))
    for i in range(n + 1):
        cv.px(*at(i), PAPER[2])
    for k in range(n // 9):
        px, py = at(4 + k * 9)
        lo, md, hi = FIVE[k % 5]
        for j, half in enumerate((3, 3, 2, 2, 1, 1, 0)):
            cv.rect(px - half, py + 1 + j, half * 2 + 1, 1, md).px(px - half, py + 1 + j, hi).px(px + half, py + 1 + j, lo)


def pass_top(cv: Cv) -> None:
    """고갯마루의 너럭바위. 왕의 그림자가 딛고 선다"""
    put(cv, dome(40, 11, 9481, MIDDLE, -1, 0.2, power=2.8, cracks=2, line=PURPLE[0]), 240, 103)


def big_pine(cv: Cv, trunk: list[tuple[float, float, float]], limbs: list[list[tuple[float, float, float]]], seed: int) -> None:
    """화면 양옆에 선 붉은 소나무의 줄기. 거북 등 같은 껍질이 갈라졌다"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    for i, pts in enumerate(limbs):
        tube(one, pts, BARK[:5], seed + 1 + i, 1.1)
    m = tube(one, trunk, BARK, seed, 0.7)
    r = rng(seed, 7)
    j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
    ci, cj, f1, f2, dx, dy = worley(x / 7.5 + 2, y / 9.5 + 2, *j)
    low = np.clip((y - 40) / 80, 0, 1)
    gap = m & (f2 - f1 < 0.05 + 0.10 * low)
    lay(one, x * 0, [LACQ[0]], gap)
    lay(one, x * 0, [LACQ[4]], m & ~gap & (dy < -0.24) & (f2 - f1 < 0.28) & (r.random((40, 40))[cj, ci] > 0.35))
    over(cv, one)


def ring_at(q: float, rx: float, ry: float) -> Pt:
    return RING[0] + rx * math.cos(q), RING[1] + ry * math.sin(q)


def ground(cv: Cv) -> None:
    """새끼줄로 두른 둥근 모래판. 판 안은 고운 모래라 조용하고 밖에는 솔잎이 깔렸다"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    cx, cy, rx, ry = RING
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    seam = 100 + np.round(fbm(x, x * 0, 9, 9, 9601, 2) * 4)
    n = fbm(u, v, 26, 4, 9602, 3)
    warm = np.zeros(x.shape)
    for fx, fy in ((152, 116), (328, 116), (30, 196), (450, 196)):
        warm = np.maximum(warm, 1 - np.hypot((x - fx) / 74, (y - fy) / 30))
    # 판 밖
    lev = 1.5 + (n - 0.5) * 2.6 + np.clip(warm, 0, 1) * 1.2 - np.clip((y - 190) / 60, 0, 1) * 0.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [DIRT[1], DIRT[2], DIRT[3], DIRT[4]], y >= seam)
    # 판 안. 가장자리는 둑의 그늘이 지고 가운데가 밝다
    fine = fbm(u, v, 34, 3, 9603, 3)
    lev = 1.75 + (fine - 0.5) * 3.0 + np.clip(warm, 0, 1) * 0.9 - np.clip((d - 0.86) / 0.14, 0, 1) * 1.2
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [DIRT[3], DIRT[4], PAPER[1], PAPER[2]], (d < 1) & (y >= seam))
    r = rng(9604)
    # 빗질한 결은 판을 따라 둥글게 돈다
    for k in range(70):
        a, q = r.uniform(0, 2 * math.pi), r.uniform(0.25, 0.93)
        for i in range(int(r.integers(40, 130))):
            px, py = ring_at(a + i * 0.0024 / q, rx * q, ry * q)
            if 0 <= px < BW and 108 < py < BH:
                cv.px(round(px), round(py), PAPER[1] if k % 3 else DIRT[5])


def litter(cv: Cv) -> None:
    """판 밖에 깔린 솔잎과 솔방울, 잔돌"""
    r = rng(9621)
    cx, cy, rx, ry = RING
    for i in range(620):
        px, py = int(r.integers(-3, BW)), int(r.integers(104, BH))
        inside = math.hypot((px - cx) / rx, (py - cy) / ry)
        if inside < 1.04 and r.random() > 0.035:
            continue
        s = 1 + (py > 170)
        c = [LACQ[3], LACQ[2], FOX[1], GRASS[2], LACQ[4]][int(r.integers(5))] if inside > 1.04 else DIRT[3]
        ln = (2 + s * 2) if inside > 1.04 else 3
        way = -1 if r.random() < 0.5 else 1
        for k in range(ln):
            cv.px(px + k, py + round(k * 0.4) * way, c).px(px + k, py - round(k * 0.25) * way, c)


def ring_rope(cv: Cv) -> None:
    """판을 두른 굵은 새끼줄. 앞으로 올수록 굵다"""
    _, _, rx, ry = RING
    one = Cv(BW, BH)
    at = 0.0
    last = ring_at(math.pi / 2, rx, ry)
    steps = 3600
    for i in range(steps + 1):
        q = math.pi / 2 + 2 * math.pi * i / steps
        px, py = ring_at(q, rx, ry)
        s = 0.55 + (py - 114) / 130
        at += math.hypot(px - last[0], (py - last[1])) / s
        last = (px, py)
        half = 3.6 * s
        for j in range(round(half * 2) + 1):
            t = j / (half * 2)
            ph = (at / 7.5 + t * 0.55) % 1
            lev = 4.7 - t * 3.0 - (ph < 0.2) * 1.8 + (ph > 0.55) * 0.5
            one.px(round(px), round(py - half + j), STRAW[int(np.clip(round(lev), 0, 5))])
    m = alpha(one)
    shade = np.zeros_like(m)
    shade[3:] = m[:-3]
    lay(cv, np.zeros((BH, BW)), [DIRT[1]], shade & ~m)
    over(cv, one, HAIR[0])
    # 줄에 끼운 오색 헝겊
    for i, q in enumerate(np.linspace(math.pi + 0.18, 2 * math.pi - 0.18, 13)):
        px, py = ring_at(q, rx, ry)
        s = 0.55 + (py - 114) / 130
        lo, md, hi = FIVE[i % 5]
        w = max(3, round(5 * s))
        tag = Cv(BW, BH)
        tag.rect(round(px) - w // 2, round(py - 4 * s), w, round(9 * s), md).rect(round(px) - w // 2, round(py - 4 * s), 1, round(9 * s), hi).rect(round(px) + w - w // 2 - 1, round(py - 3 * s), 1, round(8 * s), lo)
        over(cv, tag, HAIR[0])


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    i = np.arange(BW, dtype=float)
    off = np.abs(i - 240)
    ridge0 = 78 - 9 * np.sin(i * 0.031 + 1) - 5 * np.sin(i * 0.074)
    hill(cv, ridge0, [PURPLE[1], PURPLE[2], ROSE[1]], 9410)
    ridge1 = 97 - np.clip(off - 40, 0, 240) * 0.17 - 4 * np.sin(i * 0.05)
    hill(cv, ridge1, [PURPLE[0], PURPLE[1], ROSE[0]], 9420)
    far_pines(cv, ridge1, [6, 24, 40, 62, 84, 98, 118, 142, 166, 312, 336, 352, 378, 396, 420, 440, 458, 474], 9430, (LACQ[0], PURPLE[0], LEAF[0]), 6.5)
    # 솔숲이 바위 뒤를 메운다
    ridge2 = 100 - np.clip(off - 52, 0, 240) * 0.12
    hill(cv, ridge2, [LEAF[0], LEAF[0], LEAF[1]], 9440, 190)
    pass_top(cv)
    champion(cv)
    ground(cv)
    order = sorted(range(len(CROWD)), key=lambda k: (CROWD[k][0], tier_y(CROWD[k][0], CROWD[k][1])))
    for k in [q for q in order if CROWD[q][0] == 0]:
        spectator(cv, k)
    garland(cv, (92, 50), (192, 53), 7)
    garland(cv, (289, 53), (396, 56), 7)
    for a, k, way in ((197, 0, -1), (283, 2, 1)):
        far_flag(cv, a, 100, 48, 11, 26, k, way)
    litter(cv)
    for k in [q for q in order if CROWD[q][0] == 1]:
        spectator(cv, k)
    ring_rope(cv)
    fire_stand(cv, 171, 111, 0)
    fire_stand(cv, 310, 111, 1)
    # 양옆의 소나무
    big_pine(cv, [(14, 176, 13), (10, 150, 10.5), (14, 122, 9.4), (24, 96, 8.4), (28, 70, 7.4), (20, 44, 6.2), (26, 22, 4.6)],
             [[(26, 74, 4.4), (46, 62, 3.4), (70, 56, 2.2)], [(22, 48, 3.6), (42, 36, 2.8), (62, 30, 1.8)], [(14, 170, 7), (34, 178, 3)], [(12, 170, 7), (-6, 180, 4)]], 9700)
    big_pine(cv, [(470, 172, 12), (474, 148, 9.6), (468, 120, 8.6), (456, 96, 7.8), (454, 72, 6.8), (462, 48, 5.6), (456, 24, 4.2)],
             [[(456, 76, 4.0), (438, 66, 3.0), (414, 62, 2.0)], [(460, 50, 3.4), (442, 40, 2.6), (424, 36, 1.7)], [(468, 166, 6.5), (448, 174, 2.8)]], 9710)
    pads(cv, [(78, 58, 24, 12), (50, 62, 14, 9), (6, 52, 22, 14), (64, 36, 26, 13), (90, 32, 12, 8), (14, 32, 28, 15), (40, 21, 28, 13)], 9720, ln=5, gap=3.4)
    pads(cv, [(408, 64, 20, 11), (432, 67, 12, 8), (474, 54, 20, 13), (420, 42, 24, 12), (398, 40, 10, 7), (466, 36, 26, 14), (442, 23, 26, 12)], 9730, ln=5, gap=3.4)
    # 앞쪽 모서리
    for one, px, py in ((torch(0), 30, 190), (drum(), 30, 236), (prize(), 450, 237), (torch(2), 454, 190)):
        paste_in(cv, one, px - one.w // 2, py - one.h + 1)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def mob(k: int) -> Image.Image:
    return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_hornking.json").read_text(encoding="utf-8"))
    return cell("boss_hornking.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9900)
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
        ("seat", 11, 3), ("flag0", 6, 2), ("flag1", 15, 5), ("torch0", 7, 3), ("torch1", 16, 6), ("pine", 4, 5), ("drum", 15, 9), ("prize", 4, 7), ("rope", 15, 7),
        ("pine", 12, 9), ("rope", 8, 9), ("torch2", 4, 9), ("prize", 13, 10), ("flag0", 8, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 8), (4, 8)))]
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
    cv, r = Cv(T * 24, T * 9), rng(9950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "props")}
    gap = 12
    left = max(ims[n].width for n in ("map", "map_seat", "tiles"))
    wide = left + gap + max(ims[n].width for n in ("battle", "battle_king", "props"))
    cols = (("map", "map_seat", "tiles"), 0), (("battle", "battle_king", "props"), left + gap)
    tall = max(sum(ims[n].height + gap for n in names) for names, _ in cols)
    big = Image.new("RGB", (wide, tall), NIGHT[0])
    for names, x0 in cols:
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"pine": (72, 78), "drum": (50, 54), "flag0": (34, 60), "flag1": (34, 60), "prize": (54, 50), "rope": (56, 30),
              "torch0": (26, 54), "torch1": (26, 54), "torch2": (26, 54), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=DIRT[4])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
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
