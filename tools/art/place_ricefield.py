"""참새 떼 논(ricefield)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_ricefield.py [미리보기 폴더]
- 출력: public/assets/의 tiles_ricefield·props_ricefield(png, json)와 bg_ricefield.png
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

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from region_goblin import shade_oval
from world import (BH, BW, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, pebble, rim,
                   rng, spots, tube)

DIRT, PAPER, BRASS, ROCK, HAIR = PAL["dirt"], PAL["paper"], PAL["brass"], PAL["rock"], PAL["hair"]
GRASS, LEAF, NIGHT, STEEL, IVORY = PAL["grass"], PAL["leaf"], PAL["night"], PAL["steel"], PAL["ivory"]
RED, BLUE, TEAL, FIRE, SKIN, LACQ = PAL["red"], PAL["blue"], PAL["teal"], PAL["fire"], PAL["skin"], PAL["lacquer"]
GLOW = PAL["glow"][0]

# 어두운 색부터. 익은 벼, 마른 짚, 축대의 돌, 나무
RICE = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
STRAW = [DIRT[0], DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
STONE = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], DIRT[4]]
GREY = [ROCK[0], ROCK[1], ROCK[2], IVORY[0], IVORY[0], IVORY[1], ROCK[5]]
WOOD = [HAIR[0], DIRT[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
SOIL, WEED = DIRT[3], GRASS[4]
SKY, SKY_LO, SKY_HI = NIGHT[4], NIGHT[3], STEEL[3]


# ---------------------------------------------------------------- 타일

TUFTS = [["l..", "ml.", ".md"], ["..l", ".lm", "dm."], ["l.l", "mlm", ".d."], [".l", "lm", "d."]]


def tuft(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str]) -> None:
    """풀포기. cols는 어두운 색부터"""
    cv.grid(x, y, TUFTS[k % len(TUFTS)], {"d": cols[0], "m": cols[1], "l": cols[2]})


def floor(var: int) -> Cv:
    """논두렁. 마른 흙에 풀이 드문드문 돋는다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    # 얼룩이 가로로 누워 위아래 끝은 잘려도 티가 없다. 좌우 끝만 모든 장이 같은 값을 쓴다
    w = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    def dabs(cx: float, cy: float, seed: int, share: float) -> np.ndarray:
        """칸마다 같은 넓이를 덮는 얼룩. 어느 한 장만 도드라지지 않게 한다"""
        side = fbm(np.minimum(x, T - 1 - x) + 300, y, cx, cy, seed, 1)
        v = side * (1 - w) + fbm(x, y + 40 * var + 40, cx, cy, seed, 1) * w
        return clean((v > np.quantile(v, 1 - share)).astype(float), 2) > 0
    lay(cv, x * 0, [SOIL])
    lay(cv, x * 0, [PAPER[0]], dabs(8, 3, 3013, 0.42))
    lay(cv, x * 0, [DIRT[2]], dabs(6, 1.4, 3022, 0.035))
    lay(cv, x * 0, [WEED], dabs(7, 1.7, 3014, 0.11))
    for i, (x, y) in enumerate(spots(3100 + var, 5, 0, T - 3, 7)):
        if i < 3:
            tuft(cv, x, y, i + var, (GRASS[3], GRASS[4], GRASS[5]))
        else:
            # 바람에 날린 지푸라기
            cv.line([(x, y + 1), (x + 2, y)], PAPER[0] if i % 2 else DIRT[4])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6)
    if var == 0:
        # 떨어진 이삭 두 가닥
        for rows, x, y in ((["s...g.g.g...", ".sssgogogog.", "....kgogogok", ".....kkkkkk."], 3, 5), (["....g.g..", "..gogogss", "gogogok..s", "kkkkkk..."], 11, 14)):
            cv.grid(x, y, rows, {"s": PAPER[1], "g": BRASS[3], "o": BRASS[1], "k": ROCK[2]})
        cv.dots([(6, 13), (16, 11), (8, 17)], BRASS[2]).dots([(6, 14), (16, 12), (8, 18)], ROCK[2])
        return cv
    # 짚 부스러기
    for x, y, dx, dy, c in ((5, 7, 8, 1, 1), (3, 13, 6, -2, 2), (8, 11, 9, 2, 2), (13, 8, 5, 4, 1), (6, 17, 7, 0, 1), (12, 15, 7, -1, 3), (10, 12, 2, 6, 1), (17, 17, 3, 2, 2)):
        cv.line([(x, y + 1), (x + dx, y + dy + 1)], ROCK[3])
        cv.line([(x, y), (x + dx, y + dy)], PAPER[c])
    return cv


# 고개 숙인 벼 한 포기를 위에서 본 모양. l 밝은 이삭, m 잎과 이삭, d 포기 밑의 그늘
CLUMPS = [[".ll...", "llmmm.", "lmmlmd", "m.mmdd", "..dd.."], ["..ll..", ".mllm.", "mlmmmd", "mm.mdd", ".dd..."], [".l.ll.", "llmmm.", "mlmmlm", ".mdmmd", "...dd."]]


def wall_top(var: int) -> Cv:
    """익은 벼가 빽빽한 논. 칸 끝에 걸친 포기는 두 장이 같아 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BRASS[0])
    # 위에서 아래로 겹치도록 줄마다 다시 돌며, 넘친 부분은 맞은편에 이어 그린다
    for oy in (-T, 0):
        for j in range(6):
            for i in range(4):
                px, py = i * 6 + (3 if j % 2 else 0), j * 4
                wraps = px + 7 > T or px == 0 or j in (0, 4, 5)
                r = rng(3310, i, j) if wraps else rng(3311 + var, i, j)
                rows, lit = CLUMPS[int(r.integers(3))], r.random()
                px, py = px + int(r.integers(0, 2)), py + int(r.integers(0, 2))
                tones = {"l": BRASS[1] if lit > 0.72 else DIRT[2] if lit > 0.36 else BRASS[0], "m": BRASS[0], "d": DIRT[0]}
                for ox in (0, -T):
                    cv.grid(px + ox, py + oy, rows, tones)
    return cv


def mason(var: int) -> tuple[np.ndarray, np.ndarray]:
    """막돌을 가로로 쌓은 축대. 밝기 단계와 잿빛 돌인지. 칸 끝에 걸친 돌은 세 장이 같다"""
    h = T * 2
    lev, own = np.zeros((h, T)), np.zeros((h, T), int)
    x, y = mesh(T, h)
    # 줄눈이 조금 휘되 칸 끝과 두 칸의 경계에서는 곧다
    calm = np.clip(np.minimum(np.minimum(x, T - 1 - x), np.minimum(np.minimum(y, h - y), np.abs(y - T + 0.5))) / 4, 0, 1)
    wy = y + (fbm(x, y, 5, 5, 3405 + var, 2) - 0.5) * 3.4 * calm
    wx = x + (fbm(x, y, 5, 5, 3415 + var, 2) - 0.5) * 3.0 * calm
    tops = [0, 9, 17, 24, 32, 41, 48]
    for j, (a, b) in enumerate(zip(tops, tops[1:])):
        c, r = rng(3400, j), rng(3401 + var, j)
        left, right = int(c.integers(3, 8)), int(c.integers(17, 22))
        mids = [int(r.integers(left + 5, right - 4))] if right - left > 11 and r.random() < 0.8 else []
        cuts = [left, *mids, right]
        for i, (p, q) in enumerate(zip([right - T, *cuts], [*cuts, left + T])):
            shared = i == 0 or i == len(cuts)
            tone = (c if shared else r).random() if not shared else rng(3402, j).random()
            tone = 0.4 + tone * 0.3 if shared else tone
            m = (wx >= p) & (wx < q) & (wy >= a) & (wy < b)
            u, v = (wx - p) / (q - p) * 2 - 1, (wy - a) / (b - a) * 2 - 1
            # 네모와 타원 사이의 둥근 돌
            d = (np.abs(u) ** 3.4 + np.abs(v) ** 3.4) ** (1 / 3.4)
            s = 3.1 + (tone - 0.5) * 2.4 - u * 0.75 - v * 1.35
            lev = np.where(m, np.where(d > 0.93, 0, np.clip(s, 1, 6)), lev)
            own = np.where(m, tone * 97 % 1 > 0.6, own)
    return lev, own


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 위에는 이삭이 늘어지고 발치에는 풀이 돋는다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    lev, grey = mason(var)
    lev = np.where(lev > 0, np.clip(lev + np.interp(y, [0, 10, 24, 40, 48], [0.2, 0.3, 0.0, -0.6, -1.2]), 1, 6), 0)
    lev = clean(np.floor(lev))
    lay(cv, lev, STONE)
    lay(cv, lev, GREY, grey > 0)
    r = rng(3420, var)
    # 돌 틈의 풀과 이끼
    n = fbm(x, y, 4, 3, 3425 + var, 2) * np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    lay(cv, clean((n > 0.64).astype(float)), [GRASS[1], GRASS[2]], (n > 0.55) & (lev < 1.9) & (y > 12))
    for sx, sy in ([(8, 22)], [(14, 14), (5, 30)], [(16, 30)])[var]:
        tuft(cv, sx, sy, var + sx, (GRASS[0], GRASS[2], GRASS[4]))
    # 논 가장자리: 흙 턱 위로 익은 벼가 고개를 숙인다
    for i in range(T):
        cv.rect(i, 0, 1, 4 + (i * 5 + 3) % 3, DIRT[0]).px(i, 0, BRASS[0]).px(i, 1, BRASS[1 if i % 3 else 0])
    for i in range(T):
        cv.px(i, 6 + (i * 7 + 2) % 2, ROCK[0])
    def head(px: int, ln: int, tone: int) -> None:
        for k in range(ln):
            q = px + (0, 0, 1, 1, 1, 0, 0, 0, 0)[k]
            cv.px(q, 1 + k, BRASS[3 if tone and k in (1, 2, 4) else 2]).px(q + 1, 2 + k, BRASS[1])
        cv.px(px + (0, 0, 1, 1, 1, 0, 0, 0, 0)[ln], 1 + ln, BRASS[1])
    at = 1
    while at < T - 2:
        head(at, int(r.integers(4, 9)), int(r.integers(0, 2)))
        at += int(r.integers(3, 5))
    # 발치: 구른 돌과 바닥으로 이어지는 풀
    foot = [44] + [int(v) for v in r.integers(42, 46, 5)] + [44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, ROCK[0] if j == bot[i] else GRASS[1] if j < 47 else GRASS[2])
    pebble(cv, int(r.integers(2, 9)), 43, [ROCK[0], ROCK[1], ROCK[2], ROCK[4]], big=True)
    for i, bx in enumerate((1, 6, 11, 16, 20)):
        tuft(cv, bx + var % 2, 44 + (i + var) % 2, i + var, (GRASS[0], GRASS[2], GRASS[4] if i % 2 else GRASS[3]))
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


# 물결 한 줄. h 하늘빛, g 구름빛, k 그늘
WAVES = [["..hhhh...", "hh.kkkhhh"], ["hhh....", ".kkhhhh"], [".hhghh.", "h.kkk.h"], ["...hhhhh", "hhh.kkk."], ["hhhh", ".kk."], ["hggh", ".kk."]]
# 모낸 줄이 이어지도록 열두 칸 간격으로 엇갈린다
STUBS = [(2, 3), (14, 3), (8, 15), (19, 15)]


def stub(cv: Cv, x: int, y: int, k: int) -> None:
    """물 위로 나온 벼 그루터기와 흔들리는 그림자"""
    cv.grid(x, y, [["l.l.", "mlml", "mdmd", "mdmd", "k.kk"], [".l.l", "lmlm", "mdmd", "mdmd", "kk.k"]][k % 2], {"l": PAPER[1], "m": PAPER[0], "d": DIRT[2], "k": SKY_LO})


def water(frame: int, stubs: bool = True) -> Cv:
    """하늘이 비친 논물. 좌우 끝을 넘는 물결은 세 장이 같아 섞어 깔아도, 차례로 넘겨도 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SKY)
    ink_of = {"h": STEEL[3], "g": IVORY[2], "k": SKY_LO}
    r = rng(3520)
    rows = [(10, 19, 0, 0), (21, 18, 3, 0)] + [(y, x, k, 1) for y, x, k in ((12, 7, 5), (22, 6, 4), (8, 11, 4))]
    for y, x, k, free in rows:
        x += free * (int(r.integers(-1, 2)) + (0, 2, 1)[frame] * (1 if y % 2 else -1))
        if free and (y + frame) % 5 == 0:
            k = 4
        for ox in (0, -T):
            cv.grid(x + ox, y, WAVES[k], ink_of)
    if stubs:
        for i, (x, y) in enumerate(STUBS):
            stub(cv, x, y, i)
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 논두렁과 맞닿은 칸. 번호의 뜻은 region_lake.shore와 같다"""
    x, y = mesh(T, T)
    e = T - 1
    # 굽이는 타일 양 끝에서 0이 되어 이웃과 이어진다
    r, t = rng(3600, sides, nooks), np.arange(T) / e * np.pi
    wob = [np.round(np.sin(2 * t) * r.uniform(-1.3, 1.3) + np.sin(3 * t) * r.uniform(-1.0, 1.0) + np.sin(5 * t) * r.uniform(-0.7, 0.7)) for _ in range(4)]
    dist = [y - wob[0][None, :], e - x - wob[1][:, None], e - y - wob[2][None, :], x - wob[3][:, None]]
    depth = np.full((T, T), 99.0)
    for k in range(4):
        if sides >> k & 1:
            both = 11 - np.hypot(np.maximum(11 - depth, 0), np.maximum(11 - dist[k], 0))
            depth = np.where((depth < 11) & (dist[k] < 11), both, np.minimum(depth, dist[k]))
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    land = depth < 4
    cv = water((sides + nooks) % 3, stubs=False)
    for i, (sx, sy) in enumerate(STUBS):
        if depth[sy:sy + 5, sx:sx + 5].min() > 8.5:
            stub(cv, sx, sy, i)
    # 위쪽 물가는 두렁의 앞면이 보인다
    face = np.zeros((T, T), bool)
    for k in range(1, 5):
        face[k:] |= land[:-k]
    face &= ~land & (depth < 10)
    foot = np.zeros((T, T), bool)
    foot[1:] = face[:-1]
    foot &= ~land & ~face
    # 두렁이 물에 비쳐 어두운 띠
    shade = np.zeros((T, T), bool)
    for k in range(1, 4):
        shade[k:] |= face[:-k]
    lay(cv, x * 0, [SKY_LO], shade & ~face & ~land)
    line = ((depth < 5.2) & ~land) | foot
    lay(cv, x * 0, [STEEL[2]], (depth < 8) & ~land & ~shade)
    lay(cv, x * 0, [SKY_HI], line)
    lay(cv, x * 0, [STEEL[4]], line & ((x * 5 + y * 3) % 17 < 4) & (rim(reach=3) > 0.6))
    n = fbm(x, y, 4, 3, 3610, 1)
    lay(cv, clean((n > 0.55) + 0.0), [HAIR[1], ROCK[2]], face)
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    # 두렁 끝은 물에 젖어 짙고, 앞면 위에는 풀이 걸린다
    lip = land & ~np.roll(land, -1, 0) & (y < e)
    lay(cv, x * 0, [ROCK[1]], land & (depth >= 3) & ~lip)
    lay(cv, ((x * 3 + sides) % 5 < 2).astype(float), [GRASS[2], GRASS[4]], lip)
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"ricefield_shore{sides}_{nooks}" if sides or nooks else f"ricefield_water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"ricefield_shore{m}_{c}"] = shore(m, c)
    return out


def ford(var: int) -> Cv:
    """짚단을 엮어 띄운 발판. 0 가로로 누인 단, 1 세로로 누인 단, 2 엇갈려 엮은 자리"""
    cv = water(var, stubs=False)
    x, y = mesh(T, T)
    # 두렁에 바로 닿아도 틈이 생기지 않게 위와 양옆은 칸 끝까지 채운다
    m = (y <= 20) & ~(((x < 1) | (x > 22)) & ((y < 1) | (y > 19)))
    # 물에 비친 그늘과 발판의 옆면
    lay(cv, x * 0, [SKY_LO], ~m)
    lay(cv, (x % 3 < 1).astype(float), [DIRT[2], DIRT[1]], ~m & (y > 19) & (y < 23) & (x > 0) & (x < T - 1))
    r = rng(3700, var)
    a, b = (y, x) if var != 1 else (x, y)
    if var < 2:
        # 단 네 개. 단마다 둥글고 짚올이 길게 흐른다
        w = 5.25 if var == 0 else 6
        q = a / w
        k = np.floor(q)
        u = (q - k) * 2 - 1
        # 짚올은 한 줄 굵기로 밝기가 갈리고 길이가 제각각이라 통나무처럼 매끈하지 않다
        tone = r.random((24, 4))[a.astype(int), ((b + a * 5) // 9).astype(int) % 4]
        lev = np.where(u > 0.72, 2.6, 4.6 - np.abs(u + 0.3) * 0.7 + (tone - 0.5) * 3.2)
        lay(cv, np.clip(np.floor(lev), 2, 6), STRAW, m)
        # 단의 끝은 들쭉날쭉하다
        inset = r.integers(0, 3, (2, 24))[:, a.astype(int)]
        ragged = m & ((b < inset[0]) | ((23 if var == 0 else 20) - b < inset[1]))
        lay(cv, x * 0, [SKY_LO if var == 0 else DIRT[0]], ragged)
        # 새끼줄 두 가닥
        for c in (5, 17) if var == 0 else (4, 14):
            on = (b >= c) & (b < c + 2) & m
            lay(cv, ((a + (b - c)) % 3 < 1).astype(float), [DIRT[2], PAPER[3]], on)
    else:
        # 짚을 세 올씩 엇갈려 엮은 자리. 테는 새끼로 감았다
        i, j = np.floor((x - 2) / 5), np.floor((y - 1) / 5)
        flat = (i + j) % 2 < 1
        s = np.where(flat, (y - 1) % 5, (x - 2) % 5)
        end = np.where(flat, (x - 2) % 5, (y - 1) % 5)
        lev = np.where(s == 4, 2, np.where(s == 0, 5, np.where(s == 2, 3, 4))) - ((end == 4) & (s < 4)) * 1.0 + (s == 0) * (r.random((8, 8))[j.astype(int) % 8, i.astype(int) % 8] > 0.6)
        lay(cv, np.clip(np.floor(lev), 2, 6), STRAW, m)
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        lay(cv, ((x + y) % 3 < 1).astype(float), [PAPER[1], DIRT[2]], edge)
    return cv


def tiles() -> dict[str, Cv]:
    p = "ricefield_"
    out = {f"{p}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{p}face{i}"], out[f"{p}base{i}"] = wall_column(i)
    out |= {f"{p}floor{i}": floor(i) for i in range(6)} | {f"{p}extra{i}": extra(i) for i in range(2)}
    out |= {f"{p}water{i}": water(i) for i in range(3)} | {f"{p}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

def strands(cv: Cv, rows: list[tuple[float, float, float]], ramp: list[str], seed: int, base: float = 3.4, count: int = 13,
            rough: float = 2.6, slant: float = 1.5) -> np.ndarray:
    """짚 묶음. (y, 가운데 x, 반폭)을 이은 윤곽 안에서 짚올이 윤곽을 따라 벌어지고 모인다"""
    x, y = mesh(cv.w, cv.h)
    ys, cs, hs = (np.array(q) for q in zip(*rows))
    c, half = np.interp(y, ys, cs), np.interp(y, ys, hs)
    u = (x - c) / np.maximum(half, 0.5)
    m = (np.abs(u) <= 1) & (y >= ys[0]) & (y <= ys[-1])
    r = rng(seed)
    idx = np.clip(((u + 1) / 2 * count).astype(int), 0, count - 1)
    tone = r.random(count)[idx] - 0.5
    broken = fbm(idx * 9.0, y, 1, 7, seed + 1, 1) - 0.5
    lev = base + tone * rough + broken * 1.4 - u * slant
    lay(cv, clean(np.clip(np.floor(lev), 1, len(ramp) - 1)), ramp, m)
    return m


def panicle(cv: Cv, x: float, y: float, out: float, rise: float, drop: float, stem: str = GRASS[5]) -> None:
    """고개 숙인 벼 이삭. (x, y)에서 나와 out만큼 옆으로 휘며 rise만큼 솟았다가 drop만큼 처진다"""
    n = 26
    for i in range(n + 1):
        t = i / n
        px, py = x + out * (t ** 0.8), y - rise * math.sin(min(t * 2.2, 1) * math.pi / 2) + drop * max(0, t - 0.36) ** 1.5 * 1.95
        qx, qy = round(px), round(py)
        if t < 0.36:
            cv.px(qx, qy, stem)
            continue
        side = 1 if out > 0 else -1
        cv.px(qx, qy, BRASS[3] if (qx + qy) % 2 else BRASS[2])
        if t < 0.94:
            cv.px(qx + side, qy, BRASS[2]).px(qx, qy + 1, BRASS[1] if (qx + qy) % 3 else BRASS[2])


def seam(cv: Cv, one: Cv, c: str = DIRT[0]) -> None:
    """겹치는 자리만 짙은 선으로 갈라 얹는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [c], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def rope(cv: Cv, x0: int, x1: int, y: int, sag: int = 1) -> None:
    for x in range(x0, x1 + 1):
        q = y + round(sag * math.sin(math.pi * (x - x0) / max(1, x1 - x0)))
        cv.px(x, q - 1, PAPER[3] if x % 3 else PAPER[1]).px(x, q, PAPER[0] if x % 3 else DIRT[1]).px(x, q + 1, DIRT[0])


def sheaf(line: bool = True) -> Cv:
    """세워 묶은 볏단. 허리를 동이고 이삭이 사방으로 고개를 숙인다"""
    cv = Cv(28, 36)
    strands(cv, [(13, 14, 7), (17, 14, 5.4), (20, 14, 5.6), (27, 14, 8.6), (34, 14, 11)], STRAW, 3801, 3.7, 12)
    # 밑동은 들쭉날쭉하다
    for i in range(28):
        k = (i * 5 + 1) % 4
        if cv.im.getpixel((i, 34))[3]:
            cv.rect(i, 35 - k // 2, 1, 2, None).px(i, 34 - k // 2, STRAW[4 if i < 14 else 2])
    foliage(cv, [(14, 11, 9.5, 7, -0.1)], RICE[:4], 3805, ragged=0.3, cell=(1.6, 3), rough=0.6)
    for x, y, out, rise, drop in ((11, 14, -10, 9, 11), (17, 14, 10, 8, 12), (13, 13, -7, 11, 8), (15, 13, 8, 11, 9), (12, 14, -9, 5, 11), (16, 14, 8, 4, 10),
                                  (14, 12, -3, 10, 6), (14, 12, 4, 10, 7), (12, 12, -5, 7, 8), (16, 12, 5, 7, 8), (14, 13, 2, 6, 7)):
        one = Cv(28, 36)
        panicle(one, x, y, out, rise, drop)
        seam(cv, one, BRASS[0])
    rope(cv, 8, 20, 18)
    cv.line([(12, 20), (10, 24)], PAPER[2]).line([(13, 20), (13, 24)], PAPER[0])
    return ink(cv) if line else cv


def stack(line: bool = True) -> Cv:
    """볏가리. 잘린 밑동이 밖으로 보이게 켜켜이 쌓고 이엉을 덮었다"""
    cv = Cv(52, 52)
    # 켜마다 이삭을 안으로, 밑동을 밖으로 눕혀 아래 켜부터 쌓는다
    # 이엉 두 겹
    def thatch(rows: list[tuple[float, float, float]], seed: int, base: float) -> None:
        one = Cv(52, 52)
        m = strands(one, rows, STRAW, seed, base, 22, 2.4, 1.7)
        low = int(rows[-1][0])
        for i in range(52):
            h = 2.6 * math.sqrt(max(0, 1 - ((i - 25.5) / rows[-1][2]) ** 2)) * 1.4
            k = round(h) + (i * 7 + seed) % 3 - 1
            if m[low, i]:
                c = one.im.getpixel((i, low))
                for j in range(1, k + 1):
                    one.px(i, low + j, "#%02x%02x%02x" % c[:3])
                one.px(i, low + max(0, k), DIRT[2] if i < 30 else DIRT[1])
        lay(cv, np.zeros((52, 52)), [DIRT[0]], np.roll(alpha(one), 2, 0) & alpha(cv) & ~alpha(one))
        cv.paste(one, 0, 0)
    for k, (top, half) in enumerate(((36, 21), (30, 21.5), (24, 21.5), (18, 21))):
        thatch([(top, 25.5, half - 1), (top + 9, 25.5, half)], 3812 + k, 3.6 + k * 0.1)
        for i in range(5):
            # 켜 사이로 늘어진 이삭
            px = 25.5 + (half - 3) * math.sin(-1.25 + (i + (k % 2) * 0.5) * 0.56)
            q = round(top + 9.5 + 3.4 * math.sqrt(max(0, 1 - ((px - 25.5) / half) ** 2)))
            if k < 3:
                cv.grid(round(px), q, ["gm", "lg", "gm", ".m"], {"l": BRASS[3], "g": BRASS[2], "m": BRASS[1]})
    thatch([(11, 25.5, 8), (16, 25.5, 17), (22, 25.5, 24)], 3820, 4.2)
    thatch([(5, 25.5, 2.6), (8, 25.5, 6.5), (12, 25.5, 14), (15, 25.5, 17.5)], 3821, 4.7)
    # 꼭지를 묶은 매듭
    for q, tx in enumerate((22, 24, 26, 28)):
        cv.line([(25 + q // 2, 5), (tx + (q - 1.5 > 0), 1 + (q in (0, 3)))], PAPER[3 if q < 2 else 1])
    cv.rect(23, 5, 6, 2, PAPER[1]).rect(23, 6, 6, 1, DIRT[1])
    # 바람에 날리지 않게 두른 새끼줄
    for i in range(52):
        q = 14 + round(4.6 * math.sqrt(max(0, 1 - ((i - 25.5) / 19) ** 2)))
        if abs(i - 25.5) < 17:
            cv.px(i, q, PAPER[3] if i % 3 else DIRT[2]).px(i, q + 1, DIRT[1])
    return ink(cv) if line else cv


def can(cv: Cv, x: int, y: int, label: str | None = None, tilt: int = 0) -> None:
    """빈 깡통. 위가 뚫렸고 따개 자국이 남았다"""
    cv.rect(x, y + 1, 6, 6, STEEL[2]).rect(x, y + 1, 1, 6, STEEL[3]).rect(x + 1, y + 1, 1, 6, STEEL[4]).rect(x + 4, y + 1, 1, 6, STEEL[1]).rect(x + 5, y + 1, 1, 6, STEEL[0])
    if label:
        ramp = {"red": (RED[2], RED[3], RED[0]), "teal": (TEAL[1], TEAL[2], TEAL[0])}[label]
        cv.rect(x, y + 3, 6, 3, ramp[0]).rect(x + 1, y + 3, 1, 3, ramp[1]).rect(x + 5, y + 3, 1, 3, ramp[2])
    cv.rect(x, y, 6, 1, STEEL[4]).rect(x + 1, y, 4, 1, INK).rect(x, y + 7, 6, 1, STEEL[1])
    if tilt:
        cv.px(x + (5 if tilt > 0 else 0), y + 7, None).px(x + (0 if tilt > 0 else 5), y, None)


def scarecrow(line: bool = True) -> Cv:
    """밀짚모자를 쓴 허수아비. 팔에 깡통을 달았지만 참새는 모자에 앉아 있다"""
    cv = Cv(32, 52)
    # 장대와 팔
    cv.rect(15, 24, 3, 27, WOOD[3]).rect(15, 24, 1, 27, WOOD[5]).rect(17, 24, 1, 27, WOOD[1])
    cv.rect(1, 26, 30, 2, WOOD[4]).rect(1, 27, 30, 1, WOOD[2])
    # 옷 아래로 삐져나온 짚
    strands(cv, [(37, 16, 5.5), (43, 16, 7)], STRAW, 3831, 3.8, 9)
    for i in range(9, 24):
        cv.rect(i, 44 - (i * 5) % 4, 1, 4, None)
    cv.rect(15, 41, 3, 10, WOOD[3]).rect(15, 41, 1, 10, WOOD[5]).rect(17, 41, 1, 10, WOOD[1])
    # 삼베 저고리
    cv.poly([(4, 24), (12, 22), (20, 22), (28, 24), (28, 31), (22, 32), (22, 38), (10, 38), (10, 32), (4, 31)], IVORY[2])
    cv.poly([(19, 23), (28, 24), (28, 31), (22, 32), (22, 38), (18, 38)], IVORY[1])
    cv.line([(4, 24), (12, 22)], IVORY[3]).line([(4, 25), (11, 23)], IVORY[3]).line([(10, 32), (4, 31)], IVORY[1]).line([(6, 28), (9, 27)], IVORY[1]).line([(24, 28), (27, 29)], IVORY[0])
    # 소매 끝의 짚
    for sx, d in ((3, -1), (28, 1)):
        cv.line([(sx, 25), (sx + d, 24)], PAPER[2]).line([(sx, 28), (sx + d, 29)], PAPER[1]).line([(sx, 30), (sx + d, 32)], PAPER[2])
    # 쪽빛 조끼, 붉은 헝겊을 댄 자리
    cv.poly([(11, 22), (21, 22), (21, 37), (11, 37)], BLUE[2]).rect(11, 23, 2, 14, BLUE[3]).rect(18, 23, 4, 15, BLUE[1])
    cv.poly([(14, 22), (18, 22), (16, 27)], IVORY[3]).line([(16, 27), (16, 37)], BLUE[0])
    cv.rect(12, 31, 4, 4, RED[2]).dots([(12, 30), (14, 30), (16, 32), (13, 35)], PAPER[3]).rect(12, 34, 4, 1, RED[1])
    cv.dots([(18, 29), (18, 33)], BRASS[3])
    # 자루 얼굴
    cv.oval(11, 12, 11, 11, PAPER[2]).oval(11, 12, 8, 9, PAPER[3]).line([(21, 15), (20, 20), (17, 22)], PAPER[0])
    cv.dots([(13, 16), (14, 17), (13, 18), (15, 16), (15, 18), (14, 17)], INK).dots([(18, 16), (19, 17), (18, 18), (20, 16), (20, 18)], INK)
    cv.line([(14, 20), (15, 21), (17, 20), (19, 21)], RED[1])
    cv.rect(13, 22, 7, 1, DIRT[1]).rect(13, 23, 6, 1, PAPER[1])
    # 밀짚모자
    cv.oval(4, 10, 25, 6, PAPER[1]).oval(4, 10, 23, 4, PAPER[2]).line([(6, 14), (26, 14)], DIRT[2])
    cv.poly([(10, 12), (11, 6), (13, 5), (20, 5), (22, 7), (23, 12)], PAPER[2]).poly([(18, 5), (20, 5), (22, 7), (23, 12), (19, 12)], PAPER[0])
    cv.line([(12, 6), (11, 9)], PAPER[3]).rect(10, 10, 13, 2, RED[1]).rect(10, 10, 6, 1, RED[2])
    for i in range(5, 28, 3):
        cv.px(i, 12, PAPER[0])
    # 참새
    one = Cv(32, 52)
    one.grid(12, 1, ["..bbb....", ".bbbbb...", ".wkwwb.db", "yywkwbbb.", ".wwwbdb..", "..wwbb..."], {"b": LACQ[3], "w": PAPER[3], "k": INK, "y": BRASS[2], "d": DIRT[0]})
    seam(cv, one, INK)
    # 깡통
    for cx, cy, lab in ((2, 35, "red"), (24, 37, "teal")):
        cv.line([(cx + 2, 31), (cx + 2, cy)], PAPER[3])
        can(cv, cx, cy, lab)
    return ink(cv) if line else cv


def cans(line: bool = True) -> Cv:
    """새 쫓는 깡통 줄"""
    cv = Cv(44, 28)
    for px in (3, 39):
        cv.rect(px, 3, 3, 24, WOOD[4]).rect(px, 3, 1, 24, WOOD[6]).rect(px + 2, 3, 1, 24, WOOD[2]).rect(px, 2, 3, 1, WOOD[6])
        cv.rect(px - 1, 7, 5, 2, PAPER[1]).rect(px - 1, 8, 5, 1, DIRT[1])
        for i in range(-2, 5, 2):
            tuft(cv, px + i, 24, i, (GRASS[1], GRASS[3], GRASS[5]))
    line_y = lambda q: 7 + round(4.2 * math.sin(math.pi * (q - 5) / 34))
    for q in range(5, 40):
        cv.px(q, line_y(q), PAPER[3] if q % 3 else PAPER[1])
    # 오색 헝겊
    for q, ramp, ln in ((8, BLUE, 6), (18, RED, 7), (28, BRASS, 6), (36, TEAL, 6)):
        for j in range(ln):
            o = q + (0, 0, 1, 1, 0, 0, 0)[j]
            cv.px(o, line_y(q) + 1 + j, ramp[3]).px(o + 1, line_y(q) + 1 + j, ramp[2])
    for q, lab, dy in ((11, "red", 2), (21, None, 4), (30, "teal", 2)):
        cv.line([(q + 2, line_y(q)), (q + 2, line_y(q) + dy)], PAPER[2])
        can(cv, q, line_y(q) + dy + 1, lab)
    return ink(cv) if line else cv


def leaf(cv: Cv, x: float, y: float, out: float, ln: float, c: str, w: int = 1) -> None:
    """밑동에서 솟아 끝이 처지는 벼 잎"""
    pts = [(round(x + out * (0.25 * t + 0.75 * t ** 2.2)), round(y - ln * math.sin(t * 1.85))) for t in np.linspace(0, 1, 14)]
    cv.line(pts, c)
    if w > 1:
        cv.line([(p + 1, q) for p, q in pts[:9]], c)


def rice(var: int, line: bool = True) -> Cv:
    """물에 선 벼 포기. 잎은 아직 푸르고 이삭은 익어 사방으로 처졌다"""
    cv = Cv(20, 24)
    # 대가 부채처럼 벌어진다. 어두운 속 위에 밝은 대를 한 올씩 떼어 얹는다
    cv.poly([(6, 20), (13, 20), (16, 11), (13, 8), (6, 8), (3, 11)], GRASS[0])
    for k, (x0, x1) in enumerate(((6, 3), (8, 6), (10, 9), (12, 13), (13, 16))):
        cv.line([(x0, 20), (x0, 17), (x1, 8 + abs(k - 2) + (k + var) % 2)], (GRASS[5], PAPER[0], GRASS[5], GRASS[4], GRASS[3])[k])
    # 옆으로 처진 잎과 이삭보다 높이 선 잎
    for x0, out, ln, c in ((8, -8, 7, GRASS[4]), (11, 8, 7 - var, GRASS[2]), (9, 3 if var else -3, 18, GRASS[5]), (10, -2 if var else 4, 16, GRASS[3])):
        leaf(cv, x0, 19, out, ln, c)
    heads = [[(8, 12, -7, 7, 7), (11, 12, 7, 6, 8), (9, 11, -4, 8, 4), (10, 11, 5, 8, 6)],
             [(10, 11, 8, 8, 7), (8, 12, -7, 6, 7), (11, 13, 5, 4, 7), (9, 11, -3, 8, 5)]][var]
    for q in heads:
        one = Cv(20, 24)
        panicle(one, *q)
        seam(cv, one, GRASS[0])
    if line:
        ink(cv)
    # 물낯에 이는 잔물결
    cv.rect(1, 21, 5, 1, SKY_HI).rect(14, 21, 5, 1, SKY_HI).rect(4, 22, 12, 1, STEEL[2])
    return cv


def jige(line: bool = True) -> Cv:
    """작대기로 받쳐 세운 지게. 볏단 둘을 얹고 새참 보따리를 매달았다"""
    cv = Cv(36, 40)
    def pole(x0: int, y0: int, x1: int, y1: int, w: int = 3) -> None:
        one = Cv(36, 40)
        for y in range(y0, y1 + 1):
            q = round(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
            one.rect(q, y, w, 1, DIRT[2]).px(q, y, DIRT[4]).px(q + w - 1, y, DIRT[0])
        seam(cv, one, INK)
    for a, b, y in ((10, 25, 6), (7, 28, 32)):
        cv.rect(a, y, b - a, 3, DIRT[2]).rect(a, y, b - a, 1, DIRT[4]).rect(a, y + 2, b - a, 1, DIRT[0])
    # 짚으로 엮은 멜빵 두 가닥
    for q in range(12):
        cv.rect(13 - round(2 * math.sin(q * 0.28)), 25 + q, 2, 1, PAPER[1 if q % 2 else 3]).rect(20 + round(2 * math.sin(q * 0.28)), 25 + q, 2, 1, PAPER[0 if q % 2 else 2])
    pole(12, 1, 5, 38)
    pole(21, 1, 28, 38)
    # 옆으로 누인 볏단. 왼쪽은 잘린 밑동, 오른쪽은 이삭
    def bundle(x0: int, cy: float, ln: int, rad: float, seed: int) -> None:
        one = Cv(36, 40)
        x, y = mesh(36, 40)
        t = (x - x0) / ln
        half = rad * (1 - 0.24 * np.exp(-(((t - 0.45) / 0.12) ** 2)))
        v = (y - cy) / half
        m = (np.abs(v) <= 1) & (t >= 0) & (t <= 0.78)
        tone = rng(seed).random(12)[np.clip(((v + 1) * 5).astype(int), 0, 11)] - 0.5
        lay(one, np.clip(np.floor(4.4 - v * 1.6 + tone * 3.0), 1, 6), STRAW, m)
        # 밑동 단면
        lay(one, ((x + y * 2) % 3 < 1).astype(float), [PAPER[3], DIRT[2]], np.hypot((x - x0) / 2.4, (y - cy) / half) <= 1)
        for k in range(5):
            panicle(one, x0 + ln * 0.68, cy - rad * 0.75 + k * rad * 0.36, ln * (0.28 + 0.06 * (k % 2)), 1.2, 5 + (k % 3) * 1.5, PAPER[2])
        q = round(x0 + ln * 0.45)
        for j in range(round(cy - half[0, q]), round(cy + half[0, q]) + 1):
            one.px(q, j, PAPER[3]).px(q + 1, j, DIRT[1])
        seam(cv, one, INK)
    bundle(4, 22.5, 27, 4.8, 3853)
    bundle(5, 14, 26, 4.8, 3851)
    # 새참 보따리
    one = Cv(36, 40)
    one.oval(7, 27, 9, 8, RED[1]).oval(7, 27, 7, 6, RED[2]).dots([(9, 29), (12, 31), (9, 32)], BRASS[3]).rect(10, 25, 3, 3, RED[2]).px(9, 25, RED[3]).px(13, 25, RED[1])
    seam(cv, one, INK)
    # 받친 작대기
    pole(20, 21, 32, 38, 2)
    return ink(cv) if line else cv


def twigs(cv: Cv, mask: np.ndarray, seed: int, n: int, ln: tuple[float, float], bend: Callable[[float, float], float], ramp: list[str], light: Callable[[float, float], float]) -> None:
    """나뭇가지를 겹쳐 쌓는다. 가지마다 아래에 그늘을 한 줄 깔아 낱개로 보이게 한다"""
    r = rng(seed)
    ys, xs = np.nonzero(mask)
    for k in range(n):
        i = int(r.integers(len(xs)))
        px, py = float(xs[i]), float(ys[i])
        a, half = bend(px, py) + r.uniform(-0.38, 0.38), r.uniform(*ln) / 2
        lev = light(px, py) + r.uniform(-1.1, 1.1) + k / n
        c = ramp[int(np.clip(lev, 1, len(ramp) - 1))]
        p, q = (round(px - math.cos(a) * half), round(py - math.sin(a) * half)), (round(px + math.cos(a) * half), round(py + math.sin(a) * half))
        cv.line([(p[0], p[1] + 1), (q[0], q[1] + 1)], ramp[0]).line([p, q], c)


SEAT = (68, 84)


def seat(line: bool = True) -> Cv:
    """말뚝 위의 황새 둥지. 담뱃대 걸이와 책 더미가 놓인 어른의 자리"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 말뚝 셋. 가운데 것이 앞으로 나와 있다
    bark = [WOOD[0], WOOD[1], WOOD[2], WOOD[3], WOOD[4], WOOD[5]]
    for k, (a, b, rad) in enumerate(((17, 12, 3.6), (50, 55, 3.6))):
        one = Cv(w, h)
        tube(one, [(a, 46, rad), (b, 81, rad + 0.4)], bark, 3861 + k, 1.2)
        seam(cv, one, INK)
    for p, q in (((15, 56), (52, 70)), ((52, 56), (15, 70))):
        one = Cv(w, h)
        one.line([p, q], WOOD[4], 3).line([(p[0], p[1] - 1), (q[0], q[1] - 1)], WOOD[6]).line([(p[0], p[1] + 1), (q[0], q[1] + 1)], WOOD[2])
        seam(cv, one, INK)
    one = Cv(w, h)
    tube(one, [(34, 48, 5), (34, 81, 5.6)], bark, 3866, 1.3)
    seam(cv, one, INK)
    cv.oval(32, 66, 4, 5, WOOD[1]).oval(33, 67, 2, 3, WOOD[0])
    for ax, bx, ry in ((29, 39, 60), (29, 39, 63), (11, 18, 58), (49, 56, 58)):
        rope(cv, ax, bx, ry)
    # 둥지의 등: 뒤로 높이 솟은 가지
    back = (np.hypot((x - 34) / 29, (y - 36) / 22) < 1) & (y < 38)
    lay(cv, x * 0, [WOOD[1]], back)
    twigs(cv, back & (np.abs(x - 34) < 25), 3870, 190, (7, 15), lambda a, b: math.atan2(b - 58, a - 34), WOOD, lambda a, b: 3.0 - (a - 34) / 24 - (b - 24) / 16)
    r = rng(3871)
    for k in range(15):
        a = math.radians(-168 + k * 11.2)
        rx, ry = 29 + r.uniform(-1, 1.6), 23 + r.uniform(-1, 4)
        p, q = (34 + math.cos(a) * rx * 0.7, 36 + math.sin(a) * ry * 0.7), (34 + math.cos(a) * rx * 1.02, 36 + math.sin(a) * ry * 1.05)
        cv.line([(round(p[0]), round(p[1])), (round(q[0]), round(q[1]))], WOOD[5 if k < 8 else 3])
    # 안쪽: 짚과 깃을 깐 자리, 비단 방석
    hollow = np.hypot((x - 34) / 25, (y - 37) / 8) < 1
    lay(cv, x * 0, [WOOD[0]], np.hypot((x - 34) / 27, (y - 37) / 9.5) < 1)
    tone = fbm(x + y * 2, y * 3, 6, 4, 3872, 2)
    lay(cv, clean(2.4 + (tone > 0.4) + (tone > 0.6) - (x > 46) * 1.0 - (y < 33) * 1.0), STRAW, hollow)
    one = Cv(w, h)
    one.oval(18, 31, 32, 11, RED[1]).oval(18, 30, 31, 9, RED[2]).oval(20, 31, 17, 4, RED[3]).oval(22, 32, 22, 5, RED[2])
    one.oval(28, 32, 12, 5, BRASS[2]).oval(30, 33, 8, 3, RED[1]).px(18, 36, BRASS[3]).px(48, 36, BRASS[2])
    seam(cv, one, WOOD[0])
    # 둥지의 앞면: 굵은 테
    bowl = (np.hypot((x - 34) / 29.5, (y - 38) / 15) < 1) & (y - 38 > np.sqrt(np.clip(1 - ((x - 34) / 27) ** 2, 0, 1)) * 5.4 - 2.5)
    one = Cv(w, h)
    lay(one, x * 0, [WOOD[1]], bowl)
    for bx, by, tx, ty, c in ((8, 41, 1, 37, 3), (9, 44, 1, 43, 5), (12, 48, 4, 50, 4), (15, 50, 8, 54, 3), (59, 41, 66, 38, 3), (59, 44, 66, 45, 2), (56, 47, 64, 50, 3), (52, 50, 60, 54, 2)):
        one.line([(bx, by + 1), (tx, ty + 1)], WOOD[1]).line([(bx, by), (tx, ty)], WOOD[c])
    twigs(one, bowl & (np.abs(x - 34) < 25), 3875, 250, (9, 17), lambda a, b: -(a - 34) / 62 * (1.2 - (b - 38) / 26), WOOD, lambda a, b: 4.0 - (a - 34) / 22 - (b - 42) / 5.5)
    seam(cv, one, INK)
    # 앞면에 섞인 지푸라기와 흰 깃
    for px, py, d in ((12, 45, 5), (24, 50, -6), (44, 49, 6), (55, 44, -5), (34, 47, 7)):
        cv.line([(px, py), (px + d, py + 3)], PAPER[2]).line([(px, py + 1), (px + d, py + 4)], DIRT[1])
    def feather(px: int, py: int, d: int) -> None:
        cv.line([(px, py), (px + d * 5, py + 4)], IVORY[3], 2).line([(px + d, py + 2), (px + d * 5, py + 5)], IVORY[1]).line([(px + d * 4, py + 3), (px + d * 6, py + 5)], BLUE[1], 2)
    feather(18, 43, 1)
    feather(49, 46, -1)
    # 담뱃대 걸이: 둥지 왼쪽에 꽂은 틀에 긴 담뱃대 셋
    one = Cv(w, h)
    for px in (3, 19):
        one.rect(px, 9, 2, 30, WOOD[4]).rect(px, 9, 1, 30, WOOD[6]).rect(px, 7, 2, 2, BRASS[2])
    one.rect(1, 12, 22, 3, WOOD[4]).rect(1, 12, 22, 1, WOOD[6]).rect(1, 14, 22, 1, WOOD[2])
    seam(cv, one, INK)
    for px, ln, c in ((6, 24, RED), (11, 26, TEAL), (16, 22, RED)):
        one = Cv(w, h)
        one.rect(px, 10, 2, 4, BRASS[3]).rect(px, 14, 2, ln - 9, DIRT[2]).rect(px, 14, 1, ln - 9, PAPER[0])
        one.rect(px, 10 + ln - 5, 2, 3, BRASS[2]).rect(px - 1, 10 + ln - 3, 4, 3, BRASS[2]).rect(px - 1, 10 + ln - 3, 1, 3, BRASS[3]).rect(px + 2, 10 + ln - 3, 1, 3, BRASS[0]).rect(px - 1, 10 + ln - 3, 4, 1, BRASS[3])
        one.px(px, 17, c[2]).px(px + 1, 17, c[1]).px(px + 1, 18, c[2])
        seam(cv, one, INK)
    # 책 더미: 둥지 오른쪽 테에 얹었다
    def book(bx: int, by: int, bw: int, cover: list[str], thick: int = 4) -> None:
        one = Cv(w, h)
        one.rect(bx, by, bw, thick, IVORY[2]).rect(bx, by, bw, 1, cover[2]).rect(bx, by + thick - 1, bw, 1, cover[1]).rect(bx, by, 3, thick, cover[1]).rect(bx, by, 1, thick, cover[2])
        for j in range(1, thick - 1):
            one.rect(bx + 3, by + j, bw - 4, 1, IVORY[3 if j % 2 else 2]).px(bx + bw - 1, by + j, IVORY[1])
        one.px(bx + 1, by + 1, PAPER[3])
        seam(cv, one, INK)
    for args in ((45, 32, 20, BLUE, 5), (47, 27, 17, BRASS, 5), (44, 23, 19, TEAL, 4), (47, 18, 16, BLUE, 5), (46, 14, 15, [RED[0], RED[1], RED[2]], 4)):
        book(*args)
    # 맨 위의 펼친 책과 돋보기
    one = Cv(w, h)
    one.poly([(45, 11), (53, 9), (54, 13), (46, 14)], IVORY[3]).poly([(54, 9), (62, 11), (62, 14), (54, 13)], IVORY[2]).line([(53, 9), (54, 13)], IVORY[0])
    one.line([(47, 12), (51, 11)], HAIR[2]).line([(56, 11), (60, 12)], HAIR[2])
    seam(cv, one, INK)
    # 말뚝 밑의 풀과 볏짚
    for i, px in enumerate((4, 8, 13, 26, 31, 38, 47, 53, 58)):
        tuft(cv, px, 80 - i % 2, i, (GRASS[1], GRASS[3], GRASS[5]))
    for px, py, d in ((20, 81, 6), (43, 82, -5), (60, 81, -4)):
        cv.line([(px, py), (px + d, py - 1)], PAPER[2])
    return ink(cv) if line else cv


def props() -> dict[str, Cv]:
    out = {"sheaf": sheaf(), "stack": stack(), "scarecrow": scarecrow(), "cans": cans(), "rice0": rice(0), "rice1": rice(1), "jige": jige(), "seat": seat()}
    return {f"ricefield_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SUN = (316, 36, 20)
# 못 둑이 시작되는 높이. 이 위는 먼 풍경, 아래는 가을걷이가 끝난 논바닥
FLOOD_Y = 97


def curve(pts: list[tuple[int, float]], seed: int, rough: float, soft: int = 15) -> np.ndarray:
    """점을 부드럽게 이은 능선의 높이"""
    px, py = zip(*pts)
    k = np.hanning(soft + 2)[1:-1]
    line = np.convolve(np.pad(np.interp(np.arange(BW), px, py), soft // 2, mode="edge"), k / k.sum(), "valid")
    x = np.arange(BW, dtype=float)[None]
    return line + (fbm(x, x * 0, 13, 9, seed, 3)[0] - 0.5) * rough


def sky(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    sx, sy, sr = SUN
    n = fbm(x, y, 80, 6, 4000, 3) - 0.5
    d = np.hypot((x - sx) * 0.55, (y - sy) * 1.15)
    lev = np.clip(y / 20 + n * 3.0, 0, 2) + (d + n * 40 < 40) * 1.0
    lev = np.where(y < 3, 0, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [STEEL[3], IVORY[2], PAPER[3], GLOW], y < 110)
    # 가로로 누운 저녁 구름. 해를 받는 아랫배가 밝다
    c = fbm(x, y, 34, 5, 4001, 3) - 0.5
    for cx, cy, w, h in ((66, 17, 74, 6), (196, 10, 58, 5), (232, 31, 46, 4), (404, 14, 66, 6), (120, 38, 50, 4), (452, 36, 40, 4)):
        e = np.hypot((x - cx) / w, (y - cy) / h) + c * 1.7
        m = clean((e < 0.86).astype(float), 2) > 0
        m &= y > 3
        under = m & ~np.roll(m, -2, 0)
        lay(cv, x * 0, [IVORY[3]], m)
        low = clean(((e + (y - cy) / h * 0.35 > 0.55) & (y > cy - 1)).astype(float), 2) > 0
        lay(cv, x * 0, [PAPER[3] if abs(cx - sx) < 160 else IVORY[2]], m & low)
        lay(cv, x * 0, [SKIN[3]], under & (np.abs(cx - sx) < 200))
    # 해
    q = np.hypot(x - sx, y - sy)
    lay(cv, x * 0, [GLOW], (q < sr + 5) & (y > 3))
    lay(cv, x * 0, [FIRE[4]], q < sr + 0.4)


def ridge(cv: Cv, line: np.ndarray, seed: int, cols: list[str], mist: float) -> None:
    """산줄기 한 겹. cols는 볕 든 비탈, 몸, 그늘 골, 발치의 안개. 볕은 왼쪽 위에서 든다"""
    x, y = mesh(BW, BH)
    depth = y - np.round(line)[None]
    slope = np.gradient(line)[None]
    n = fbm(x + depth * 0.7, y * 0.7, 9, 12, seed, 3)
    v = n - np.clip(slope, -0.5, 0.5) * 0.34 - np.clip(depth, 0, 40) * 0.004
    lev = np.where((v > 0.60) | (depth < 1), 0, np.where(v < 0.42, 2, 1))
    lev = np.where(depth + (fbm(x, y, 22, 4, seed + 1, 2) - 0.5) * 9 > mist, 3, lev)
    lay(cv, clean(lev.astype(float), 3), cols, depth >= 0)


def wooded(cv: Cv, line: np.ndarray) -> None:
    """숲으로 덮인 앞산. 둥근 우듬지를 위에서 아래로 겹친다"""
    r = rng(4025)
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [LEAF[1]], (y >= line[None] + 2) & (y < 104))
    blobs = []
    for row in range(5):
        for bx in range(-4, BW + 6, 8):
            px = bx + r.uniform(-3, 3)
            s = r.uniform(3.6, 5.8) + row * 0.3
            blobs.append((px, line[min(max(int(px), 0), BW - 1)] + 3 + row * 6 + r.uniform(-1.5, 1.5), s, s * 0.85, r.uniform(-0.2, 0.06) - row * 0.03))
    foliage(cv, blobs, [LEAF[1], GRASS[1], GRASS[2], GRASS[2], GRASS[3]], 4026, ragged=0.35, cell=(2, 2))


def terraces(cv: Cv, top: np.ndarray) -> None:
    """다랑논. 산비탈을 따라 휜 논배미가 계단처럼 내려온다"""
    x, y = mesh(BW, BH)
    r = rng(4100)
    # 층의 두께는 아래로 올수록 커진다
    share = np.array([0, 1.0, 2.1, 3.4, 4.9, 6.7, 8.8, 11.2])
    share /= share[-1]
    lines = []
    for k, s in enumerate(share):
        wob = (fbm(x[:1] + k * 9, x[:1] * 0, 44, 9, 4110, 2)[0] - 0.5) * 19 * math.sin(math.pi * s) ** 0.8
        line = np.round(top + (102 - top) * s + wob)
        lines.append(np.maximum(line, lines[-1] + 2) if lines else line)
    grainy = fbm(x, y, 5, 1.4, 4120, 2)
    for k in range(len(lines) - 1):
        a, b = lines[k][None], np.maximum(lines[k + 1], lines[k] + 2)[None]
        band = (y >= a) & (y < 103)
        thick = np.maximum(np.round((b - a) * 0.36), 1)
        # 골짜기 안쪽의 얇은 논은 축대 없이 두렁 한 줄만 둔다
        thin = b - a < 4
        riser = band & (y >= b - thick) & ~thin
        # 논배미마다 익은 정도가 다르다
        cuts = np.sort(r.uniform(-20, BW + 20, 6 + (7 - k)))
        plot = np.searchsorted(cuts, x)
        kind = r.random(20)[plot]
        gold = 2.0 + (kind > 0.55) * 1.0 - (grainy < 0.33) + (grainy > 0.70)
        lay(cv, np.clip(gold, 0, 4), [DIRT[2], BRASS[1], DIRT[4], BRASS[2], BRASS[3]], band)
        green = band & (kind < 0.22) & ~thin
        lay(cv, np.clip(gold, 1, 3) - 1, [GRASS[3], GRASS[4], GRASS[5]], green)
        wet = band & (kind > 0.80) & (k > 1) & ~thin
        lay(cv, (fbm(x, y, 12, 1.2, 4130, 2) > 0.52).astype(float), [STEEL[3], PAPER[3]], wet)
        # 논배미 사이의 좁은 두렁
        gap = np.zeros(BW, bool)
        gap[1:] = np.diff(plot[0]) != 0
        lay(cv, x * 0, [GRASS[2]], band & gap[None] & ~thin)
        lay(cv, x * 0, [DIRT[2]], band & thin & (y == b - 1) & (b - a > 2) & (grainy > 0.38))
        lay(cv, x * 0, [BRASS[3]], band & ~wet & ~green & (y == a) & (grainy > 0.4) & ~thin)
        # 받쳐 쌓은 축대
        lay(cv, clean((fbm(x, y, 3, 2, 4140, 1) > 0.5) + 0.0), [ROCK[1], ROCK[2]], riser)
        lay(cv, x * 0, [ROCK[4]], riser & (y == b - thick) & (thick > 2))
        lay(cv, x * 0, [GRASS[2]], riser & (y == b - 1) & (thick > 1))


def hut(cv: Cv, x: int, y: int, w: int, flip: bool = False) -> None:
    """멀리 보이는 초가. (x, y)는 왼쪽 아래"""
    h = round(w * 0.30)
    one = Cv(w + 6, h * 2 + 12)
    by = one.h - 1
    one.rect(3, by - h, w, h, PAPER[1]).rect(3 + w * 2 // 3, by - h, w - w * 2 // 3, h, PAPER[0]).rect(3, by - 1, w, 1, ROCK[2]).rect(3, by - h, w, 1, DIRT[1])
    for px in (3, 3 + w // 3, 3 + w * 2 // 3, 2 + w):
        one.rect(px, by - h, 1, h, DIRT[1])
    one.rect(5 + w // 3, by - h + 2, max(2, w // 4), h - 2, HAIR[0]).rect(5, by - h + 2, max(1, w // 5), max(2, h // 2), FIRE[3])
    # 둥글게 처진 지붕
    X, Y = mesh(one.w, one.h)
    u = (X - one.w / 2 + 0.5) / (one.w / 2)
    top = by - h - h * 1.25 * np.sqrt(np.clip(1 - np.abs(u) ** 2.6, 0, 1)) + 1
    m = (Y >= top) & (Y < by - h + 2)
    lev = 3.6 - u * 1.3 - (Y - top) / h * 1.6 + (fbm(X, Y, 1.5, 4, 4160 + x, 1) - 0.5) * 1.4
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), [DIRT[0], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]], m)
    lay(one, X * 0, [DIRT[0]], m & ~np.roll(m, -1, 0))
    paste_in(cv, one.flip() if flip else one, x - 3, y - one.h + 1)


def smoke(cv: Cv, x: int, y: int, h: int, seed: int) -> None:
    """굴뚝에서 오르는 저녁연기. 오를수록 넓게 번지며 흩어진다"""
    X, Y = mesh(BW, BH)
    t = np.clip((y - Y) / h, 0, 1)
    mid = x + np.sin(t * 7.5 + seed) * 3.4 * t ** 0.6 + t * t * 12
    n = fbm(X, Y, 5, 4, 4180 + seed, 2) - 0.5
    m = (np.abs(X - mid) + n * 7 * t < 0.9 + t * 3.4) & (Y <= y) & (Y > y - h) & (n < 0.36 - t * 0.34)
    m = clean(m.astype(float), 2) > 0
    lay(cv, (X < mid).astype(float), [IVORY[2], IVORY[3]], m)


def trees(cv: Cv, spots_: list[tuple[int, int, float]], seed: int, ramp: list[str], fruit: bool = False) -> None:
    for i, (cx, by, s) in enumerate(spots_):
        cv.rect(cx, round(by - s), max(1, round(s / 6)), round(s), HAIR[1])
        foliage(cv, [(cx - s * 0.3, by - s * 1.1, s * 0.62, s * 0.5, -0.05), (cx + s * 0.4, by - s * 1.0, s * 0.55, s * 0.5, -0.15), (cx + s * 0.05, by - s * 1.5, s * 0.6, s * 0.55, 0.05)], ramp, seed + i * 5, cell=(2, 2))
        if fruit:
            r = rng(seed, i)
            for _ in range(int(s * 1.1)):
                a, d = r.uniform(0, 6.28), r.uniform(0, 0.75) * s
                px, py = round(cx + math.cos(a) * d), round(by - s * 1.25 + math.sin(a) * d * 0.7)
                if 0 <= px < BW and cv.im.getpixel((px, py))[:3] in {tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in ramp}:
                    cv.px(px, py, FIRE[2])


def far_nest(cv: Cv, x: int, y: int) -> None:
    """해를 등지고 선 황새 둥지. (x, y)는 장대의 밑"""
    top = y - 47
    cv.rect(x - 1, top, 4, 48, WOOD[1]).rect(x - 1, top, 1, 48, WOOD[3]).rect(x + 2, top, 1, 48, WOOD[0])
    cv.line([(x - 8, top + 4), (x, top + 13)], WOOD[1], 2).line([(x + 10, top + 4), (x + 2, top + 13)], WOOD[0], 2)
    X, Y = mesh(BW, BH)
    bowl = (np.hypot((X - x - 1) / 19, (Y - top + 3) / 9) < 1) & (Y > top - 4)
    lay(cv, X * 0, [WOOD[0]], bowl)
    twigs(cv, bowl, 4190, 70, (5, 11), lambda a, b: -(a - x) / 60, [WOOD[0], WOOD[1], WOOD[2], WOOD[3], DIRT[2]], lambda a, b: 2.6 - (a - x) / 14 - (b - top) / 5)
    r = rng(4191)
    for k in range(16):
        px = x - 17 + k * 2.4
        cv.line([(round(px), top - 3), (round(px + (px - x) * 0.22 + r.uniform(-1.5, 1.5)), top - 6 - int(r.integers(0, 3)))], WOOD[1 if k % 3 else 2])
    # 책 더미와 비스듬히 꽂힌 담뱃대, 바람에 날리는 흰 깃
    for k, (w, c) in enumerate(((10, BLUE), (9, RED), (8, TEAL))):
        cv.rect(x + 3 + k % 2, top - 6 - k * 3, w, 3, IVORY[2]).rect(x + 3 + k % 2, top - 6 - k * 3, w, 1, c[1]).rect(x + 3 + k % 2, top - 6 - k * 3, 2, 3, c[1])
    cv.line([(x - 6, top - 4), (x - 15, top - 15)], WOOD[1]).rect(x - 17, top - 18, 3, 3, BRASS[1]).px(x - 17, top - 18, BRASS[3])


def flock(cv: Cv) -> None:
    """놀라 날아오르는 참새 떼. 논에서 해 쪽으로 휘어 오르며 멀어질수록 작다"""
    big = [["b...b", "bb.bb", ".bbb.", "..w.."], [".....", ".bbb.", "bbwbb", "b...b"], ["b....", "bb...", ".bbbb", "..wb."]]
    mid = [["b.b", ".b."], [".b.", "b.b"], ["bb.", ".bb"]]
    r = rng(4200)
    seen: list[tuple[float, float]] = []
    for k in range(90):
        t = r.random() ** 0.8
        px = 142 + 140 * t + r.normal(0, 13 + 10 * t)
        py = 82 - 62 * t ** 0.75 + r.normal(0, 7)
        if not (6 < py < 66 and 4 < px < BW - 6) or math.hypot(px - SUN[0], py - SUN[1]) < 24:
            continue
        # 겹치면 새로 보이지 않는다
        if any(abs(px - a) < 8 and abs(py - b) < 6 for a, b in seen):
            continue
        seen.append((px, py))
        if t < 0.42:
            cv.grid(int(px), int(py), big[k % 3], {"b": DIRT[0], "w": PAPER[1]})
        elif t < 0.85:
            cv.grid(int(px), int(py), mid[k % 3], {"b": DIRT[0]})
        else:
            cv.rect(int(px), int(py), 2, 1, HAIR[2])


def bank_line() -> np.ndarray:
    """논물이 끝나고 논바닥이 시작되는 선. 양옆은 앞으로 파고든다"""
    x = np.arange(BW, dtype=float)
    side = np.clip((np.abs(x - 240) - 120) / 110, 0, 1)
    return np.round(106 + side ** 1.5 * 24 + (fbm(x[None], x[None] * 0, 21, 9, 4300, 2)[0] - 0.5) * 7)


def flood(cv: Cv, bank: np.ndarray) -> None:
    """먼 논물. 하늘과 해가 비치고 벼 그루터기가 줄지어 섰다"""
    x, y = mesh(BW, BH)
    wet = (y >= FLOOD_Y) & (y < bank[None])
    d = np.maximum(y - 74, 1)
    u, v = (x - 240) / d * 60, 2600 / d
    glint = fbm(u, v, 19, 1.6, 4310, 2)
    warm = np.exp(-(((x - SUN[0]) / 62) ** 2))
    lev = 1.0 + (glint > 0.66 - warm * 0.16) + (glint > 0.80 - warm * 0.30) - (glint < 0.27)
    lay(cv, clean(np.clip(np.floor(lev), 0, 3)), [NIGHT[3], NIGHT[4], STEEL[3], PAPER[3]], wet)
    # 해가 비친 기둥
    lay(cv, x * 0, [FIRE[4]], wet & (np.abs(x - SUN[0] + (glint - 0.5) * 16) < 9) & ((y + (glint > 0.5)) % 3 < 2))
    rag = np.round((fbm(x, x * 0, 9, 9, 4312, 2) - 0.5) * 5)
    lay(cv, x * 0, [GRASS[2]], wet & (y < FLOOD_Y + rag + 1))
    lay(cv, x * 0, [ROCK[1]], wet & (y == FLOOD_Y + np.maximum(rag, -1) + 1))
    lay(cv, x * 0, [NIGHT[3]], wet & (y == FLOOD_Y + np.maximum(rag, -1) + 2))
    r = rng(4320)
    yy = 101.0
    while yy < 134:
        s = (yy - 74) / 30
        gap = 9 * s + 4
        for i in range(int(BW / gap) + 2):
            px, py = round(i * gap + (yy * 3.7) % gap + r.uniform(-1, 1)), round(yy + r.uniform(-0.6, 0.6))
            if 1 <= px < BW - 3 and py < bank[px] - 2 and abs(px - SUN[0]) > 12:
                k = 1 if s < 1.1 else 2
                cv.rect(px, py - k, k, k + 1, PAPER[0]).px(px, py - k, PAPER[2]).px(px + k, py - k, PAPER[1]).rect(px, py + 1, k, k, NIGHT[3])
        yy += 4.4 * s + 1


def ground(cv: Cv, bank: np.ndarray) -> None:
    """가을걷이가 끝난 마른 논바닥. 벼 그루터기 줄이 멀리 한 점으로 모인다"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    land = y >= bank[None]
    calm = np.clip(1.3 - ((x - 240) / 200) ** 2 - ((y - 176) / 64) ** 2, 0, 1)
    n, g = fbm(u, v, 20, 2.6, 4400, 3), fbm(u, v, 19, 2.0, 4401, 3)
    lev = 1 + (n > 0.60) * 1.0 - (n < 0.36)
    lay(cv, clean(lev, 2), [DIRT[2], DIRT[3], PAPER[0]], land)
    weed = clean(((g + (1 - calm) * 0.11 > 0.69) & land).astype(float), 2) > 0
    lay(cv, clean((n > 0.40) + 0.0, 2), [GRASS[3], GRASS[4]], weed)
    # 물에 젖은 둑
    edge = y - bank[None]
    lay(cv, x * 0, [ROCK[1]], land & (edge < 2))
    lay(cv, x * 0, [DIRT[1]], land & (edge >= 2) & (edge < 4 + n * 4))
    wet = (y >= FLOOD_Y) & ~land
    lay(cv, x * 0, [STEEL[4]], wet & (edge >= -1) & (fbm(x, y, 9, 9, 4402, 1) > 0.45))
    r = rng(4410)
    # 그루터기: 땅 위의 바른 네모 칸. 가운데는 바닥빛에 가깝게 눌러 인물을 가리지 않는다
    for row in range(3, 60):
        d = 9000 / (46 + row * 3.4)
        gy = 52 + d
        if not 104 < gy < BH + 4:
            continue
        s = (gy - 60) / 45
        for col in range(-40, 41):
            px, py = round(240 + col * 13 * d / 100 + r.uniform(-1, 1)), round(gy + r.uniform(-1, 1))
            if not (0 <= px < BW and 0 <= py < BH) or py < bank[px] + 4:
                continue
            c = calm[py, px]
            if r.random() < 0.15 + 0.5 * min(1, c * 1.6):
                continue
            k = max(1, round(s * 0.8))
            tones = (DIRT[2], DIRT[2], DIRT[4]) if c > 0.42 else (DIRT[1], DIRT[4], PAPER[2])
            # 밑동은 모이고 잘린 끝은 벌어진다
            cv.rect(px - k // 2, py, k + 1, 1, tones[0])
            for q in range(-k, k + 1):
                ln = max(1, round(k * 1.4 - abs(q) * 0.4 + r.uniform(-0.5, 0.5)))
                cv.line([(px + round(q * 0.5), py - 1), (px + q, py - ln)], tones[1] if q % 2 else tones[2])
    # 흩어진 지푸라기
    for _ in range(90):
        px, py = int(r.integers(0, BW)), int(r.integers(112, BH - 2))
        if py < bank[px] + 6 or calm[py, px] > 0.75:
            continue
        ln = round((py - 50) / 40 * r.uniform(1.2, 2.6))
        cv.line([(px, py), (px + ln, py + int(r.integers(-1, 2)))], PAPER[0 if calm[py, px] > 0.3 else 1])


def front_rice(cv: Cv, xs: list[tuple[int, int]], seed: int, right: bool) -> None:
    """앞쪽 귀퉁이의 벼. 화면 끝으로 갈수록 높다"""
    r = rng(seed)
    for bx, h in xs:
        for j in range(13):
            q = (j * 5 % 13) / 6 - 1
            leaf(cv, bx + q * 4, 243, q * h * 0.52, h * (0.98 - abs(q) * 0.25) * r.uniform(0.85, 1.05), (GRASS[1], GRASS[3], GRASS[2], GRASS[4])[j % 4], 2)
        for j in range(5):
            out = (-1 if (j + right) % 2 else 1) * h * r.uniform(0.24, 0.42)
            x0, y0 = bx + r.uniform(-3, 3), 243 - h * r.uniform(0.62, 0.82)
            ear = [(x0 + out * t ** 0.8, y0 - h * 0.26 * math.sin(min(t * 2, 1) * math.pi / 2) + h * 0.62 * max(0, t - 0.34) ** 1.5) for t in np.linspace(0, 1, 40)]
            one = Cv(BW, BH)
            one.line([(round(p), round(q)) for p, q in ear], GRASS[4])
            # 낟알을 줄기 양옆에 어긋나게 단다
            for i, (p, q) in enumerate(ear[13:]):
                d = (-1, 1, 0)[i % 3] * (1.5 if i < 22 else 0.6)
                one.rect(round(p + d), round(q), 2, 2, BRASS[2]).px(round(p + d), round(q), BRASS[3]).px(round(p + d) + 1, round(q) + 1, BRASS[1])
            seam(cv, one, BRASS[0])


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    ridge(cv, curve([(0, 40), (50, 30), (100, 42), (160, 34), (214, 48), (262, 44), (316, 54), (360, 45), (410, 32), (450, 40), (480, 34)], 4010, 9), 4011, [STEEL[3], STEEL[2], NIGHT[4], IVORY[2]], 40)
    wooded(cv, curve([(0, 48), (40, 44), (96, 54), (150, 58), (210, 66), (260, 64), (310, 68), (352, 62), (400, 50), (440, 46), (480, 52)], 4020, 6))
    top = curve([(0, 58), (60, 60), (120, 68), (180, 78), (240, 83), (310, 82), (360, 74), (420, 62), (480, 58)], 4030, 3)
    trees(cv, [(8, 64, 13), (30, 66, 10), (150, 78, 9), (163, 80, 7), (356, 79, 8), (372, 77, 11), (468, 63, 13), (448, 64, 9)], 4040, [LEAF[0], LEAF[1], GRASS[2], GRASS[3], GRASS[4]])
    terraces(cv, top)
    # 마을
    trees(cv, [(48, 72, 15)], 4050, [LEAF[0], LEAF[1], GRASS[2], GRASS[4]], fruit=True)
    smoke(cv, 76, 57, 34, 1)
    smoke(cv, 114, 65, 32, 4)
    hut(cv, 58, 75, 24)
    hut(cv, 98, 80, 20, True)
    hut(cv, 30, 84, 22)
    smoke(cv, 424, 58, 32, 2)
    hut(cv, 408, 74, 22, True)
    far_nest(cv, 312, 90)
    flock(cv)
    bank = bank_line()
    flood(cv, bank)
    ground(cv, bank)
    paste_in(cv, scarecrow(line=False), 34, 92)
    paste_in(cv, stack(line=False), 424, 86)
    paste_in(cv, sheaf(line=False), 402, 106)
    front_rice(cv, [(62, 26), (42, 36), (22, 48), (2, 58)], 4501, False)
    front_rice(cv, [(420, 24), (440, 36), (460, 48), (479, 58)], 4502, True)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["######################", "######################", "#####............#####", "####..............####", "##......~~~~.......###", "#......~~~~~~.......##",
        "#......~~==~~........#", "#...##..~==~....##...#", "#...##..........##...#", "##............~~~....#", "##...........~~~~~..##", "###..........~~~~~.###",
        "####.........~~~..####", "######################", "######################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    p = "ricefield_"
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(4900)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"{p}base{r.integers(3)}" if not solid(i, j + 1) else f"{p}face{r.integers(3)}" if not solid(i, j + 2) else f"{p}top{r.integers(2)}"
            elif at(i, j) == "=":
                name = f"{p}ford{r.integers(3)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))
            else:
                name = f"{p}extra{r.integers(2)}" if r.random() < 0.07 else f"{p}floor{r.integers(6)}"
            cv.paste(ts[name], i * T, j * T)
            if not solid(i, j):
                a = np.array(cv.im)
                for on, box in ((solid(i, j - 1), (0, 0, T, 5)), (solid(i - 1, j), (0, 0, 2, T))):
                    if on:
                        ys, xs = slice(j * T + box[1], j * T + box[3]), slice(i * T + box[0], i * T + box[2])
                        a[ys, xs, :3] = (a[ys, xs, :3] * 0.68 + np.array([24, 16, 16]) * 0.32).astype(np.uint8)
                cv.paste(Image.fromarray(a, "RGBA"), 0, 0)
    cut = lambda f, x, y, w, h: Image.open(OUT / f).convert("RGBA").crop((x, y, x + w, y + h))
    put = [("scarecrow", 116, 88), ("stack", 440, 104), ("sheaf", 408, 112), ("sheaf", 92, 236), ("cans", 160, 260), ("rice0", 214, 118), ("rice1", 290, 142), ("rice0", 180, 156),
           ("rice1", 350, 246), ("rice0", 404, 262), ("rice1", 330, 290), ("jige", 60, 150), ("jige", 470, 230), ("scarecrow", 280, 300), ("stack", 110, 306), ("seat", 256, 76)]
    items = [(ps[p + n].im, px - ps[p + n].w // 2, py - ps[p + n].h, py) for n, px, py in put]
    items.append((cut("boss_stork.png", 0, 0, 128, 128), 256 - 64, 100 - 126, 100))
    items += [(cut("heroes_field.png", 0, k * 144, 48, 48), hx - 24, hy - 45, hy) for k, (hx, hy) in enumerate(((228, 164), (204, 206), (180, 222), (228, 222)))]
    items += [(cut("mobs_ricefield.png", 0, k * 48, 48, 48), hx - 24, hy - 45, hy) for k, (hx, hy) in enumerate(((140, 140), (380, 196), (300, 226), (430, 160)))]
    for im, px, py, base in sorted(items, key=lambda q: q[3]):
        if im.width == 48:
            shade_oval(cv, px + 24, base, 20, 6)
        cv.paste(im, px, py)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    cut = lambda f, x, y, w, h: Image.open(OUT / f).convert("RGBA").crop((x, y, x + w, y + h))
    units = [(cut("heroes_battle.png", 0, k * 64, 64, 64), hx - 32, hy - 61, hy) for k, (hx, hy) in enumerate(((198, 152), (206, 212), (138, 138), (144, 196)))]
    if king:
        units += [(cut("boss_stork.png", 0, 0, 128, 128), 330 - 64, 196 - 126, 196)]
        units += [(cut("mobs_ricefield.png", 0, 0, 48, 48), 268 - 24, 216 - 45, 216)]
    else:
        units += [(cut("mobs_ricefield.png", 0, k * 48, 48, 48), hx - 24, hy - 45, hy) for k, hx, hy in ((0, 280, 150), (1, 276, 212), (2, 336, 138), (3, 340, 194), (0, 392, 168))]
    for im, px, py, base in sorted(units, key=lambda q: q[3]):
        shade_oval(cv, px + im.width // 2, base, 26, 8)
        cv.paste(im, px, py)
    return cv


SIZES = {"sheaf": (28, 36), "stack": (52, 52), "scarecrow": (32, 52), "cans": (44, 28), "rice0": (20, 24), "rice1": (20, 24), "jige": (36, 40), "seat": SEAT}


def main() -> None:
    p = "ricefield_"
    ts, ps, back = tiles(), props(), bg()
    want = {f"{p}{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)}
    # 물가의 번호 묶음은 이미 있는 늪과 같아야 한다
    want |= {n.replace("lshore", f"{p}shore") for n in json.loads((SHEETS / "tiles_lake.json").read_text()) if n.startswith("lshore")}
    if want != set(ts):
        raise ValueError(f"빠지거나 남는 타일 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {p + n: s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_ricefield: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_ricefield")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_ricefield"), (pim, "props_ricefield"), (back.im, "bg_ricefield")):
        check(im, n)
    save(tim, "tiles_ricefield.png", tpos)
    save(pim, "props_ricefield.png", ppos)
    save(back.im, "bg_ricefield.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)


if __name__ == "__main__":
    main()
