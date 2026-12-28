"""털실 뒷마당(yarnyard)의 타일, 소품, 전투 배경을 그린다. 해 질 녘 초가 뒷마당에 양을 닮은 구름이 떠 있고, 열두 빛깔 목도리가 언덕을 넘어오고, 고양이들이 낮달을 본다.

실행: python3 tools/art/place_yarnyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_yarnyard·props_yarnyard(png)와 bg_yarnyard.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_cloudsea import billow
from place_frogpond import dome
from place_spiderwood import over, put, rim, scatter
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, rng, tube

ID = "yarnyard"
LEAF, TEAL, GRASS, HEAL = PAL["leaf"], PAL["teal"], PAL["grass"], PAL["heal"]
ROCK, DIRT, PAPER, HAIR, IVORY = PAL["rock"], PAL["dirt"], PAL["paper"], PAL["hair"], PAL["ivory"]
PURPLE, ROSE, RED, LACQ, FIRE = PAL["purple"], PAL["rose"], PAL["red"], PAL["lacquer"], PAL["fire"]
FOX, BRASS, STEEL, BLUE, NIGHT = PAL["fox"], PAL["brass"], PAL["steel"], PAL["blue"], PAL["night"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서. 털실의 그늘은 보랏빛으로 둔다
CREAM = [PURPLE[2], IVORY[1], IVORY[2], IVORY[3], WHITE]
CORAL = [ROSE[0], ROSE[1], RED[3], ROSE[2], GLOW]
SKY = [BLUE[1], BLUE[2], BLUE[3], BLUE[4], STEEL[4]]
LILAC = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4], WHITE]
HONEY = [LACQ[2], FOX[1], FOX[2], BRASS[3], FIRE[4]]
MINT = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], HEAL[3]]
HEDGE = [PURPLE[0], LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
# 벽의 덤불. 가장 어두운 잎도 초록이어야 밑동이 허공에서 잘린 것처럼 보이지 않는다
THICK = [LEAF[0], *HEDGE[1:]]
STEM = [ROCK[1], DIRT[0], DIRT[2], DIRT[3], DIRT[4]]
BAMBOO = [DIRT[2], BRASS[1], PAPER[1], PAPER[3], FIRE[4]]
WICKER = [DIRT[0], DIRT[1], DIRT[2], DIRT[4], PAPER[3]]
# 열두 해를 잇는 목도리. 빛깔마다 그늘, 바탕, 빛
YEARS = [(RED[1], RED[2], RED[3]), (IVORY[1], IVORY[2], IVORY[3]), (BLUE[2], BLUE[3], BLUE[4]), (BRASS[1], BRASS[2], BRASS[3]), (TEAL[1], TEAL[2], TEAL[3]), (ROSE[1], ROSE[2], GLOW),
         (PURPLE[1], PURPLE[2], PURPLE[3]), (FOX[1], FOX[2], FOX[3]), (IVORY[1], IVORY[2], IVORY[3]), (HEAL[0], HEAL[1], HEAL[2]), (BLUE[1], BLUE[2], BLUE[3]), (PURPLE[2], PURPLE[3], PURPLE[4])]
LAWN, FRESH, DULL = GRASS[5], LEAF[4], GRASS[4]


# ---------------------------------------------------------------- 함께 쓰는 붓

def yarn(cv: Cv, cx: float, cy: float, r: float, ramp: Sequence[str], seed: int, pitch: float = 3.0, line: str | None = INK, bias: float = 0.0, squash: float = 1.0) -> None:
    """털실 뭉치. 서로 다른 쪽으로 감은 띠 셋이 겹치고, 띠 안에서 굵은 실이 나란히 돈다"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / (r * squash)
    d = np.hypot(nx, ny)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    g = rng(seed)
    turn = g.uniform(0, math.pi)
    lev = (0.50 - nx * 0.32 - ny * 0.42 + nz * 0.14 + bias) * len(ramp)
    groove, done = np.zeros_like(x), np.zeros(x.shape, bool)
    for k, wide in enumerate((0.42, 0.52, 9.0)):
        a, tilt = turn + k * 1.05 + g.uniform(-0.2, 0.2), g.uniform(-0.25, 0.25)
        s = np.arcsin(np.clip((nx * math.cos(a) + ny * math.sin(a)) * math.cos(tilt) + nz * math.sin(tilt), -1, 1))
        band = (np.abs(s) < wide) & ~done
        phase = (s * r / pitch + 40) % 1
        groove = np.where(band, np.where(phase < 1.05 / pitch, 1.0, np.where(phase > 1 - 0.9 / pitch, -0.35, 0)), groove)
        # 띠의 가장자리는 아래로 파고들어 한 단 어둡다
        groove = np.where(band & (np.abs(s) > wide - 1.1 / r), 1.3, groove)
        done |= band
    # 테두리를 조금 깎아야 위아래와 양옆 끝에 한 점짜리 혹이 생기지 않는다
    lay(one, np.clip(np.floor(lev - groove), 0, len(ramp) - 1), list(ramp), d < 1 - 0.25 / r)
    if line:
        over(cv, one, line, True)
    else:
        cv.paste(one, 0, 0)


def scarf(cv: Cv, pts: Sequence[tuple[float, float, float]], ln: float = 7, first: int = 0, line: str | None = INK, bands: Sequence[Sequence[str]] = YEARS, bend: int = 8, fold: float = 0.0) -> None:
    """목도리. 고무뜨기의 골이 지고 열두 빛깔이 차례로 바뀐다. pts는 (x, y, 반너비)"""
    pts = smooth(list(pts), bend)
    x, y = mesh(cv.w, cv.h)
    best, across, along, light = np.full(x.shape, 9.0), np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
    run = 0.0
    for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay
        n = max(math.hypot(vx, vy), 1e-3)
        t = np.clip(((x - ax) * vx + (y - ay) * vy) / n**2, 0, 1)
        ex, ey, rad = x - (ax + vx * t), y - (ay + vy * t), ar + (br - ar) * t
        d = np.hypot(ex, ey) / rad
        near = d < best
        best = np.where(near, d, best)
        across, along = np.where(near, (ex * vy - ey * vx) / n, across), np.where(near, run + t * n, along)
        light = np.where(near, (ex * 0.8 + ey * 0.6) / rad, light)
        run += n
    m = best < 1
    band = np.floor(along / ln).astype(int) + first
    # 코를 하나하나 넣으면 좁은 폭에서 얼룩으로 보여 길이를 따르는 골만 둔다
    rib = (across + 41.5) % 4 < 1
    lev = 1.5 - light * 0.8 + np.sin(along / 9) * fold - rib * 0.8
    lev = np.clip(np.floor(lev), 0, 2).astype(int)
    lev = np.where(np.floor((along - 0.9) / ln) + first != band, 0, lev)
    one = Cv(cv.w, cv.h)
    k = len(bands)
    lay(one, (band % k) * 3 + lev, [c for b in bands for c in b], m)
    if line:
        over(cv, one, line, True)
    else:
        cv.paste(one, 0, 0)


def string(cv: Cv, pts: Sequence[tuple[float, float]], c: str, shade: str | None = None, wide: int = 1) -> None:
    """느슨한 실 한 가닥. shade를 주면 아래에 그늘이 진다"""
    line = [(round(a), round(b)) for a, b, _ in smooth([(a, b, 0) for a, b in pts], 10)]
    if shade:
        cv.line([(a, b + wide) for a, b in line], shade, wide)
    cv.line(line, c, wide)


def needle(cv: Cv, a: tuple[float, float], b: tuple[float, float], wide: int = 2, knob: float = 0.0) -> None:
    """대나무 바늘. a가 뾰족한 끝, b가 구슬 달린 끝"""
    one = Cv(cv.w, cv.h)
    one.line([a, b], BAMBOO[2], wide).line([a, b], BAMBOO[3])
    for t in (0.35, 0.7):
        one.px(round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t), BAMBOO[1])
    if knob:
        dome(one, b[0], b[1], knob, knob, [LACQ[1], RED[1], RED[2], RED[3]])
    over(cv, one, INK, True)


# 발목 양말. c 목, a b 줄무늬, h 뒤꿈치와 앞코
SOCK = ["...cccccc", "...cccccc", "...aaaaaa", "...bbbbbb", "...aaaaaa", "...bbbbbb", "..aaaaahh", ".bbbbbhhh", "haaaaahh.", "hhbbbbb..", ".hhbbb..."]


def sock(a: Sequence[str], b: Sequence[str], c: Sequence[str]) -> Cv:
    """양말 한 짝. a, b, c는 (바탕, 그늘). 오른쪽 가장자리가 어둡다"""
    one = Cv(9, 11)
    ramp = {"a": a, "b": b, "c": c, "h": c}
    for j, row in enumerate(SOCK):
        for i, ch in enumerate(row):
            if ch != ".":
                end = i + 1 >= len(row) or row[i + 1] == "." or i + 2 >= len(row) or row[i + 2] == "."
                one.px(i, j, ramp[ch][1 if end else 0])
    return one


def onion(cv: Cv, cx: float, cy: float, r: float, ramp: Sequence[str], sprout: int = 0) -> None:
    """양파. 결이 꼭지에서 밑동으로 휘어 내려간다"""
    if sprout:
        one = Cv(cv.w, cv.h)
        for k, (a, b) in enumerate(((-3, -sprout + 2), (3, -sprout + 1), (0, -sprout))):
            one.line([(cx, cy - r * 0.7), (cx + a * 0.4, cy - r + b * 0.5), (cx + a, cy - r + b)], (LEAF[3], LEAF[3], LEAF[4])[k], 2)
        over(cv, one, INK, True)
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / (r * 0.9)
    neck = (np.abs(x - cx) < 1.1 + np.clip(y - cy + r * 1.1, 0, 9) * 0.6) & (y > cy - r * 1.35) & (y < cy)
    m = (np.hypot(nx, ny) <= 1) | neck
    u = nx / np.sqrt(np.clip(1 - ny * ny, 0.12, 1))
    lev = (0.54 - nx * 0.34 - ny * 0.34) * len(ramp) - ((u * 3.2 + 40) % 1 < 0.26) * 0.8
    lay(one, np.clip(np.floor(lev), 0, len(ramp) - 1), list(ramp), m)
    over(cv, one, INK, True)
    cv.px(round(cx - r * 0.45), round(cy - r * 0.4), WHITE)


def cushion(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Sequence[str], trim: Sequence[str], paw: bool = False) -> None:
    """폭신한 비단 방석. 윗면이 넓고 옆이 두툼하며 네 귀에 술이 달렸다"""
    x, y = mesh(cv.w, cv.h)
    thick = ry * 0.85
    # 옆구리가 볼록해야 나무 통이 아니라 솜을 둔 방석으로 보인다
    box = lambda dy, q=1.0: (np.abs((x - cx) / rx / q) ** 3.2 + np.abs((y - cy - dy) / ry / q) ** 2.5) < 1
    one = Cv(cv.w, cv.h)
    depth = np.full(x.shape, -1.0)
    for k in range(math.ceil(thick), -1, -1):
        depth[box(k, 1 + 0.045 * math.sin(math.pi * min(1, (k + 1) / (thick + 1))))] = k / thick
    nx, ny = (x - cx) / rx, (y - cy) / ry
    lay(one, np.clip(np.floor(3.0 - depth * 2.6 - nx * 0.6), 0, 3), list(ramp[:4]), depth >= 0)
    # 가운데 단추로 당겨진 주름과 네 귀로 부푼 솜
    lay(one, x * 0, [ramp[1]], box(0) & ~box(-1.2))
    ang, d = np.arctan2(ny, nx), np.hypot(nx, ny)
    crease = np.cos(ang * 8) ** 6 * np.clip(1 - d * 1.5, 0, 1)
    lev = 3.35 - nx * 0.75 - ny * 0.95 - crease * 1.5 - (d < 0.16) * 1.4
    top = box(0, 0.97) & box(-1.2, 1)
    lay(one, clean(np.clip(np.floor(lev), 1, len(ramp) - 1), 1), list(ramp), top)
    edge = box(0.4) & ~box(-1)
    lay(one, (nx > 0.1).astype(float), [trim[3], trim[2]], edge & (ny > 0.1))
    over(cv, one, INK, True)
    if not paw:
        lay(cv, nx, [trim[1]], np.hypot(x - cx, (y - cy) * 1.5) < 3.4)
        lay(cv, nx, [trim[3]], np.hypot(x - cx + 0.6, (y - cy + 0.6) * 1.5) < 2.2)
    # 앞쪽 두 귀에 늘어진 술
    s = max(4, round(rx * 0.11))
    for way in (-1, 1):
        a, b = round(cx + way * rx * 0.93 - s / 2), round(cy + ry * 0.62)
        one = Cv(cv.w, cv.h)
        one.rect(a, b, s, s - 1, trim[2]).rect(a, b, 1, s - 1, trim[3]).rect(a, b + s - 2, s, 1, trim[0])
        for k in range(s):
            one.rect(a + k, b + s - 1, 1, s + 2 + (k * 2) % 3, trim[1 + (k + 1) % 2])
        over(cv, one, INK, True)
    if paw:
        # 주인을 기다리는 방석에 놓은 발바닥 수
        lay(cv, x * 0, [trim[2]], np.hypot((x - cx) / (rx * 0.20), (y - cy - ry * 0.18) / (ry * 0.30)) < 1)
        for a, b in ((-0.30, -0.12), (-0.11, -0.36), (0.11, -0.36), (0.30, -0.12)):
            lay(cv, x * 0, [trim[2]], np.hypot((x - cx - a * rx) / (rx * 0.085), (y - cy - b * ry) / (ry * 0.17)) < 1)


# ---------------------------------------------------------------- 타일

def floor(var: int) -> Cv:
    """짧고 고른 잔디. 풀잎이 뜨개코처럼 V자로 앉았다. 밝기가 비슷한 빛깔만 써서 몹이 묻히지 않는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LAWN)
    r = rng(9120, var)
    # 밝은 풀은 큰 얼룩이 되면 24px마다 되풀이돼 보이므로 코 크기로 잘게 흩는다. 코의 자리는 칸 너비를 나누어떨어지게 해 이음매가 없다
    for j in range(8):
        for i in range(6):
            q, nudge = r.random(), int(r.integers(2))
            if q < 0.46:
                continue
            # 줄마다 높이가 같으면 가로로 적은 글줄처럼 보인다
            a, b = i * 4 + (j % 2) * 2, j * 3 + nudge
            c = FRESH if q < 0.92 else DULL
            for p, s in ((0, 0), (1, 1), (2, 0), *(((0, 1), (2, 1)) if 0.70 < q < 0.92 else ())):
                cv.px((a + p) % T, b + s, c)
    return cv


# 고양이 발자국
PAW = ["..#.#..", "#.#.#.#", "#.....#", "..###..", ".#####.", ".##.##."]


def extra(var: int) -> Cv:
    cv = floor(var * 2 + 1)
    if var == 0:
        # 털실 한 가닥과 떨어진 단추
        string(cv, [(3, 8), (7, 5), (11, 8), (8, 11), (6, 8), (11, 5), (16, 8), (14, 13), (9, 15)], RED[3], GRASS[3])
        d = np.hypot(mesh(T, T)[0] - 16, mesh(T, T)[1] - 17)
        lay(cv, d * 0, [GRASS[2]], np.roll(d, 1, 0) < 3.6)
        lay(cv, (d < 2.6).astype(float), [BLUE[2], BLUE[4]], d < 3.6)
        return cv.dots([(15, 16), (17, 18)], BLUE[1]).dots([(17, 16), (15, 18)], BLUE[1])
    for a, b in ((3, 13), (13, 4)):
        cv.grid(a, b, PAW, {"#": GRASS[2]})
        cv.rect(a + 1, b + 6, 5, 1, FRESH)
    return cv


# 위에서 본 잎 도장. t 빛받은 등, b 몸, p 밑의 그늘
CANOPY = [["..ttt..", ".ttbbb.", "tbbbbbp", ".bbbbpp", "..ppp.."], [".ttt..", "tbbbb.", "bbbbbp", ".bbpp.", "..p..."], ["..ttt.", ".tbbbb", "tbbbbp", ".bbpp.", "..pp.."], [".tt..", "tbbb.", "bbbbp", ".bpp."]]


def wall_top(var: int) -> Cv:
    """위에서 내려다본 탱자나무 울타리. 1번에는 조그만 털실 뭉치가 그늘에 걸렸다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[0])
    for a, b in sorted(scatter(9181, 15, 5.0, 0.85), key=lambda p: p[1]):
        inside = 1 <= a <= 16 and 1 <= b <= 18
        r = rng(9180, a, b, var if inside else 0)
        if inside:
            a, b = min(max(a + int(r.integers(-1, 2)), 1), 16), min(max(b + int(r.integers(-1, 2)), 1), 18)
        stamp = CANOPY[int(r.integers(4))]
        back = -1 if r.random() < 0.5 else 1
        # 칸에 걸친 잎은 늘 같은 자리라 밝으면 24px마다 줄이 선다
        lit = LEAF[2] if inside and r.random() < 0.55 else LEAF[1]
        for j, row in enumerate(stamp):
            for i, ch in enumerate(row[::back]):
                if ch != ".":
                    cv.px((a + i) % T, (b + j) % T, {"t": lit, "b": LEAF[1], "p": PURPLE[0]}[ch])
    if var:
        # 두 칸에 한 번꼴로 나오므로 잎과 밝기가 비슷한 빛깔만 쓴다
        # 실 끝이 풀려 있어야 열매가 아니라 털실로 보인다
        put(cv, Cv(12, 10).grid(0, 0, ["..llr.......", ".lrlrr......", "lrlrrd......", "rlrrdr......", "rrrdrd......", ".rdrd..rr...", "..dd..r..r..", "....rr...r..", "........r...", "............"], {"l": PURPLE[2], "r": PURPLE[1], "d": PURPLE[0]}), 6, 7, LEAF[0])
    return cv


def yuzu(cv: Cv, x: int, y: int, dim: bool = False) -> None:
    """울타리에 달린 탱자"""
    c = {"h": FOX[3], "o": FOX[2], "d": FOX[1]} if not dim else {"h": FOX[2], "o": FOX[1], "d": LACQ[2]}
    put(cv, Cv(4, 4).grid(0, 0, [".ho.", "hood", "oodd", ".dd."], c), x, y, LEAF[0])


def thorns(cv: Cv, pts: Sequence[tuple[int, int, int, int]]) -> None:
    """초록 줄기에서 뻗은 긴 가시"""
    for a, b, p, q in pts:
        cv.line([(a, b), (a + p, b + q)], LEAF[4])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 빨랫줄이 지나가는 탱자나무 울타리. 1번에는 색동 목도리, 2번에는 고양이 눈이 있다. 24줄은 모든 번호가 같다"""
    h = T * 2
    cv = Cv(T, h)
    cv.rect(0, 0, T, h, PURPLE[0])
    # 칸 사이에 걸친 덤불. 한 번 그려 양쪽으로 나누어야 어느 번호와도 이어진다
    edge = Cv(T * 2, h)
    for k, (a, b, w) in enumerate(((20, 45, 2.2), (28, 46, 1.9))):
        tube(edge, smooth([(a, b, w), (a + 1, 38, w * 0.9), (24, 28, w * 0.8)], 4), STEM, 9210 + k, 0.5)
    foliage(edge, [(20, 33, 6, 7, 0.04), (28, 30, 6, 6, 0.02), (22, 23, 9, 9, -0.02), (27, 12, 9, 8, 0.02), (23, 3, 9, 6, -0.05)], THICK, 9220, ragged=0.5, cell=(2.4, 2.2))
    inner = Cv(T, h)
    for k, (a, b, c, w) in enumerate(((9, 46, 10, 2.5), (16, 47, 13, 2.0))):
        tube(inner, smooth([(a, b, w), (a + 1, 38, w * 0.9), (c, 26, w * 0.8)], 4), STEM, 9230 + k, 0.5)
    # 24줄에 걸친 덤불은 모든 번호가 같은 자리와 씨를 쓴다
    foliage(inner, [(7, 30, 6, 6, 0.02), (14, 34, 6, 7, 0.04), (12, 25, 9, 8, -0.02)], THICK, 9240, ragged=0.5, cell=(2.4, 2.2))
    upper = Cv(T, h)
    foliage(upper, [(6, 5, 8, 6, -0.05), (17, 7, 8, 7, 0.0), (11, 14, 9, 7, 0.04)], HEDGE, 9250 + var * 5, ragged=0.5, cell=(2.4, 2.2))
    cv.paste(inner, 0, 0).paste(upper.im.crop((0, 0, T, 21)), 0, 0)
    cv.paste(edge.im.crop((T, 0, T * 2, h)), 0, 0).paste(edge.im.crop((0, 0, T, h)), 0, 0)
    thorns(cv, (((3, 17, -2, -3), (19, 13, 3, -2), (8, 11, -3, -1)), ((3, 12, -2, -3), (20, 20, 3, -2)), ((3, 19, -2, -2), (20, 9, 2, -3)))[var])
    r = rng(9260, var)
    if var == 0:
        # 두 갈래 빨랫줄 기둥. 소품과 배경의 기둥과 같은 모양이다. 가로대로 막으면 십자가로 보인다
        one = Cv(T, h)
        one.line([(11, 7), (8, 1)], PAPER[2], 2).line([(12, 7), (15, 1)], PAPER[0], 2)
        one.rect(10, 6, 4, 14, PAPER[1]).rect(10, 6, 1, 14, PAPER[3]).rect(13, 6, 1, 14, DIRT[2]).rect(10, 11, 4, 1, DIRT[2])
        over(cv, one, INK, True)
        leaves = Cv(T, h)
        foliage(leaves, [(7, 18, 5, 4, 0.05), (15, 19, 6, 4, 0.02)], HEDGE, 9270, ragged=0.5, cell=(2.4, 2.2))
        cv.paste(leaves.im.crop((0, 0, T, 21)), 0, 0)
        yuzu(cv, 18, 11)
        yuzu(cv, 3, 13)
    if var == 2:
        # 울타리 구멍으로 빛나는 눈 한 쌍
        x, y = mesh(T, h)
        d = np.hypot((x - 11.5) / 7.6, (y - 14) / 5.6) + (fbm(x, y, 2.6, 2.6, 9280, 2) - 0.5) * 0.3
        lay(cv, (d < 0.86).astype(float), [LEAF[0], INK], d < 1)
        cv.poly([(6, 14), (7, 9), (10, 12)], PURPLE[1]).poly([(17, 14), (16, 9), (13, 12)], PURPLE[1]).rect(7, 12, 10, 5, PURPLE[0])
        for a in (6, 13):
            cv.grid(a, 12, [".yyy.", "yykyw", "yykyy", ".yyy."], {"y": FIRE[3], "w": FIRE[4], "k": INK})
        yuzu(cv, 18, 18)
    # 빨랫줄. 양 끝 높이가 모두 같다
    for i in range(T):
        b = 5 + (4 < i < 19)
        cv.px(i, b, IVORY[3]).px(i, b + 1, PURPLE[1])
    if var == 1:
        one = Cv(T, h)
        for k, (c0, c1, c2) in enumerate((YEARS[0], YEARS[1], YEARS[2], YEARS[3], YEARS[5], YEARS[4])):
            b = 5 + k * 3 - (k > 4)
            if b + 3 <= 21:
                one.rect(7, b, 11, 3, c1).rect(7, b, 2, 3, c2).rect(15, b, 3, 3, c0)
                one.dots([(a, b + 1 + (a // 2) % 2) for a in range(9, 15, 2)], c0)
        for a in range(7, 18, 2):
            one.rect(a, 20, 1, 2, IVORY[2])
        over(cv, one, INK, True)
        for a in (8, 15):
            put(cv, Cv(2, 4).rect(0, 0, 2, 4, PAPER[2]).rect(1, 0, 1, 4, PAPER[0]), a, 3)
    elif var == 2:
        put(cv, Cv(2, 4).rect(0, 0, 2, 4, PAPER[2]).rect(1, 0, 1, 4, PAPER[0]), 17, 4)
    # 아래 칸의 볼거리
    if var == 0:
        yuzu(cv, 13, 29, True)
    elif var == 1:
        yarn(cv, 7, 42, 4.2, CORAL, 9290, 2.2)
        string(cv, [(10, 45), (14, 44), (18, 46), (21, 45)], RED[3])
    else:
        yuzu(cv, 6, 30, True)
        yuzu(cv, 16, 42)
    foot = np.interp(np.arange(T), np.linspace(0, T, 7), [45] + [int(v) for v in r.integers(44, 47, 5)] + [45])
    for i in range(T):
        b = int(round(foot[i])) + (i * 7 + var) % 3 % 2
        if alpha(cv)[b, i] and not (var == 1 and i < 12) and not (var == 2 and 14 < i < 21):
            cv.px(i, b - 1, LEAF[2])
            cv.rect(i, b, 1, h - b, LEAF[3])
        cv.px(i, 47, (LAWN, FRESH, DULL, LAWN)[(i * 5 + var) % 7 % 4])
        cv.px(i, 46, (LAWN, LEAF[3], DULL)[(i * 5 + var) % 3])
    face, base = Cv(T, T), Cv(T, T)
    face.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    base.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return face, base


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def balls() -> Cv:
    """커다란 털실 뭉치 셋. 실 끝이 앞으로 풀려 나왔다"""
    cv = Cv(42, 36)
    yarn(cv, 21, 11.5, 9.6, CREAM, 9301)
    yarn(cv, 30.5, 23.5, 9.6, SKY, 9302)
    yarn(cv, 12, 22.5, 11, CORAL, 9303)
    one = Cv(42, 36)
    string(one, [(14, 33), (20, 34), (25, 32), (31, 34), (39, 33)], RED[3])
    over(cv, one, INK, True)
    return ink(cv)


def line_prop() -> Cv:
    """양말이 널린 빨랫줄. 넷째 양말만 짝이 없다"""
    cv = Cv(52, 46)
    for a in (4, 46):
        one = Cv(52, 46)
        one.rect(a, 5, 3, 38, PAPER[0]).rect(a, 5, 1, 38, PAPER[3]).rect(a + 2, 5, 1, 38, DIRT[2])
        for b in (15, 26, 36):
            one.rect(a, b, 3, 1, DIRT[1])
        one.line([(a, 6), (a - 2, 2)], PAPER[2], 2).line([(a + 2, 6), (a + 4, 2)], PAPER[0], 2)
        one.rect(a - 2, 42, 7, 2, LEAF[3]).rect(a - 3, 43, 9, 1, LEAF[2])
        over(cv, one, INK, True)
    rope = Cv(52, 46)
    string(rope, [(5, 6), (15, 10), (26, 11), (37, 10), (47, 6)], IVORY[3], IVORY[0])
    over(cv, rope)
    red, cream, sky, mint = (RED[2], RED[1]), (IVORY[3], IVORY[1]), (BLUE[3], BLUE[2]), (TEAL[2], TEAL[1])
    honey, lilac = (BRASS[3], BRASS[1]), (PURPLE[3], PURPLE[2])
    for a, b, q in ((8, 11, (red, cream, red)), (18, 12, (red, cream, red)), (28, 12, (sky, honey, sky)), (37, 11, (lilac, mint, cream))):
        put(cv, sock(*q), a, b)
        put(cv, Cv(2, 4).rect(0, 0, 2, 4, PAPER[3]).rect(1, 0, 1, 4, PAPER[0]), a + 5, b - 2)
    # 아래에 받쳐 둔 빨래 바구니
    one = Cv(52, 46)
    x, y = mesh(52, 46)
    m = (y > 34) & (y < 43) & (np.abs(x - 26) < 12 - (y - 34) * 0.25)
    lay(one, np.where((x // 2 + y // 2) % 2 == 0, 3, 2) - (x > 32), WICKER, m)
    one.rect(14, 34, 25, 2, WICKER[4]).rect(14, 36, 25, 1, WICKER[1])
    dome(one, 21, 33, 6, 4, CREAM)
    dome(one, 30, 33, 6, 3.4, LILAC)
    one.rect(14, 35, 25, 1, WICKER[4]).rect(14, 36, 25, 1, WICKER[1])
    over(cv, one, INK, True)
    return ink(cv)


def basket() -> Cv:
    """뜨개바늘이 꽂힌 바구니. 뜨다 만 목도리가 테두리로 넘어온다"""
    cv = Cv(36, 40)
    needle(cv, (16, 20), (9, 4), 2, 2.2)
    needle(cv, (18, 20), (28, 5), 2, 2.2)
    yarn(cv, 24, 17, 6.4, SKY, 9311, 2.6)
    yarn(cv, 11.5, 17.5, 6.2, HONEY, 9312, 2.6)
    yarn(cv, 18, 14.5, 6.0, CORAL, 9313, 2.6)
    one = Cv(36, 40)
    x, y = mesh(36, 40)
    m = (y >= 21) & (y < 38) & (np.abs(x - 17.5) < 14.4 - np.clip((y - 21) / 17, 0, 1) ** 1.6 * 3.6)
    weave = ((x + (y // 3 % 2) * 3) // 3 % 2 == 0)
    lev = 2.7 - (x - 17.5) / 14 * 1.0 + weave * 0.7 - (y % 3 == 0) * 1.3
    lay(one, np.clip(np.floor(lev), 0, 4), WICKER, m)
    lay(one, np.clip(np.floor(3.6 - (x - 17.5) / 12 + (x // 3 % 2) * 0.8 - (y == 23)), 1, 4), WICKER, (y >= 20) & (y <= 23) & (np.abs(x - 17.5) < 15.6))
    over(cv, one, INK, True)
    scarf(cv, [(25, 19, 4), (26, 26, 4), (25, 33, 4.2)], 4, 2)
    for a in (22, 24, 26, 28):
        cv.rect(a, 37, 1, 2, IVORY[2])
    return ink(cv)


ONION = [LACQ[1], LACQ[3], FOX[1], FOX[2], FOX[3]]
PALE = [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE]


def jar_prop() -> Cv:
    """양파를 담은 항아리와 소쿠리"""
    w, h = 48, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    onion(cv, 20.5, 12, 5.4, ONION, 4)
    onion(cv, 10, 12, 5.4, [PURPLE[1], ROSE[0], ROSE[1], PURPLE[3], PURPLE[4]], 4)
    one = Cv(w, h)
    # 배가 부른 옹기. 유약이 번들거린다
    half = np.interp(y, [15, 19, 26, 33, 43], [9.5, 11.8, 13.6, 12.6, 8.4])
    u = (x - 15) / half
    lay(one, np.clip(np.floor(3.5 - u * 2.1 - (y > 37) * 0.7 - (y < 19) * 0.6), 0, 5), [HAIR[0], ROCK[0], LACQ[0], DIRT[0], DIRT[1], DIRT[2]], (np.abs(u) <= 1) & (y >= 15) & (y <= 43))
    # 손가락으로 그은 물결무늬
    for i in range(5, 24):
        one.px(i, 27 + round(math.sin(i * 1.1) * 1.4), DIRT[3] if i < 17 else DIRT[1])
    one.rect(4, 14, 22, 3, DIRT[2]).rect(5, 14, 14, 1, DIRT[4]).rect(4, 16, 22, 1, DIRT[0])
    one.rect(6, 20, 2, 5, IVORY[2]).rect(7, 19, 2, 2, IVORY[3])
    over(cv, one, INK, True)
    # 소쿠리
    onion(cv, 36, 26, 5.6, ONION, 5)
    onion(cv, 30, 32, 5.4, PALE)
    onion(cv, 40, 32.5, 5.4, ONION)
    one = Cv(w, h)
    m = (y >= 34) & (y <= 43) & (np.abs(x - 35) < 11 - np.clip(y - 35, 0, 9) ** 1.5 * 0.20)
    lay(one, np.clip(3.0 - (x - 35) / 9 + ((x + y) % 4 < 2) * 0.9 - ((x - y) % 4 == 0) * 0.9, 0, 4), WICKER, m)
    lay(one, np.clip(np.floor(4.2 - (x - 35) / 9), 2, 4), WICKER, (y >= 34) & (y <= 35) & (np.abs(x - 35) < 11.6))
    over(cv, one, INK, True)
    return ink(cv)


def granny(cv: Cv, m: np.ndarray, sx: np.ndarray, sy: np.ndarray, size: float, seed: int) -> None:
    """조각조각 이어 뜬 무릎 덮개. 칸마다 빛깔이 다르고 가운데가 밝다"""
    i, j = np.floor(sx / size).astype(int), np.floor(sy / size).astype(int)
    fx, fy = np.abs(sx / size - i - 0.5), np.abs(sy / size - j - 0.5)
    d = np.maximum(fx, fy)
    pick = (i * 5 + j * 3 + seed) % len(YEARS)
    lay(cv, pick * 3 + np.where(d < 0.14, 2, np.where(d < 0.29, 0, 1)), [c for b in YEARS for c in b], m)
    lay(cv, sx * 0, [IVORY[3]], m & (d > 0.5 - 0.72 / size))


def chair() -> Cv:
    """흔들의자와 무릎 덮개"""
    cv = Cv(42, 48)
    wd = [LACQ[0], LACQ[1], LACQ[3], LACQ[4], FOX[2]]
    def bar(pts: Sequence[tuple[float, float]], w: float, k: int) -> None:
        one = Cv(42, 48)
        tube(one, smooth([(a, b, w) for a, b in pts], 6), wd, 9400 + k, 0.15)
        over(cv, one, INK, True)
    # 먼 쪽의 활다리와 다리
    bar([(9, 43), (21, 44.5), (33, 42), (39, 38)], 1.2, 0)
    bar([(13, 32), (12.5, 42)], 1.3, 1)
    # 등받이
    x, y = mesh(42, 48)
    one = Cv(42, 48)
    back = alpha(Cv(42, 48).poly([(26, 6), (37, 7), (31, 31), (20, 30)], INK))
    lay(one, 2.4 + ((x + y // 2 * 2) // 2 % 2) * 1.1 - (x - 26 + (y - 6) * 0.25) / 9 - (y % 4 == 0) * 0.9, WICKER, back)
    over(cv, one, INK, True)
    bar([(31, 31), (34, 18), (37.5, 6)], 1.4, 2)
    bar([(20, 31), (23, 18), (26, 5)], 1.4, 3)
    bar([(24.5, 5.5), (31, 3.4), (38.5, 6)], 2.1, 8)
    # 앉는 자리
    one = Cv(42, 48)
    one.poly([(5, 30), (22, 29), (33, 31), (30, 35), (7, 35)], wd[2]).line([(5, 30), (22, 29), (33, 31)], wd[4]).line([(7, 35), (30, 35)], wd[1])
    over(cv, one, INK, True)
    bar([(7, 33), (6, 43)], 1.6, 9)
    bar([(28, 34), (31, 43)], 1.6, 10)
    bar([(2, 38), (8, 43.6), (19, 45), (31, 43.6), (39.5, 39)], 1.5, 11)
    # 팔걸이
    bar([(6, 31), (6.5, 20)], 1.3, 12)
    bar([(4, 19), (14, 18.5), (22, 18)], 1.6, 13)
    # 자리에서 흘러내린 무릎 덮개. 팔걸이와 사이가 떠야 테두리끼리 붙어 검게 뭉치지 않는다
    one = Cv(42, 48)
    lap = Cv(42, 48).poly([(10, 28), (20, 27), (27, 30), (25, 33), (26, 40), (17, 41), (9, 40), (10, 33)], INK)
    m = alpha(lap)
    granny(one, m, x + np.where(y < 32, (y - 32) * 0.3, 0) + 40, y + 41, 5.2, 1)
    lay(one, x * 0, [IVORY[1]], m & ~np.roll(m, -1, 1))
    for a in range(9, 26, 2):
        one.rect(a, 40, 1, 2, IVORY[2])
    over(cv, one, INK, True)
    return ink(cv)


def lamp(k: int) -> Cv:
    """등불을 넣은 털실 뭉치. 실 사이로 빛이 샌다"""
    cv = Cv(26, 44)
    x, y = mesh(26, 44)
    one = Cv(26, 44)
    tube(one, [(12.5, 24, 1.8), (12.5, 40, 2.2)], [LACQ[0], LACQ[1], LACQ[3], LACQ[4], FOX[2]], 9501, 0.3)
    one.rect(7, 39, 12, 3, LACQ[3]).rect(7, 39, 12, 1, FOX[2]).rect(7, 41, 12, 1, LACQ[1])
    over(cv, one, INK, True)
    # 뭉치를 받친 갈래 가지
    for way in (-1, 1):
        one = Cv(26, 44)
        one.line([(12.5, 29), (12.5 + way * 6, 25), (12.5 + way * 8, 19)], LACQ[4], 2)
        over(cv, one, INK, True)
    hot = [FIRE[1], FIRE[2], FIRE[3], FIRE[4], WHITE] if k else [FIRE[1], FOX[2], FIRE[2], FIRE[3], FIRE[4]]
    one = Cv(26, 44)
    r, cx, cy = 10, 12.5, 14
    nx, ny = (x - cx) / r, (y - cy) / r
    d = np.hypot(nx, ny)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    g, lev, done = rng(9502), nz * 4.9 - ny * 0.2, np.zeros(x.shape, bool)
    for j, wide in enumerate((0.44, 0.56, 9)):
        a = 0.5 + j * 1.05 + g.uniform(-0.15, 0.15)
        s = np.arcsin(np.clip(nx * math.cos(a) + ny * math.sin(a), -1, 1))
        band = (np.abs(s) < wide) & ~done
        lev = lev - np.where(band & (((s * r / 3 + 40) % 1 < 0.36) | (np.abs(s) > wide - 0.1)), 1.7, 0)
        done |= band
    lay(one, np.clip(np.floor(lev), 0, 4), hot, d <= 1)
    over(cv, one, LACQ[0], True)
    # 풀린 실 끝과 매듭
    one = Cv(26, 44)
    string(one, [(20, 20), (22, 26), (20, 31), (22, 35)], FIRE[3] if k else FOX[2])
    over(cv, one)
    put(cv, Cv(5, 3).grid(0, 0, ["rr.rr", ".rhr.", "rr.rr"], {"r": RED[2], "h": RED[3]}), 10, 3)
    ink(cv)
    return cv.dots([(1, 6), (24, 9), (3, 24)] if k else [(23, 4), (1, 17)], FIRE[3])


SEAT = (160, 146)


def seat() -> Cv:
    """산더미 같은 털실 위의 커다란 방석. 목도리가 강물처럼 흘러내리고, 오른쪽 꼭대기에 빈 방석이 하나 더 있다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 뒤에 쌓인 뭉치부터
    for k, (a, b, r, c, dim) in enumerate((
            (30, 60, 17, LILAC, -0.10), (64, 52, 16, HONEY, -0.10), (90, 46, 17, SKY, -0.10), (146, 82, 12, CREAM, -0.10), (14, 84, 13, SKY, -0.08),(112, 58, 18, HONEY, -0.08), (134, 58, 16, CORAL, -0.04),
            (38, 48, 15, CORAL, 0.0), (84, 62, 20, LILAC, -0.06), (20, 104, 17, CREAM, 0.0), (52, 74, 19, SKY, -0.02), (140, 104, 18, SKY, 0.0), (116, 84, 17, CREAM, -0.02))):
        yarn(cv, a, b, r, c, 9600 + k, 3.6, bias=dim)
    # 꼭대기에 꽂아 둔 바늘
    needle(cv, (58, 34), (36, 6), 3, 3.4)
    needle(cv, (66, 34), (84, 5), 3, 3.4)
    # 목도리의 강. 꼭대기 뭉치 밑에서 나와 양옆으로 흐른다
    for pts, first in (([(76, 40, 7), (92, 56, 8), (116, 64, 8.5), (134, 80, 9), (128, 98, 9), (146, 112, 9.5), (142, 128, 9.5), (142, 146, 9.5)], 6),
                       ([(56, 40, 7), (48, 58, 8), (28, 72, 8.5), (30, 92, 9), (14, 108, 9.5), (18, 128, 9.5), (18, 146, 9.5)], 0)):
        one = Cv(w, h)
        scarf(one, pts, 9, first, None, fold=0.3)
        # 끝을 곧게 자르고 술을 단다. 둥글게 끝나면 실뭉치로 보인다
        one.rect(0, 138, w, h - 138, None)
        x0 = pts[-1][0]
        for a in range(x0 - 9, x0 + 9):
            one.rect(a, 138, 1, 5 + (a // 3) % 2, IVORY[(3, 2, 0)[(a - x0) % 3]])
        over(cv, one, INK, True)
    yarn(cv, 64, 30, 18, CREAM, 9604, 3.6)
    # 임자를 기다리는 빈 방석
    cushion(cv, 128, 34, 25, 9, [FOX[1], FOX[2], BRASS[2], BRASS[3], FIRE[4]], [RED[0], RED[1], RED[2], RED[3]], paw=True)
    for k, (a, b, r, c) in enumerate(((44, 116, 17, CORAL), (116, 116, 17, LILAC), (80, 116, 19, CREAM))):
        yarn(cv, a, b, r, c, 9640 + k, 3.6)
    cushion(cv, 80, 92, 50, 15, [PURPLE[1], ROSE[0], ROSE[1], ROSE[2], GLOW], [BRASS[0], BRASS[1], BRASS[2], BRASS[3]])
    for k, (a, b, r, c) in enumerate(((58, 132, 11, SKY), (100, 133, 10, CORAL), (80, 135, 8.5, HONEY), (36, 135, 8, MINT), (122, 136, 7, CREAM))):
        yarn(cv, a, b, r, c, 9650 + k, 3)
    one = Cv(w, h)
    string(one, [(66, 141), (72, 143), (86, 142), (92, 143), (108, 142), (114, 143)], RED[3])
    over(cv, one, INK, True)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"balls": balls(), "line": line_prop(), "basket": basket(), "jar": jar_prop(), "chair": chair(), "seat": seat()} | {f"lamp{k}": lamp(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
SUN = (151, 72)
# 넓은 화면은 배경을 뒤집어 잇댄다. 달이 끝에 가까우면 둘로 보인다
MOON = (408, 26, 17)


def sky(cv: Cv) -> None:
    """해 질 녘 하늘. 위는 연보라, 아래로 산호빛과 살구빛이 번지고 해는 왼쪽 언덕 뒤로 넘어간다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 46, 4.5, 9001, 3) - 0.5
    sun = np.clip(1 - np.hypot((x - SUN[0]) / 190, (y - SUN[1]) / 78), 0, 1)
    lev = y / 27 + sun * 1.6 + n * 1.3 - np.clip((x - 330) / 150, 0, 1) * 0.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 3), [PURPLE[3], ROSE[2], ROSE[2], FOX[3], GLOW])
    # 연보라와 산호빛 사이에 긴 구름 조각
    streak = fbm(x, y, 62, 3.2, 9002, 3)
    lay(cv, x * 0, [PURPLE[4]], (clean((streak > 0.68).astype(float), 3) > 0) & (y > 6) & (y < 62))
    lay(cv, y * 0, [PURPLE[3]], y < 3)


def moon(cv: Cv) -> None:
    """희미한 낮달. 방아 찧는 토끼의 얼룩이 비친다"""
    x, y = mesh(BW, BH)
    a, b, r = MOON
    d = np.hypot(x - a, y - b)
    # 낮달이라 하늘빛이 비친다. 그늘진 아래쪽은 노을에 녹는다
    lev = (x - a + y - b) / r * 0.9 + (fbm(x, y, 7, 5, 9003, 2) - 0.5) * 1.2
    lay(cv, clean((lev > 0.75).astype(float), 2), [GLOW, PURPLE[4]], d < r)
    lay(cv, x * 0, [IVORY[3]], (d < r) & (d >= r - 1.4) & (lev < 0.2))
    # 얼룩은 절구 찧는 토끼로도 보이는 만큼만 흐릿하게
    cv.grid(a - 9, b - 9, [
        ".....ss.ss........", ".....ss.ss........", ".....sssss........", "....ssssss....ss..", "....ssssssss.sss..", ".....sssssssss....", "...sssssss..ss....", "..ssssssss..ss....",
        "..ssssssss.sssss..", "..sssssss..sssss..", "...ssssss..sssss..", ".....sss....sss..."], {"s": PURPLE[4]})


def clouds(cv: Cv) -> None:
    """양털처럼 뭉친 구름. 해를 향한 아랫배가 살구빛이다"""
    for k, (a, b, s) in enumerate(((60, 26, 1.0), (334, 20, 0.8), (2, 60, 0.8), (478, 60, 0.8))):
        one = Cv(BW, BH)
        g = rng(9010, k)
        for j in range(7):
            u = (j - 3) / 3
            q = (9 - abs(u) * 5) * s
            dome(one, a + u * 25 * s + g.uniform(-2, 2), b - q * 0.5 + g.uniform(-1, 1), q * 1.35, q, [PURPLE[3], PURPLE[4], GLOW, IVORY[3], WHITE])
        m = alpha(one)
        lay(one, mesh(BW, BH)[0] * 0, [FOX[3] if k in (0, 2) else ROSE[2]], m & ~np.roll(m, -2, 0))
        cv.paste(one, 0, 0)


def hills(cv: Cv) -> None:
    """노을 진 언덕 세 겹. 앞 언덕의 밭고랑은 뜨개코의 줄처럼 굽는다"""
    x, y = mesh(BW, BH)
    d = np.hypot(x - SUN[0], y - SUN[1])
    lay(cv, np.floor((d - 12) / 3), [FIRE[4], BRASS[3], GLOW], d < 19)
    for k, (base, amp, wave, ph, cols) in enumerate((
            (78, 9, 47, 0.6, (PURPLE[2], ROSE[1], PURPLE[3])), (88, 9, 33, 2.4, (PURPLE[1], PURPLE[2], ROSE[1])))):
        line = base - amp * np.sin(x / wave + ph) - amp * 0.5 * np.sin(x / wave * 2.3 + ph * 2) - np.clip((np.abs(x - 240) - 130) / 110, 0, 1) * 8
        n = fbm(x, y, 16, 4, 9020 + k, 3)
        lit = np.clip(1 - np.abs(x - SUN[0]) / 200, 0, 1)
        lev = np.where(y - line < 2, 2, 1) - (n + (y - line) / 60 > 0.62 + lit * 0.25)
        lay(cv, clean(np.clip(lev, 0, 2).astype(float), 3), list(cols), (y >= np.round(line)) & (y < SEAM + 8))
    line = 97 - 6 * np.sin(x / 40 + 1.1) - np.clip((np.abs(x - 240) - 100) / 140, 0, 1) * 7
    rows = np.sin((y - line) * 1.5 + np.sin(x / 13) * 0.9)
    lev = 1.0 + (rows > 0.45) - (rows < -0.6) + (np.abs(x - SUN[0]) < 90) * 0.4
    lay(cv, clean(np.where(y - line < 1.2, 3, np.clip(np.floor(lev), 0, 2)), 2), [LEAF[2], GRASS[3], GRASS[4], GRASS[5]], (y >= line) & (y < SEAM + 8))


THATCH = [PURPLE[1], DIRT[1], DIRT[2], DIRT[4], PAPER[2], FOX[3]]


def house(cv: Cv, cx: float, foot: float, half: float, seed: int, door: int = 0) -> None:
    """초가. 둥근 이엉에 새끼 그물을 치고 한지 문에 불이 켜졌다. half는 지붕의 반너비"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    eave, ridge = foot - 25, foot - 25 - half * 0.52
    wall = round(half * 0.80)
    a0 = round(cx - wall)
    # 흙벽과 기둥, 댓돌
    n = fbm(x, y, 5, 3, seed, 2) - 0.5
    lay(one, np.clip(np.floor(2.6 - (x - cx) / wall * 0.8 - (y < eave + 6) * 1.2 + n), 0, 3), [ROSE[0], DIRT[2], PAPER[1], PAPER[2]], (np.abs(x - cx) <= wall) & (y >= eave - 4) & (y < foot - 3))
    one.rect(a0 - 2, round(foot) - 3, wall * 2 + 5, 4, ROCK[3]).rect(a0 - 2, round(foot) - 3, wall * 2 + 5, 1, ROCK[5])
    for t in (0, 0.33, 0.66, 1):
        a = round(a0 + (wall * 2 - 2) * t)
        one.rect(a, round(eave) - 2, 3, 24, LACQ[1]).rect(a, round(eave) - 2, 1, 24, LACQ[3])
    for k, t in enumerate((0.165, 0.495, 0.83)):
        a, w = round(a0 + (wall * 2) * t) - 7, 15
        top = round(eave) + 3
        if k == door:
            one.rect(a, top, w, 19, LACQ[0]).rect(a + 1, top + 1, w - 2, 17, FIRE[3])
            lay(one, x * 0, [FIRE[4]], (np.hypot(x - a - 7, (y - top - 10)) < 6))
            one.rect(a + 7, top + 1, 1, 17, LACQ[2])
            for b in range(top + 4, top + 17, 4):
                one.rect(a + 1, b, w - 2, 1, LACQ[2])
            for i in (a + 3, a + 11):
                one.rect(i, top + 1, 1, 17, LACQ[2])
        else:
            one.rect(a + 1, top + 3, w - 2, 9, LACQ[0]).rect(a + 2, top + 4, w - 4, 7, FIRE[3])
            for i in range(a + 4, a + w - 3, 3):
                one.rect(i, top + 4, 1, 7, LACQ[2])
            one.rect(a + 2, top + 7, w - 4, 1, LACQ[2])
    over(cv, one, INK, True)
    # 이엉
    one = Cv(BW, BH)
    u = (x - cx) / half
    top = ridge + (eave - ridge) * np.abs(u) ** 2.3
    low = eave + 5 - 3 * u * u + (x.astype(int) * 7 % 5 % 2)
    m = (np.abs(u) < 1.02) & (y >= top) & (y <= low)
    n = fbm(x - u * (y - ridge) * 0.5, y, 1.8, 9, seed + 1, 2) - 0.5
    layer = (y - top + n * 3) % 9 < 1.4
    lev = 3.7 - u * 1.2 - (y - top) / (eave - ridge + 6) * 1.1 + n * 1.7 - layer * 0.9 + (y - top < 2) * 1.0
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 1), THATCH, m)
    for k in range(-4, 5):
        a = cx + k * half * 0.21
        net = (np.abs(x - a - (a - cx) * (y - ridge) / 90) < 0.6) & m & (y < low - 3)
        lay(one, x * 0, [DIRT[1]], net)
    over(cv, one, INK, True)
    # 용마름
    one = Cv(BW, BH)
    tube(one, smooth([(cx - half * 0.36, ridge + 1.5, 2.2), (cx, ridge - 1.2, 2.8), (cx + half * 0.36, ridge + 1.5, 2.2)], 6), THATCH[1:], seed + 2, 0.8)
    over(cv, one, INK, True)


# 달을 올려다보는 고양이의 그림자. r은 달빛과 노을이 앉은 가장자리
CATS = (["......#..#..", "......####..", "......#####.", ".....r#####.", "......####..", ".....r###...", "....r#####..", "...r######..", "...#######..", "..r#######..", "..########..", "..########..", "r.########..", "##.######...", ".###........"],
        [".#....#.", ".##..##.", ".######.", "r######.", "r######.", ".#####..", "..####..", ".r#####.", "r######.", "r#######", "########", "########", ".######.", "......##", ".....##."],
        [".............", ".........#.#.", ".........####", "...rrr...####", "..#######.###", ".r##########.", ".##########..", ".##########..", "##.#...#.#..."])


def cat(cv: Cv, k: int, x: int, foot: int, flip: bool = False) -> None:
    rows = CATS[k]
    one = Cv(max(map(len, rows)), len(rows)).grid(0, 0, rows, {"#": PURPLE[0], "r": ROSE[2]})
    put(cv, one.flip() if flip else one, x, foot - len(rows) + (2 if k < 2 else 1), PURPLE[1])


# 양 구름의 색. 하늘과 가까운 셋만 쓴다
WOOL = [PURPLE[3], PURPLE[4], GLOW]
# 언덕 너머로 멀어진 목도리의 빛깔. 노을에 바랜다
FADED = [(ROSE[2],) * 3, (PURPLE[4],) * 3, (PURPLE[3],) * 3]


def sheep_cloud(cv: Cv) -> None:
    """웅크려 조는 양처럼 뭉친 노을 구름. 윤곽선이 없고, 얼굴은 감은 눈 한 줄뿐이다"""
    one = Cv(BW, BH)
    # 꼬리, 등, 배. 뒤에서 앞으로 겹친다
    billow(one, [(294, 45, 6), (270, 36, 15), (250, 30, 17), (230, 30, 15), (280, 48, 12), (261, 48, 16), (238, 48, 16), (218, 47, 13)], WOOL, 9701, -0.05, 0.9, 60)
    # 숙인 얼굴은 구름이 얇아 하늘빛이 비친다
    x, y = mesh(BW, BH)
    u, v = (x - 194) * 0.82 - (y - 41) * 0.57, (x - 194) * 0.57 + (y - 41) * 0.82
    lay(one, x * 0, [PURPLE[3]], np.hypot(u / 14, v / 9) < 1)
    one.line([(188, 42), (190, 44), (193, 44), (195, 42)], PURPLE[2])
    # 앞머리와 뺨에 말린 뿔. 앞머리 끝에 빨랫줄이 묶인다
    billow(one, [(187, 32, 7), (209, 28, 8), (198, 26, 9)], WOOL, 9702, 0.0, 0.9)
    billow(one, [(212, 39, 10)], WOOL, 9703, 0.06)
    curl = [(212 + math.cos(a) * r, 39 + math.sin(a) * r) for a, r in ((-2.6 + i * 0.35, 7.5 - i * 0.42) for i in range(17))]
    one.line([(round(a), round(b)) for a, b in curl], PURPLE[3], 2)
    # 해를 향한 아랫배의 살구빛과 옆으로 풀린 자락
    m = alpha(one)
    lay(one, x * 0, [FOX[3]], m & ~np.roll(m, -2, 0) & (y > 40))
    cv.paste(one, 0, 0)
    for a, b, w in ((174, 60, 34), (216, 62, 52), (284, 59, 30)):
        cv.rect(a, b, w, 1, PURPLE[4]).rect(a + 5, b + 1, w - 12, 1, FOX[3])


def far_scarf(cv: Cv) -> None:
    """앞 언덕을 넘어 먼 언덕을 굽이굽이 올라 구름 밑에 닿는 목도리"""
    scarf(cv, [(228, 56, 2.4), (225, 64, 2.2), (230, 71, 2.0), (240, 76, 2.0), (244, 82, 2.0), (237, 88, 2.2), (228, 91, 2.4), (222, 97, 2.6)], 4, 0, None, FADED)


def rope(cv: Cv, pts: Sequence[tuple[float, float]], c: str = IVORY[3]) -> list[tuple[int, int]]:
    """하늘을 가로지르는 줄. 밝은 하늘에서도 보이게 아래에 짙은 선을 붙인다"""
    line = [(round(a), round(b)) for a, b, _ in smooth([(a, b, 0) for a, b in pts], 14)]
    cv.line([(a, b + 1) for a, b in line], PURPLE[1]).line(line, c)
    return line


def sag(a: tuple[float, float], b: tuple[float, float], drop: float) -> list[tuple[float, float]]:
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + drop * 4 * t * (1 - t)) for t in (0, 0.25, 0.5, 0.75, 1)]


def hang(cv: Cv, line: Sequence[tuple[int, int]], x: int, one: Cv) -> None:
    """줄에 집게로 건 빨래. x는 가운데"""
    b = min(line, key=lambda p: abs(p[0] - x))[1]
    put(cv, one, x - one.w // 2, b + 1)
    cv.rect(x - 1, b - 1, 2, 4, PAPER[3]).rect(x + 1, b - 1, 1, 4, DIRT[2])


def shawl(w: int, h: int, first: int, step: int = 4) -> Cv:
    """널어 말리는 줄무늬 목도리"""
    one = Cv(w, h + 2)
    for j in range(h):
        dark, body, lit = YEARS[(j // step * 5 + first) % 12]
        one.rect(0, j, w, 1, body).px(0, j, lit).rect(w - 2, j, 2, 1, dark)
    for i in range(0, w, 2):
        one.rect(i, h, 1, 2, IVORY[2])
    return one


def hedge(cv: Cv) -> None:
    """마당을 두른 탱자나무 울타리"""
    for k, (a, b, step) in enumerate(((-6, 176, 13), (300, 494, 13))):
        g = rng(9760, k)
        blobs = [(q + g.uniform(-3, 3), 103 + g.uniform(-2, 2), g.uniform(10, 13), g.uniform(7, 10), 0) for q in range(a, b, step)]
        foliage(cv, blobs, HEDGE, 9761 + k, ragged=0.45, cell=(2.4, 2.2))
        for q in range(a + 14, b - 28, 22):
            yuzu(cv, q + int(g.integers(-5, 6)), 99 + int(g.integers(-3, 6)))


def ground(cv: Cv) -> None:
    """고른 잔디 마당. 가운데는 밝기가 같은 두 빛깔만 쓰고, 양옆은 푸른 그늘에 잠긴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    seam = SEAM + 4 + np.round(fbm(x, x * 0, 6, 9, 9070, 2) * 3)
    where = y >= seam
    side = np.clip(np.hypot((x - 240) / 262, (y - 176) / 92), 0, 1.4)
    n = fbm(u, v, 22, 5, 9071, 3) - 0.5
    lev = clean(np.clip(np.floor(3.3 + n * (0.3 + side * 1.8) - np.clip(side - 0.72, 0, 1) * 5.2), 0, 2), 3)
    lay(cv, lev, [LEAF[2], LEAF[3], LAWN], where)
    lit = where & (lev == 2)
    lay(cv, x * 0, [FRESH], lit & (clean((fbm(u, v, 20, 1.9, 9072, 3) + np.clip(side - 0.5, 0, 1) * 0.16 > 0.65).astype(float), 3) > 0))
    # 해가 넘어가는 쪽에서 드는 살구빛. 땅의 위쪽 끝에 길게 눕고 아래로 갈수록 성기다
    streak = fbm(u, v, 30, 1.6, 9073, 3)
    near = np.clip((142 - y) / 34, 0, 1) * np.clip(1.25 - np.abs(x - 200) / 190, 0, 1)
    lay(cv, x * 0, [DIRT[4]], where & (clean((streak < near * 0.62).astype(float), 3) > 0))
    lay(cv, x * 0, [DIRT[5]], where & (clean((streak < near * 0.50).astype(float), 3) > 0))
    # 등불 아래의 빛. 흙빛이 넓으면 풀이 벗겨진 자리로 보여 안쪽에만 조금 둔다
    for a in (79, 401):
        pool = np.hypot((x - a) / 42, (y - 147) / 10) + (fbm(u, v, 14, 1.8, 9075, 3) - 0.5) * 0.9
        lay(cv, clean((pool < 0.42).astype(float), 3), [FRESH, DIRT[5]], where & (clean((pool < 0.95).astype(float), 3) > 0))
    # 뜨개코 모양의 풀잎. 가까울수록 크고, 싸우는 자리에서는 성기다
    g = rng(9074)
    for _ in range(620):
        a, b = int(g.integers(2, BW - 8)), int(g.integers(112, BH - 4))
        mid = 70 < a < 410
        if mid and g.random() < 0.45:
            continue
        c = (FRESH if g.random() < 0.7 else DULL) if mid else (LAWN if g.random() < 0.4 else LEAF[2])
        cv.dots([(a, b), (a + 1, b + 1), (a + 2, b)], c)
        if b > 170:
            cv.dots([(a - 1, b - 1), (a + 3, b - 1)], c)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    moon(cv)
    clouds(cv)
    hills(cv)
    house(cv, 84, 106, 50, 9801, 2)
    house(cv, 372, 106, 56, 9802, 0)
    hedge(cv)
    ground(cv)
    far_scarf(cv)
    # 달까지 올라가는 남은 실 한 가닥과 구름에 맨 빨랫줄. 구름에 가려야 그 위의 흠집으로 보이지 않는다
    string(cv, [(262, 40), (296, 22), (324, 36), (358, 26), (392, 32)], WHITE, PURPLE[1])
    right = rope(cv, sag((286, 40), (346, 58), 5))
    for k, a in enumerate((318, 332)):
        hang(cv, right, a, (sock((PURPLE[3], PURPLE[2]), (IVORY[3], IVORY[1]), (PURPLE[3], PURPLE[2])), shawl(9, 14, 2))[k])
    # 마당 끝에 굴러간 실뭉치
    for k, (a, b, r, c) in enumerate(((306, 108, 7, SKY), (292, 111, 5, CORAL), (276, 111, 4, HONEY), (212, 111, 5, LILAC))):
        cv.oval(a - r, b + r - 3, r * 2 + 3, 5, LEAF[2])
        yarn(cv, a, b, r, c, 9780 + k, 2.4)
    string(cv, [(270, 114), (256, 112), (240, 115), (226, 112), (216, 115)], WHITE, LEAF[2])
    # 집과 구름과 기둥을 잇는 빨랫줄
    left = rope(cv, sag((18, 30), (84, 52), 7))
    hang(cv, left, 38, shawl(12, 22, 0))
    hang(cv, left, 58, sock((RED[2], RED[1]), (IVORY[3], IVORY[1]), (RED[2], RED[1])))
    mid = rope(cv, sag((84, 52), (182, 34), 10))
    for k, a in enumerate((104, 120, 136, 154)):
        hang(cv, mid, a, (sock((BLUE[3], BLUE[2]), (BRASS[3], BRASS[1]), (BLUE[3], BLUE[2])), shawl(9, 16, 3), sock((TEAL[2], TEAL[1]), (IVORY[3], IVORY[1]), (TEAL[2], TEAL[1])), shawl(10, 20, 5))[k])
    sheep_cloud(cv)
    far = rope(cv, sag((404, 60), (466, 34), 7))
    hang(cv, far, 424, sock((FOX[2], FOX[1]), (IVORY[3], IVORY[1]), (FOX[2], FOX[1])))
    hang(cv, far, 444, shawl(12, 20, 9))
    # 지붕 위의 고양이들
    cat(cv, 1, 374, 53)
    cat(cv, 0, 354, 54)
    cat(cv, 2, 392, 61)
    cat(cv, 0, 66, 58)
    # 목도리가 앞 언덕을 넘어와 마당 왼쪽을 강물처럼 지난다. 언덕 마루 위는 잘라 far_scarf에 넘긴다
    near = Cv(BW, BH)
    scarf(near, [(226.5, 90, 2.2), (221, 97, 2.8), (204, 103, 4.4), (174, 109, 6), (146, 114, 5.5), (108, 116, 6), (74, 124, 8), (44, 138, 10), (40, 160, 12), (58, 184, 13), (52, 210, 15), (20, 232, 18), (-10, 246, 20)], 9, -2, fold=0.3)
    cv.paste(near.rect(0, 0, BW, 95, None), 0, 0)
    # 양옆의 기둥
    for a in (16, 464):
        one = Cv(BW, BH)
        one.rect(a - 2, 26, 5, 120, PAPER[1]).rect(a - 2, 26, 1, 120, PAPER[3]).rect(a + 1, 26, 2, 120, DIRT[2])
        for b in (50, 78, 108, 134):
            one.rect(a - 3, b, 7, 2, DIRT[2]).rect(a - 3, b, 4, 1, PAPER[3])
        one.line([(a, 28), (a - 5, 17)], PAPER[1], 3).line([(a, 28), (a + 5, 17)], DIRT[2], 3)
        over(cv, one, INK, True)
    for one, px, py in ((lamp(1), 66, 106), (chair(), 2, 118), (lamp(1), 388, 106), (basket(), 442, 124), (jar_prop(), 422, 162), (balls(), 2, 186)):
        cv.oval(px, py + one.h - 5, one.w, 7, LEAF[1])
        paste_in(cv, one, px, py)
    yarn(cv, 474, 236, 27, CORAL, 9790, 4.4)
    yarn(cv, 434, 240, 17, CREAM, 9791, 4)
    yarn(cv, 4, 238, 20, HONEY, 9792, 4)
    lay(cv, mesh(BW, BH)[0] * 0, [PURPLE[3]], mesh(BW, BH)[1] < 2)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
# 몹 화가의 그림이 아직 없으면 다른 사냥터의 것을 세워 본다
CREW = ID if (OUT / f"mobs_{ID}.png").exists() else "testroom"
LORD = "yarnsheep" if (OUT / "boss_yarnsheep.png").exists() and (SHEETS / "boss_yarnsheep.json").exists() else "mammoth"


def mob(k: int, col: int = 0) -> Image.Image:
    rows = (OUT / f"mobs_{CREW}.png", (0, 1, 2, 5, 3, 6, 4) if CREW == ID else (0, 1, 2, 3))
    return cell(rows[0].name, col, rows[1][k % len(rows[1])], 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / f"boss_{LORD}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{LORD}.png", 0, row, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9900)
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
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("lamp0", 5, 2), ("lamp1", 15, 5), ("balls", 3, 7), ("basket", 5, 4), ("chair", 15, 8), ("line", 4, 5), ("jar", 7, 3), ("balls", 16, 6),
        ("line", 12, 9), ("jar", 13, 10), ("chair", 5, 9), ("lamp0", 3, 8), ("lamp1", 11, 10), ("basket", 7, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 9), (12, 8), (4, 7)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 340, 200))
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((262, 150), (254, 196), (268, 230)))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"balls": (42, 36), "line": (52, 46), "basket": (36, 40), "jar": (48, 46), "chair": (42, 48), "lamp0": (26, 44), "lamp1": (26, 44), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(9950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[:len(ims) // 2], ims[len(ims) // 2:]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=LAWN)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out, ["map", "map_seat", "tiles", "battle", "battle_king", "props"])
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
