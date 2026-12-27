"""악어 강(crocriver)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_crocriver.py [미리보기 폴더]
- 출력: public/assets/의 tiles_crocriver·props_crocriver(png)와 bg_crocriver.png, sheets/의 표 두 개
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import cell, over, shade_oval
from place_silkhouse import pleats
from place_snakepit import timber
from region_lake import smooth
from world import (BH, BW, T, alpha, blade, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, pebble, rim, rng,
                   spots, tube)

P = "crocriver_"
NIGHT, STEEL, BLUE, WATER = PAL["night"], PAL["steel"], PAL["blue"], PAL["water"]
GRASS, LEAF, TEAL = PAL["grass"], PAL["leaf"], PAL["teal"]
DIRT, ROCK, HAIR, IVORY, PAPER = PAL["dirt"], PAL["rock"], PAL["hair"], PAL["ivory"], PAL["paper"]
BRASS, FIRE, RED, ROSE, LACQ, FOX, SKIN = PAL["brass"], PAL["fire"], PAL["red"], PAL["rose"], PAL["lacquer"], PAL["fox"], PAL["skin"]
PURPLE = PAL["purple"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
SAND = [ROCK[4], ROCK[5], STEEL[3], IVORY[2], IVORY[3], WHITE]
RIVER = [DIRT[0], BRASS[0], DIRT[2], BRASS[1], PAPER[1], BRASS[3]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
OLDWOOD = [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
ROOT = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def paint(cv: Cv, lev: np.ndarray, ramp: Sequence[str], m: np.ndarray) -> None:
    """단계 값을 다듬어 얹는다"""
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), list(ramp), m)


def bloom(cv: Cv, x: int, y: int, c: tuple[str, str], core: str = BRASS[2]) -> None:
    """손수건에 찍힌 꽃 한 송이"""
    cv.grid(x, y, [".a.", "aob", ".b."], {"a": c[0], "b": c[1], "o": core})


def tear(cv: Cv, x: int, y: int, big: bool = False) -> None:
    """은빛 눈물방울"""
    if big:
        cv.grid(x, y, ["..l..", "..l..", ".llb.", ".wlb.", "wllbb", "wllbb", ".bbk."], {"w": WHITE, "l": STEEL[4], "b": BLUE[4], "k": BLUE[3]})
    else:
        cv.grid(x, y, [".l.", ".l.", "wlb", "lbb", ".b."], {"w": WHITE, "l": STEEL[4], "b": BLUE[4]})


# ---------------------------------------------------------------- 타일

# 바람이 쓸고 간 모래의 잔주름. a 옅은 그늘, l 그 위의 밝은 등
DUNES = [["..aaaa..", "aaa..aaa"], [".aaaaa", "aa...."], ["aaaa...", "..aaaaa"], ["..aaa", "aaa.."], [".aaa.", "a...a"], ["aaaaaa"]]


def floor(var: int) -> Cv:
    """달빛을 받은 고운 모래. 잔주름은 타일 안에서 끝나고 조약돌은 여섯 가운데 둘에만 있다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SAND[3])
    r = rng(7001, var)
    for i, (x, y) in enumerate(spots(7010 + var, (7, 8, 6, 7, 8, 6)[var % 6], 0, T - 3, 5.2)):
        rows = DUNES[(i * 2 + var) % len(DUNES)]
        x = min(x, T - max(map(len, rows)))
        # 푸른 달그늘 사이에 따뜻한 모래 빛을 섞어야 눈밭으로 보이지 않는다
        cv.grid(x, y, [row[::-1] if (i + var) % 2 else row for row in rows], {"a": SAND[2] if i % 3 else SAND[1]})
    for x, y in spots(7030 + var, 6, 1, T - 2, 6):
        cv.px(x, y, SAND[4] if r.random() < 0.4 else SAND[1])
    if var % 6 == 1:
        for x, y, big in ((5, 15, True), (10, 18, False)):
            cv.rect(x + 1, y + (4 if big else 2), 3 if big else 2, 1, SAND[1])
            pebble(cv, x, y, [ROCK[5], ROCK[5], STEEL[3], IVORY[3]], big=big)
    if var % 6 == 4:
        cv.rect(17, 8, 2, 1, SAND[1])
        pebble(cv, 16, 6, [ROCK[3], STEEL[2], STEEL[3], IVORY[3]])
    return cv


def paw(cv: Cv, x: int, y: int) -> None:
    """모래에 눌린 맨발 자국. 발가락 넷과 발바닥"""
    cv.grid(x, y, [".d.d..", "d.d.d.", ".ddd..", "ddddd.", "dddddl", ".lll.."], {"d": SAND[0], "l": SAND[4]})


def extra(var: int) -> Cv:
    cv = floor((2, 9)[var])
    x, y = mesh(T, T)
    if var == 0:
        # 젖은 손수건. 꾹 짠 물이 모래에 배었다
        d = np.hypot((x - 12) / 10.2, (y - 14) / 7.0) + (fbm(x, y, 4, 3, 7050, 2) - 0.5) * 0.5
        lay(cv, x * 0, [SAND[1]], clean((d < 1) + 0.0) > 0)
        one = like(cv)
        one.poly([(3, 11), (8, 5), (14, 7), (20, 8), (21, 12), (17, 18), (11, 17), (6, 19), (5, 14)], IVORY[3])
        one.poly([(14, 7), (20, 8), (21, 12), (17, 18), (13, 13)], STEEL[4])
        one.line([(8, 5), (12, 12), (11, 17)], STEEL[3]).line([(13, 13), (20, 9)], STEEL[3]).line([(3, 11), (8, 5), (14, 7), (20, 8)], ROSE[2]).line([(21, 12), (17, 18), (11, 17), (6, 19)], ROSE[1])
        for px, py in ((5, 10), (12, 8), (13, 14), (7, 14), (17, 11)):
            bloom(one, px, py, (ROSE[2], ROSE[1]))
        lay(cv, x * 0, [HAIR[2]], alpha(one.copy().outline()) & ~alpha(one))
        cv.paste(one, 0, 0)
        return cv.rect(8, 21, 6, 1, STEEL[2]).rect(9, 21, 2, 1, WHITE)
    # 물웅덩이 앞에서 끊긴 발자국. 웅덩이에서는 물거품만 오른다
    for px, py in ((2, 0), (9, 3), (3, 7)):
        paw(cv, px, py)
    d = np.hypot((x - 13) / 8.6, (y - 17) / 5.2) + (fbm(x, y, 5, 4, 7051, 2) - 0.5) * 0.4
    # 물가와 같은 물거품을 둘러야 흙구덩이가 아니라 강물이 든 자리로 보인다
    for limit, c in ((1.22, SAND[1]), (1.02, WHITE), (0.84, DIRT[2]), (0.62, RIVER[1])):
        lay(cv, x * 0, [c], clean((d < limit) + 0.0) > 0)
    return cv.rect(9, 16, 4, 1, RIVER[3]).rect(14, 19, 3, 1, RIVER[3]).px(12, 18, WHITE).px(14, 17, STEEL[4]).px(15, 15, WHITE)


# 물결 한 조각. b 금빛 마루, h 휜 등
WAVES = [["...bbb....", ".hhhhhhhh.", "hh......hh"], ["..hhhh.", "hhh..hh"], ["....hhhh...", ".hhhh..hhhh"], [".hbbh.", "hh..hh"], ["hhhh.", "...hh"]]
# 세로, 가로, 꼴, 색. 앞의 넷은 칸 끝을 넘으므로 세 장이 같다. 늘 되풀이되는 자리라 옅은 색만 쓴다
FLOWS = [(4, 17, 2, 2), (12, 20, 1, 2), (22, 3, 2, 2), (23, 17, 1, 3), (2, 6, 1, 3), (6, 3, 0, 3), (9, 13, 2, 3), (14, 3, 1, 2), (16, 12, 0, 3), (19, 2, 4, 3)]


def water(frame: int) -> Cv:
    """달과 등불이 녹은 금갈색 강. 등이 휜 물결이 옆으로 느리게 흐른다. 곧은 줄을 쓰면 나뭇결로 보인다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, RIVER[1])
    for i, (y, x, k, c) in enumerate(FLOWS):
        if i > 3:
            x += (0, 2, 4)[frame] * (1 if i % 2 else -1)
        for ox in (T, 0, -T) if i < 4 else (0,):
            for oy in (0, -T):
                cv.grid(x + ox, y + oy, WAVES[k], {"h": RIVER[c], "b": BRASS[2]})
    # 은빛 달의 조각은 장마다 하나씩, 서로 먼 자리에서 반짝인다. 둘씩 두면 줄을 선다
    gx, gy = ((15, 5), (4, 12), (18, 20))[frame]
    cv.rect(gx, gy, 4, 1, STEEL[4]).rect(gx + 1, gy, 2, 1, WHITE).px(gx - 1, gy + 1, PAPER[2]).px(gx + 4, gy + 1, PAPER[2])
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 땅과 맞닿은 칸. 둑 없이 비스듬히 잠기는 모래톱에 흰 물거품이 밀려온다.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 물인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    # 굽이는 타일 양 끝에서 0이 되어 이웃과 이어진다
    r, t = rng(7200, sides, nooks), np.arange(T) / e * np.pi
    wob = [np.round(np.sin(2 * t) * r.uniform(-1.4, 1.4) + np.sin(3 * t) * r.uniform(-1.1, 1.1)) for _ in range(4)]
    dist = [y - wob[0][None, :], e - x - wob[1][:, None], e - y - wob[2][None, :], x - wob[3][:, None]]
    depth = np.full((T, T), 99.0)
    for k in range(4):
        if sides >> k & 1:
            # 맞닿은 두 변의 모서리는 크게 둥글린다
            both = 12 - np.hypot(np.maximum(12 - depth, 0), np.maximum(12 - dist[k], 0))
            depth = np.where((depth < 12) & (dist[k] < 12), both, np.minimum(depth, dist[k]))
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    cv = water((sides + nooks) % 3)
    base = np.array(cv.im)
    calm = np.zeros((T, T), bool)
    for c in RIVER[:3]:
        calm |= (base == np.array(rgba(c))).all(2)
    # 얕은 물에는 모래가 비친다
    lay(cv, x * 0, [RIVER[2]], (depth < 11.5) & calm & ((x + y * 3) % 7 < 5))
    lay(cv, x * 0, [PAPER[0]], (depth < 9.2) & calm)
    land = depth < 3
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    # 젖은 모래, 물거품, 거품 아래의 그늘
    lay(cv, x * 0, [SAND[1]], (depth >= 3) & (depth < 5))
    lay(cv, x * 0, [SAND[0]], (depth >= 5) & (depth < 5.9))
    foam = (depth >= 5.9) & (depth < 7.1)
    lay(cv, x * 0, [WHITE], foam)
    lay(cv, x * 0, [STEEL[4]], foam & ((x * 5 + y * 3) % 17 < 6) & (rim(reach=3) > 0.6))
    lay(cv, x * 0, [DIRT[2]], (depth >= 7.1) & (depth < 8.0))
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"{P}shore{sides}_{nooks}" if sides or nooks else f"{P}water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"{P}shore{m}_{c}"] = shore(m, c)
    return out


def ford(var: int) -> Cv:
    """물 위의 디딤: 나룻배에서 뜯은 널빤지, 납작한 바위, 등만 내민 거북 모양 바위"""
    cv = water(var)
    one = like(cv)
    x, y = mesh(T, T)
    if var == 0:
        # 뱃전의 널 셋을 가로대로 묶었다
        for k, (bx, by, bw) in enumerate(((1, 1, 21), (0, 8, 23), (2, 15, 21))):
            p = like(cv)
            m = (x >= bx) & (x < bx + bw) & (y >= by) & (y < by + 7)
            g = fbm(x + k * 13, y + k * 5, 8, 1.5, 7300 + k, 2)
            paint(p, 3.6 - (y - by) / 7 * 0.9 + (g - 0.5) * 2.2, [WOOD[1], WOOD[2], WOOD[3], WOOD[4], WOOD[5]], m)
            p.rect(bx, by, bw, 1, PAPER[2]).rect(bx, by + 6, bw, 1, WOOD[1])
            over(one, p, HAIR[0])
        for rx in (5, 16):
            one.rect(rx - 1, 1, 4, 21, WOOD[1]).rect(rx - 1, 1, 3, 21, WOOD[3]).rect(rx - 1, 1, 1, 21, PAPER[1])
            for j in (4, 11, 18):
                one.rect(rx, j, 2, 2, STEEL[0]).px(rx, j, STEEL[3])
    elif var == 1:
        a = np.arctan2(y - 10.5, x - 11.5)
        edge = 1 + 0.05 * np.sin(a * 5 + 1) + 0.04 * np.sin(a * 3)
        d = (np.abs((x - 11.5) / 11.6) ** 3 + np.abs((y - 10.4) / 10.4) ** 3) ** (1 / 3)
        side = (np.abs((x - 11.5) / 11.6) ** 3 + np.abs((y - 12.4) / 10.4) ** 3) ** (1 / 3) <= edge
        lay(one, x * 0, [STEEL[0]], side)
        n = fbm(x, y, 6, 3.5, 7310, 2)
        paint(one, 2.7 - (x - 11) / 16 - (y - 10) / 13 + (n - 0.5) * 2.4, [STEEL[1], IVORY[0], STEEL[2], IVORY[1], STEEL[3]], d <= edge)
        lay(one, x * 0, [IVORY[2]], (d <= edge) & (d > 0.90) & (x + y < 17))
        one.line([(13, 3), (11, 7), (14, 10), (12, 14)], STEEL[1]).line([(14, 10), (18, 11)], STEEL[1]).line([(14, 3), (12, 7), (15, 10)], STEEL[3])
        one.dots([(4, 14), (5, 14), (5, 15), (18, 16), (17, 17), (18, 17)], LEAF[3]).dots([(4, 15), (6, 15), (19, 17)], LEAF[2])
    else:
        # 여섯 모 등딱지 무늬가 난 바위. 머리와 발처럼 보이는 돌부리가 물 밖으로 나왔다
        green = [TEAL[0], LEAF[1], GRASS[3], GRASS[4], GRASS[5], PAPER[2]]
        limb = like(cv)
        for px, py, rx, ry in ((20, 10.5, 3.6, 3.6), (3.5, 3.5, 3.2, 2.8), (16.5, 2.6, 3, 2.6), (3.5, 18.5, 3.2, 2.8), (16.5, 19.4, 3, 2.6)):
            lay(limb, np.clip(np.floor(2.6 - (x - px + y - py) / 3), 0, 3), [ROCK[3], GRASS[3], GRASS[4], PAPER[2]], np.hypot((x - px) / rx, (y - py) / ry) <= 1)
        # 졸린 눈
        limb.rect(21, 9, 2, 1, HAIR[0]).px(20, 8, HAIR[0])
        one.paste(limb, 0, 0)
        shell = like(cv)
        nx, ny = (x - 9.5) / 9.4, (y - 10.8) / 9.6
        d = np.hypot(nx, ny)
        lev = 3.4 - nx * 1.1 - ny * 1.5
        paint(shell, lev, green, d <= 1)
        inner = np.hypot(nx, ny) < 0.80
        hexa = np.maximum(np.abs(x - 9.5) * 0.87 + np.abs(y - 10.5) * 0.5, np.abs(y - 10.5))
        for m in (np.abs(hexa - 4.3) < 0.55, (d > 0.77) & (d < 0.87)):
            lay(shell, x * 0, [TEAL[0]], m)
        for ang in range(0, 360, 60):
            a = math.radians(ang)
            shell.line([(round(9.5 + math.cos(a) * 5.4), round(10.5 + math.sin(a) * 5)), (round(9.5 + math.cos(a) * 7.8), round(10.5 + math.sin(a) * 8.2))], TEAL[0])
        shell.line([(6, 8), (8, 7), (10, 7)], PAPER[2])
        lay(shell, x * 0, [IVORY[2]], (d <= 1) & (d > 0.90) & (x + y < 13) & inner.__invert__())
        over(one, shell, HAIR[0])
    m = alpha(one)
    # 디딤 둘레에 이는 잔물결. 귀퉁이를 밝게 칠하면 물 한가운데서 네모난 판으로 보인다
    near = alpha(one.copy().outline())
    ring = like(cv)
    lay(ring, x * 0, [INK], near)
    lay(cv, x * 0, [DIRT[2]], alpha(ring.outline()) & ~near & ((x + y * 2) % 7 < 5))
    # 둘레의 물은 그늘진다
    lay(cv, x * 0, [RIVER[0]], near & ~m)
    sh = np.zeros_like(m)
    sh[1:] = m[:-1]
    lay(cv, x * 0, [HAIR[0]], sh & ~m)
    cv.paste(one, 0, 0)
    return cv


def wall_top(var: int) -> Cv:
    """강둑 위의 풀. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[0])
    for i, (x, y) in enumerate(spots(7405 + var, 9, 0, T - 5, 5)):
        cv.grid(x, y, [["..l.", "l.ll", ".ll."], [".l..", ".l.l", "ll.."], ["l...", ".l.l", ".ll."]][i % 3], {"l": GRASS[0] if i % 4 else GRASS[1]})
    for x, y in spots(7415 + var, 4, 1, T - 4, 8):
        cv.rect(x, y, 3, 1, WATER[0])
    return cv


# 강둑의 흙층: 위 끝, 아래 끝, 색
STRATA = [(0, 10, [HAIR[0], ROCK[0], ROCK[1], ROCK[2]]), (10, 19, [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]), (19, 30, [LACQ[1], LACQ[2], SKIN[0], SKIN[1]]),
          (30, 38, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]), (38, 48, [ROCK[1], ROCK[2], ROCK[3], ROCK[4]])]


def grin(cv: Cv) -> None:
    """강둑 구멍 속에서 웃는 입. 눈 둘과 이만 보인다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - 11.5) / 8.6, (y - 15) / 6.6) + (fbm(x, y, 3, 3, 7470, 1) - 0.5) * 0.16
    lay(cv, x * 0, [DIRT[4]], (d < 1.16) & (y < 13))
    lay(cv, x * 0, [LACQ[0]], (d < 1.14) & (y >= 13))
    lay(cv, x * 0, [INK], d < 0.98)
    # 어둠 속이라 눈은 가늘게 뜬 두 줄뿐이다
    for ex in (7, 13):
        cv.grid(ex, 11, [".yyy", "o.ko"] if ex == 7 else ["yyy.", "ok.o"], {"y": BRASS[2], "k": BRASS[3], "o": BRASS[0]})
    # 입꼬리가 올라간 이빨 두 줄
    for i in range(5, 19):
        bend = round((abs(i - 11.5) / 6.5) ** 2 * 3)
        lo = 18 - bend
        cv.rect(i, lo - 1, 1, 2 if i % 2 else 1, IVORY[3])
        if i % 2 == 0:
            cv.px(i, lo + 1, IVORY[2])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 물에 깎여 세로로 골이 진 둑에 흙층이 물결치듯 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(7420, var)
    w = np.clip(np.minimum(x, T - 1 - x) / 5, 0, 1)
    # 골과 등. 칸 끝에서는 모든 번호가 같은 높이다
    knots = [0.1, *r.uniform(-0.9, 0.9, 5), 0.1]
    bulge = np.interp(np.arange(T), np.linspace(0, T, 7), knots)
    light = -np.gradient(bulge)[None, :] * 3.2 + bulge[None, :] * 0.35
    n, g = fbm(x, y, 4, 2.2, 7430 + var, 2) - 0.5, fbm(x, y, 7, 1.2, 7440 + var, 2) - 0.5
    wave = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [0, *r.uniform(-1.8, 1.8, 5), 0]))[None, :]
    seams = [s[0] for s in STRATA]
    for k, (a, b, ramp) in enumerate(STRATA):
        # 두 칸이 만나는 높이를 지나는 층은 굽이치지 않게 아래위 끝만 흔든다
        m = (y >= a + wave) & ((y < b + wave) | (k == len(STRATA) - 1))
        t = y - a - wave
        lev = 2.2 + (light + (n * 1.6 + g * 1.6)) * w * np.clip(np.abs(y - T + 0.5) / 3, 0.15, 1) - np.clip((y - 26) / 22, 0, 1) * 0.5
        lev = np.where(t < 1, lev + 0.9, np.where(b + wave - y <= 1, lev - 1.0, lev))
        paint(cv, lev, ramp, m)
    # 자갈층
    for i, (px, py) in enumerate(spots(7450 + var, 5, 0, T - 5, 4.5)):
        py = 31 + py % 5
        cv.rect(px, py + 2, 3, 1, DIRT[0])
        pebble(cv, px, py, [ROCK[2], ROCK[3], ROCK[5], IVORY[2]] if i % 2 else [ROCK[1], STEEL[1], STEEL[2], STEEL[3]], big=i == 0)
    if var == 1:
        grin(cv)
    else:
        # 드러난 나무뿌리. 위 칸 안에서 끝난다
        for pts in (([(2, 5, 1.7), (9, 8, 1.6), (15, 13, 1.2), (21, 14, 0.9), (22, 18, 0.6)], [(9, 8, 1.0), (8, 14, 0.8), (4, 18, 0.6)], [(15, 13, 0.9), (14, 21, 0.6)]),
                    (), ([(12, 4, 1.6), (13, 10, 1.4), (8, 14, 1.1), (7, 21, 0.6)], [(13, 9, 1.1), (18, 13, 0.9), (17, 20, 0.6)], [(20, 4, 0.9), (21, 10, 0.6)]))[var]:
            one = like(cv)
            tube(one, smooth(pts, 5), [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]], 7460, 0.4)
            lay(cv, x * 0, [HAIR[0]], alpha(one.copy().outline()) & ~alpha(one) & (y < 23))
            cv.paste(one, 0, 0)
    # 위로 덮인 풀. 양 끝 높이를 고정해 이웃 칸과 이어진다
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (3 if (i * 7 + var * 3) % 5 == 0 else (i * 3 + var) % 2)
        cv.rect(i, 0, 1, jag, GRASS[2]).px(i, 0, GRASS[1]).px(i, 1, GRASS[4] if i % 3 else GRASS[5]).px(i, 2, GRASS[3]).px(i, jag - 1, GRASS[1]).px(i, jag, HAIR[0])
    # 발치에 무너져 내린 모래
    foot = [44] + [int(v) for v in r.integers(42, 46, 5)] + [44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, SAND[0] if j == bot[i] else SAND[1] if j < bot[i] + 2 else SAND[3])
    pebble(cv, (15, 4, 9)[var], 43, [ROCK[1], ROCK[3], ROCK[4], IVORY[2]], big=True)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{P}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{P}face{i}"], out[f"{P}base{i}"] = wall_column(i)
    out |= {f"{P}floor{i}": floor(i) for i in range(6)} | {f"{P}extra{i}": extra(i) for i in range(2)}
    out |= {f"{P}water{i}": water(i) for i in range(3)} | {f"{P}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

HULL = [HAIR[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3], DIRT[4], PAPER[2]]
OAR = [DIRT[0], DIRT[2], DIRT[3], DIRT[4], PAPER[2]]
# 손수건의 바탕: 어두운 색부터
KERCHIEFS = ([IVORY[1], IVORY[2], IVORY[3], WHITE], [ROSE[0], ROSE[1], ROSE[2], SKIN[3]], [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], [BRASS[1], FOX[3], PAPER[3], GLOW],
             [TEAL[1], TEAL[2], TEAL[3], WATER[4]], [PURPLE[2], PURPLE[3], PURPLE[4], WHITE])


def sandbed(cv: Cv, cx: float, foot: int, rx: float, tall: float, seed: int) -> None:
    """물건 발치에 쌓인 모래"""
    x, y = mesh(cv.w, cv.h)
    crest = foot - tall * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2, 0, 1)) + (fbm(x, x * 0, 4, 9, seed, 1) - 0.5) * 2
    m = (y >= crest) & (y <= foot) & (np.abs(x - cx) < rx)
    one = like(cv)
    lay(one, np.clip(np.floor((y - crest) / 1.6), 0, 2), [IVORY[3], IVORY[2], ROCK[5]], m)
    over(cv, one)


def bite(cv: Cv, cx: float, cy: float, r: float, inside: str | None) -> None:
    """한입 베어 문 자국. 가장자리가 잇자국대로 우툴두툴하다"""
    x, y = mesh(cv.w, cv.h)
    a = np.arctan2(y - cy, x - cx)
    m = (np.hypot(x - cx, y - cy) < r + np.abs(np.sin(a * 5)) * 1.7) & alpha(cv)
    arr = np.array(cv.im)
    arr[m] = rgba(inside)
    cv.im = Image.fromarray(arr, "RGBA")
    cv.d = Cv(1, 1).d.__class__(cv.im)
    cv.d.fontmode = "1"


def boat() -> Cv:
    """뒤집어 놓은 나룻배. 뱃전에 커다란 잇자국이 났다"""
    cv = Cv(60, 32)
    x, y = mesh(60, 32)
    sandbed(cv, 30, 30, 28, 4, 7501)
    one = like(cv)
    # 뱃머리(왼쪽)는 길게 눕고 고물(오른쪽)은 짧게 선다. 등이 평평해야 흙더미가 아니라 배로 보인다
    xs = np.arange(60)
    top = np.round(np.interp(xs, [1, 6, 12, 18, 25, 40, 47, 53, 58], [25, 21, 16, 12, 10, 10, 12, 17, 24]))[None, :]
    bot = np.round(np.interp(xs, [1, 8, 30, 50, 58], [26, 27, 28, 28, 26]))[None, :]
    t = (y - top) / np.maximum(bot - top, 1)
    m = (x >= 1) & (x <= 57) & (y >= top) & (y <= bot)
    k = t * 4
    grain = fbm(x + np.floor(k) * 17, k * 6, 8, 1.4, 7502, 2) - 0.5
    lev = 5.2 - k * 0.72 - (x - 14) / 60 * 1.3 + grain * 1.8
    lev = np.where((k % 1 < 0.20) & (k > 0.5), 1, lev)
    paint(one, lev, HULL, m)
    # 뱃전의 두툼한 테
    lay(one, np.clip(np.floor((x - 4) / 28), 0, 1), [PAPER[2], DIRT[3]], m & (bot - y < 2.5))
    lay(one, x * 0, [HULL[0]], m & (bot - y >= 2.5) & (bot - y < 3.5))
    # 등줄기를 따라 솟은 용골. 뱃머리에서는 앞으로 휘어 내려온다
    rib = like(cv)
    rib.line([(2, 22), (7, 17), (13, 12), (19, 8), (26, 7), (40, 7), (48, 9), (54, 14), (58, 21)], DIRT[3], 3)
    rib.line([(2, 21), (7, 16), (13, 11), (19, 7), (26, 6), (40, 6)], PAPER[2]).line([(26, 8), (40, 8), (48, 10), (54, 15), (58, 22)], DIRT[1])
    # 덧댄 널
    p = like(cv)
    p.poly([(16, 15), (25, 14), (25, 20), (16, 21)], PAPER[1]).line([(16, 15), (25, 14)], PAPER[3]).line([(17, 18), (24, 17)], PAPER[0])
    p.dots([(17, 16), (24, 15), (17, 20), (24, 19)], STEEL[0])
    over(one, p, HAIR[0])
    over(cv, one)
    over(cv, rib)
    # 등을 통째로 베어 문 잇자국. 구멍으로 두면 문처럼 보인다
    whole = alpha(cv)
    bite(cv, 41, 5, 7.0, None)
    lost = whole & ~alpha(cv)
    edge = np.zeros_like(lost)
    edge[1:] |= lost[:-1]
    edge[:, 1:] |= lost[:, :-1]
    edge[:, :-1] |= lost[:, 1:]
    lay(cv, x * 0, [PAPER[3]], edge & alpha(cv))
    return ink(cv)


def oar(cv: Cv, a: tuple[float, float], b: tuple[float, float], half: float, band: list[str], chew: bool = False) -> None:
    """a는 자루 끝, b는 날 끝. 날에 띠를 칠했다"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    timber(one, a, b, 1.5, OAR, 7510 + int(a[0]), grain=0.4)
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    t, s = (x - a[0]) * ux + (y - a[1]) * uy, (x - a[0]) * -uy + (y - a[1]) * ux
    blade_ = 17.0
    v = (t - (ln - blade_)) / blade_
    wide = half * np.clip(np.sin(np.clip(v * 0.80 + 0.12, 0, 1) * np.pi) ** 0.55, 0, 1)
    m = (v >= 0) & (v <= 1) & (np.abs(s) <= wide)
    lit = s * (1 if -uy > 0 else -1) / half
    lay(one, np.clip(np.floor(2.6 - lit * 1.7), 0, 4), OAR, m)
    lay(one, np.clip(np.floor(1.5 - lit * 1.4), 0, 2), band, m & (v > 0.40) & (v < 0.72))
    lay(one, x * 0, [OAR[1]], m & (np.abs(s) < 0.6) & (v < 0.36))
    if chew:
        bite(one, b[0] + 5, b[1] + 6, 4.4, None)
    over(cv, one)


def oars() -> Cv:
    """사람은 없고 노만 남았다. 셋을 밧줄로 묶어 세웠다"""
    cv = Cv(42, 54)
    sandbed(cv, 21, 52, 15, 4, 7511)
    oar(cv, (30, 49), (7, 7), 5.0, [BLUE[1], BLUE[2], BLUE[3]])
    oar(cv, (11, 49), (35, 8), 5.0, [RED[0], RED[1], RED[2]], True)
    oar(cv, (20, 51), (21, 2), 5.0, [TEAL[1], TEAL[2], TEAL[3]])
    one = like(cv)
    for j in range(3):
        one.line([(16, 29 + j * 2), (26, 28 + j * 2)], PAPER[2 if j < 2 else 1]).line([(16, 30 + j * 2), (26, 29 + j * 2)], DIRT[2])
    one.line([(25, 33), (28, 37), (27, 41)], PAPER[2]).line([(23, 34), (24, 39)], PAPER[1])
    over(cv, one)
    return ink(cv)


def kerchief(cv: Cv, x0: int, y0: int, w: int, h: int, k: int, seed: int, drip: bool = True) -> None:
    """줄에 널린 젖은 손수건. 아래가 무겁게 처지고 물이 떨어진다"""
    x, y = mesh(cv.w, cv.h)
    ramp = KERCHIEFS[k]
    one = like(cv)
    r = rng(seed)
    low = y0 + h + np.sin((x - x0) / w * np.pi * 2 + r.uniform(0, 6)) * 1.6
    pinch = np.clip((y - y0) / h, 0, 1)
    m = (x >= x0 + 1.4 * np.sin(pinch * np.pi)) & (x < x0 + w - 1.4 * np.sin(pinch * np.pi)) & (y >= y0) & (y < low)
    fold = pleats((x - x0) + pinch * 1.5, seed, 5)
    lay(one, np.clip(np.floor(0.7 + fold * 2.9 - pinch * 0.4), 0, 3), ramp, m)
    trim = ROSE[1] if k == 0 else IVORY[3] if k != 3 else RED[2]
    lay(one, x * 0, [trim], m & (low - y <= 2.2) & (low - y > 1.0))
    pet = {0: (ROSE[2], ROSE[1]), 1: (IVORY[3], IVORY[2]), 2: (WHITE, IVORY[2]), 3: (RED[3], RED[2]), 4: (IVORY[3], TEAL[1]), 5: (BRASS[3], BRASS[2])}[k]
    for i, (px, py) in enumerate(((2, 4), (w - 5, 8), (3, h - 6))):
        if py + 5 < h:
            bloom(one, x0 + px, y0 + py, pet, BRASS[2] if k != 3 else IVORY[3])
    over(cv, one)
    if drip:
        cv.px(x0 + w // 2, y0 + h + 3, STEEL[4]).px(x0 + w // 2, y0 + h + 4, BLUE[4])


def hankies() -> Cv:
    """젖은 손수건을 널어 둔 빨랫줄"""
    cv = Cv(60, 42)
    x, y = mesh(60, 42)
    for px in (5, 54):
        sandbed(cv, px, 40, 5, 3, 7520 + px)
        one = like(cv)
        timber(one, (px, 4), (px, 38), 1.8, OLDWOOD[1:], 7521 + px, grain=0.6)
        over(cv, one)
    # 눈물이 고인 자리
    lay(cv, np.clip(np.floor((np.hypot((x - 30) / 20, (y - 38) / 2.4)) * 2), 0, 1), [STEEL[4], STEEL[3]], np.hypot((x - 30) / 20, (y - 38) / 2.4) < 1)
    line = [(round(px), round(8 + 3.4 * math.sin((px - 5) / 49 * math.pi))) for px in range(5, 55)]
    for i, (px, w, h, k) in enumerate(((8, 11, 19, 0), (20, 9, 15, 2), (30, 10, 20, 1), (41, 11, 16, 3))):
        kerchief(cv, px, line[px - 5 + w // 2][1], w, h, k, 7525 + i)
    cv.line(line, HAIR[1])
    cv.line([(a, b - 1) for a, b in line], PAPER[2])
    for px, w in ((8, 11), (20, 9), (30, 10), (41, 11)):
        for q in (px + 1, px + w - 3):
            b = line[q - 5][1]
            cv.rect(q, b - 3, 2, 5, INK).rect(q, b - 2, 1, 3, FOX[3]).px(q + 1, b - 1, FOX[1])
    for px in (5, 54):
        cv.rect(px - 2, 6, 5, 2, PAPER[1]).rect(px - 2, 7, 5, 1, DIRT[2])
    return ink(cv)


def jar(cv: Cv, cx: float, foot: float, rx: float, ry: float, ramp: Sequence[str], seed: int) -> None:
    """눈물이 찰랑이는 항아리. 배에 눈물방울을 그렸다"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    cy = foot - ry * 0.86
    nx, ny = (x - cx) / rx, (y - cy) / ry
    m = (np.hypot(nx, ny) < 1) & (y <= foot)
    lev = len(ramp) * (0.55 - nx * 0.36 - ny * 0.30) + (fbm(x, y, 4, 4, seed, 1) - 0.5) * 0.8
    paint(one, lev, ramp, m)
    neck = cy - ry * 0.84
    a = rx * 0.66
    lay(one, np.clip(np.floor((0.62 - nx * 0.5) * len(ramp)), 0, len(ramp) - 1), list(ramp), (np.abs(x - cx) < a) & (np.abs(y - neck) < 2.4))
    # 아가리에 볼록하게 찬 물
    e = np.hypot((x - cx) / (a + 1), (y - neck + 2) / 2.3)
    lay(one, x * 0, [ramp[-1]], e < 1)
    lay(one, np.clip(np.floor((x - cx) / a * 1.5 + 1.5), 0, 2), [STEEL[4], BLUE[4], BLUE[3]], np.hypot((x - cx) / (a - 1), (y - neck + 2) / 1.4) < 1)
    over(cv, one)


def urn() -> Cv:
    """눈물을 받아 둔 항아리 셋. 넘칠 듯 찼다"""
    cv = Cv(44, 40)
    x, y = mesh(44, 40)
    lay(cv, x * 0, [STEEL[3]], np.hypot((x - 22) / 20, (y - 36) / 2.6) < 1)
    jar(cv, 30, 36, 10.5, 11, [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 7541)
    jar(cv, 13, 37, 10, 9.6, [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE], 7542)
    jar(cv, 35, 38, 6, 5.8, [LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[3]], 7543)
    # 흰 항아리의 푸른 눈물 그림
    cv.grid(11, 26, ["..b..", "..b..", ".bbb.", "bblbb", "bbbbb", ".bbb."], {"b": BLUE[2], "l": BLUE[4]})
    tear(cv, 28, 2, True)
    cv.line([(20, 22), (21, 26), (20, 29)], STEEL[4]).px(21, 27, BLUE[4])
    return ink(cv)


def lamp(k: int, line: bool = True) -> Cv:
    """나루터 말뚝에 건 눈물 모양 유리등. 두 장의 밝기가 다르다"""
    cv = Cv(24, 50)
    x, y = mesh(24, 50)
    sandbed(cv, 8, 48, 7, 4, 7551)
    one = like(cv)
    timber(one, (7, 4), (7, 46), 2.4, OLDWOOD[1:], 7552, grain=0.8)
    one.rect(5, 38, 5, 1, TEAL[1]).rect(5, 40, 5, 4, LEAF[1]).dots([(5, 40), (6, 41), (8, 40)], LEAF[3])
    over(cv, one)
    one = like(cv)
    timber(one, (5, 9), (19, 7), 1.4, OLDWOOD[1:], 7553, grain=0.4)
    over(cv, one)
    one = like(cv)
    one.rect(4, 13, 7, 2, PAPER[2]).rect(4, 14, 7, 1, DIRT[2]).rect(4, 16, 7, 2, PAPER[1]).rect(4, 17, 7, 1, DIRT[1])
    over(cv, one)
    # 유리등: 위는 뾰족하고 아래가 둥글다
    s = like(cv)
    cx, cy = 16, 22
    s.rect(cx, 9, 1, 4, STEEL[3])
    t = np.clip((y - 13) / 9, 0, 1)
    m = np.where(y < cy, np.abs(x - cx) <= 6.2 * t**1.25, np.hypot(x - cx, y - cy) <= 6.2)
    m &= y >= 13
    d = np.hypot((x - cx) / 6.2, (y - cy - 0.5) / 7.5)
    paint(s, np.clip(4.7 - d * (3.0 if k == 0 else 4.1), 0, 4), [FOX[1], FIRE[2], FIRE[3], BRASS[3], FIRE[4]], m)
    lay(s, x * 0, [WHITE], np.hypot((x - cx) / (2.3 - k * 0.6), (y - cy - 1) / (3.4 - k * 0.8)) < 1)
    s.rect(cx - 5, 28, 11, 2, BRASS[1]).rect(cx - 5, 28, 6, 1, BRASS[3]).rect(cx, 30, 1, 3, RED[2]).px(cx, 33, RED[1])
    s.rect(cx - 1, 12, 3, 2, BRASS[2]).px(cx - 1, 12, BRASS[3])
    over(cv, s)
    if k == 0:
        for px, py in ((8, 21), (23, 20), (22, 28)):
            cv.px(min(px, 22), py, FIRE[4])
    return ink(cv) if line else cv


def towels() -> Cv:
    """목욕탕 나무통에 담긴 수건과 바가지"""
    cv = Cv(40, 32)
    x, y = mesh(40, 32)
    # 돌돌 만 수건 셋
    for i, (cx, cy, k) in enumerate(((10, 8, 1), (26, 8, 2), (18, 6, 0))):
        one = like(cv)
        ramp = KERCHIEFS[k]
        m = (np.abs(x - cx) < 5.2) & (y >= cy) & (y < 22)
        lay(one, np.clip(np.floor(2.7 - (x - cx) / 4), 0, 3), ramp, m)
        d = np.hypot(x - cx, (y - cy) / 0.62)
        lay(one, np.clip(np.floor(3.4 - (d % 2.6 < 1.0) * 1.9), 0, 3), ramp, d < 5.4)
        lay(one, x * 0, [ramp[0]], m & (np.abs(y - cy - 7) < 0.6))
        over(cv, one)
    # 테를 두른 나무통
    one = like(cv)
    m = (y >= 15) & (y <= 29) & (np.abs(x - 18) < 15.6 - (y - 15) * 0.16)
    stave = np.floor((np.arcsin(np.clip((x - 18) / 15.6, -1, 1)) / np.pi + 0.5) * 9)
    edge = (np.arcsin(np.clip((x - 18) / 15.6, -1, 1)) / np.pi + 0.5) * 9 % 1 < 0.14
    lev = 3.4 - (x - 14) / 11 + (stave % 2) * 0.4 + (fbm(x + stave * 9, y, 1.6, 6, 7561, 2) - 0.5) * 1.6
    paint(one, np.where(edge, lev - 1.5, lev), WOOD, m)
    lay(one, x * 0, [PAPER[2]], m & (y < 16) & (x < 26))
    for hy in (18, 25):
        lay(one, np.clip(np.floor(3 - (x - 10) / 9), 0, 3), [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], m & (y >= hy) & (y < hy + 2))
    over(cv, one)
    # 기대 놓은 바가지
    one = like(cv)
    timber(one, (28, 24), (37, 9), 1.7, [FOX[0], FOX[1], FOX[2], FOX[3], GLOW], 7562, grain=0.2)
    d = np.hypot((x - 28.5) / 7.8, (y - 23.5) / 6.6)
    lay(one, np.clip(np.floor(3.2 - (x - 28 + y - 23) / 5), 0, 4), [FOX[0], FOX[1], FOX[2], FOX[3], GLOW], d < 1)
    lay(one, np.clip(np.floor(1.4 + (x - 28 + y - 22) / 7), 0, 2), [HAIR[1], DIRT[0], DIRT[1]], np.hypot((x - 28.2) / 5.4, (y - 22.5) / 4.3) < 1)
    lay(one, np.clip(np.floor(1 - (x - 28) / 6), 0, 1), [BLUE[4], STEEL[4]], np.hypot((x - 28.2) / 4.6, (y - 24) / 2.4) < 1)
    over(cv, one)
    return ink(cv)


SEAT = (160, 142)


def patchwork(cv: Cv, m: np.ndarray, u: np.ndarray, v: np.ndarray, seed: int, fold: float, dim: np.ndarray | float, size: int = 15) -> None:
    """건너온 이들의 손수건을 이어 붙인 천. u, v는 천 위의 자리, dim은 그늘"""
    i, j = np.floor(u / size).astype(int), np.floor(v / size).astype(int)
    pick = np.array([[0, 1, 4, 3, 2, 0], [2, 3, 0, 5, 0, 1], [5, 0, 2, 1, 3, 4]])
    kind = pick[j % 3, (i + j // 3) % 6]
    fu, fv = u - i * size, v - j * size
    lev = np.clip(np.floor(0.9 + pleats(u, seed, fold) * 2.7 - dim), 0, 3)
    hem = np.minimum(np.minimum(fu, size - fu), np.minimum(fv, size - fv))
    for k, ramp in enumerate(KERCHIEFS):
        lay(cv, lev, ramp, m & (kind == k))
        # 꽃무늬. 손수건마다 가운데 한 송이와 네 귀의 점
        pet = (ROSE[1], RED[2], IVORY[3], RED[2], IVORY[3], BRASS[3])[k]
        du, dv = fu - size / 2, fv - size / 2
        petals = (np.hypot(du, dv) < 2.0 + 1.2 * np.abs(np.cos(np.arctan2(dv, du) * 2))) & (np.hypot(du, dv) > 1.0)
        dots = (np.abs(np.abs(du) - size * 0.31) < 0.6) & (np.abs(np.abs(dv) - size * 0.31) < 0.6)
        lay(cv, u * 0, [pet], m & (kind == k) & (petals | dots) & (lev > 0))
        lay(cv, u * 0, [BRASS[2]], m & (kind == k) & (np.hypot(du, dv) <= 1.0) & (lev > 0))
    lay(cv, u * 0, [ROSE[0]], m & (hem < 0.8) & ((np.floor(u + v) % 4) < 3))


def hull(cv: Cv, x0: float, x1: float, rail: tuple[float, float], keel: float, seed: int, dim: float = 0.0) -> None:
    """옆에서 본 나룻배. rail은 가운데와 양 끝의 뱃전 높이"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    u = (2 * x - x0 - x1) / (x1 - x0)
    top = rail[0] + (rail[1] - rail[0]) * np.abs(u) ** 3.2
    bot = keel - (keel - rail[1] - 7) * np.clip((np.abs(u) - 0.55) / 0.45, 0, 1) ** 2.2
    m = (np.abs(u) <= 1) & (y >= top) & (y <= bot)
    t = (y - top) / np.maximum(bot - top, 1)
    k = t * 3.4
    grain = fbm(x + np.floor(k) * 23, k * 6 + 40, 11, 1.4, seed, 2) - 0.5
    lev = 4.7 - k * 0.75 - (x - x0) / (x1 - x0) * 1.0 + grain * 2.4 - dim
    lev = np.where((k % 1 < 0.13) & (k > 0.5), lev - 1.7, lev)
    paint(one, lev, HULL, m)
    lay(one, np.clip(np.floor(x / cv.w * 2 + dim), 0, 2), [PAPER[2], DIRT[4], DIRT[3]], m & (y - top < 2.4))
    lay(one, x * 0, [HULL[1]], m & (y - top >= 2.4) & (y - top < 3.5))
    over(cv, one)


def seat() -> Cv:
    """나룻배 둘을 엮은 침상에 손수건을 이어 붙인 휘장. 왕이 넓게 엎드리므로 볼거리는 위와 양 끝에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = 79.5
    # 모래섬과 물거품
    d = np.hypot((x - mid) / 78, (y - 131) / 9)
    lay(cv, np.clip(np.floor((d - 0.9) * 24), 0, 1), [ROCK[5], WHITE], (d < 0.985))
    lay(cv, np.clip(np.floor((y - 124) / 5), 0, 1), [IVORY[3], IVORY[2]], d < 0.90)
    # 뒤 휘장: 눈물에 젖어 아래로 갈수록 짙다
    back = (np.abs(x - mid) < 55) & (y > 21) & (y < 116)
    sag = 3.0 * np.sin((x - mid) / 55 * np.pi) ** 2
    patchwork(cv, back, x - mid + 60 + np.sin(y / 15) * 1.6, y - 20 + sag, 7601, 10, 0.7 + np.clip((y - 40) / 40, 0, 1) * 1.1 + np.clip((np.abs(x - mid) - 34) / 22, 0, 1) * 0.9)
    lay(cv, x * 0, [PURPLE[0]], back & (y < 27))
    # 노를 세운 기둥 둘
    for px in (23, 136):
        one = like(cv)
        timber(one, (px, 20), (px, 118), 3.0, OAR, 7605 + px, grain=0.5)
        for b in (40, 90):
            for j in range(3):
                one.rect(px - 3, b + j * 3, 7, 2, PAPER[2]).rect(px - 3, b + j * 3 + 1, 7, 1, DIRT[2])
        over(cv, one)
    # 뒤쪽 배
    hull(cv, 12, 147, (104, 82), 124, 7610, 1.1)
    # 침상의 널과 이부자리
    one = like(cv)
    one.poly([(22, 106), (137, 106), (146, 116), (13, 116)], OLDWOOD[4])
    for i in range(30, 140, 13):
        one.line([(i, 106), (round(mid + (i - mid) * 1.14), 116)], OLDWOOD[2])
    over(cv, one)
    one = like(cv)
    a = np.abs((x - mid) / 50)
    m = (a < 1) & (np.abs(y - 105) < 7 * np.sqrt(np.clip(1 - a**6, 0, 1)))
    paint(one, 3.1 - (y - 105) / 4.5 + pleats(x, 7612, 12) * 0.8, [ROSE[0], ROSE[1], ROSE[1], ROSE[2], SKIN[3]], m)
    for px in range(36, 126, 11):
        bloom(one, px, 101 + (px // 11) % 2 * 4, (IVORY[3], IVORY[2]))
    over(cv, one)
    # 앞쪽 배. 양 끝이 높이 들려 왕의 양옆으로 나온다
    hull(cv, 2, 157, (113, 66), 136, 7620)
    for px in (44, 79, 114):
        one = like(cv)
        for j in range(3):
            one.line([(px + j * 3, 107), (px + j * 3 + 2, 121)], PAPER[2]).line([(px + j * 3 + 1, 107), (px + j * 3 + 3, 121)], DIRT[2])
        over(cv, one, HAIR[0])
    # 앞으로 걷어 묶은 휘장
    for flip in (False, True):
        one = like(cv)
        inner = np.interp(y, [18, 34, 52, 66, 74, 86, 104], [66, 52, 38, 29, 26, 31, 34])
        outer = np.interp(y, [18, 34, 52, 66, 74, 86, 104], [12, 10, 11, 14, 17, 13, 10])
        m = (x >= outer) & (x <= inner) & (y >= 18) & (y < 104 - ((x * 0.7) % 7 < 3) * 2)
        s = (x - outer) / (inner - outer)
        lev = 0.3 + pleats(s * 46 + y * 0.10, 7630 + flip, 9) * 3.7 - (y > 78) * 0.4 - s * 0.5
        lay(one, np.clip(np.floor(lev), 0, 3), [STEEL[2], STEEL[3], IVORY[3], WHITE], m)
        lay(one, x * 0, [ROSE[1]], m & (inner - x < 3) & (inner - x >= 1))
        for px, py in ((24, 32), (40, 28), (18, 46), (30, 44), (20, 60), (18, 88), (27, 95)):
            bloom(one, px, py, (ROSE[2], ROSE[1]))
        over(cv, one.flip() if flip else one)
        one = like(cv)
        # 나비매듭으로 묶은 붉은 끈
        one.poly([(20, 74), (17, 88), (20, 87), (22, 89), (23, 74)], RED[1]).line([(20, 75), (18, 87)], RED[2])
        one.poly([(22, 74), (27, 86), (29, 83), (25, 73)], RED[1]).line([(24, 74), (28, 83)], RED[2])
        over(cv, one.flip() if flip else one)
        for pts in ([(21, 73), (11, 67), (10, 76), (13, 78)], [(22, 73), (32, 67), (33, 76), (30, 78)]):
            one = like(cv)
            one.poly(pts, RED[2]).line(pts[1:3], RED[3]).line([pts[0], ((pts[0][0] + pts[2][0]) // 2, 74)], RED[0])
            over(cv, one.flip() if flip else one)
        one = like(cv)
        one.rect(19, 70, 6, 6, RED[2]).rect(19, 70, 5, 1, RED[3]).rect(19, 75, 6, 1, RED[1])
        over(cv, one.flip() if flip else one)
    # 처마처럼 널린 젖은 손수건
    for i, (px, k, ln) in enumerate(((13, 1, 13), (30, 3, 16), (47, 2, 14), (64, 0, 17), (81, 1, 15), (98, 4, 17), (115, 0, 14), (132, 5, 15))):
        one = like(cv)
        ww = 16
        tip = 17 + ln * (1 - np.abs((x - px - ww / 2 + 0.5) / (ww / 2)))
        m = (x >= px) & (x < px + ww) & (y >= 16) & (y <= tip)
        lay(one, np.clip(np.floor(3.1 - (x - px) / 7 - (y - 16) / 14), 0, 3), KERCHIEFS[k], m)
        lay(one, x * 0, [ROSE[1] if k in (0, 3) else IVORY[3]], m & (tip - y < 1.6))
        bloom(one, px + 7, 20, (IVORY[3], IVORY[2]) if k in (1, 2, 4, 5) else (RED[3], RED[2]))
        over(cv, one)
        if i % 2:
            cv.px(px + 7, 17 + ln + 3, WHITE).px(px + 7, 17 + ln + 4, BLUE[4])
    one = like(cv)
    timber(one, (4, 15), (155, 15), 2.6, OAR, 7640, grain=0.5)
    for px in (20, 133):
        for j in range(3):
            one.rect(px + j * 2, 12, 1, 6, PAPER[2] if j % 2 == 0 else DIRT[1])
    over(cv, one)
    # 엇갈린 노와 은빛 눈물 보석
    for flip in (False, True):
        one = like(cv)
        oar(one, (100, 22), (55, 5), 4.4, [BLUE[1], BLUE[2], BLUE[3]] if flip else [RED[0], RED[1], RED[2]])
        over(cv, one.flip() if flip else one)
    one = like(cv)
    t = np.clip((y - 1) / 14, 0, 1)
    m = np.where(y < 15, np.abs(x - mid) <= 8.4 * t**1.3 + 0.4, np.hypot(x - mid, y - 15) <= 8.6) & (y >= 1)
    lev = 3.4 - (x - mid) / 7.5 - (y - 15) / 10
    paint(one, lev, [BLUE[2], BLUE[3], BLUE[4], STEEL[4], WHITE], m)
    lay(one, x * 0, [WHITE], np.hypot((x - mid + 3.4) / 1.6, (y - 14) / 3.4) < 1)
    lay(one, x * 0, [STEEL[4]], m & (np.hypot(x - mid, y - 15) > 6.6) & (x + y > 98))
    over(cv, one)
    # 뱃머리와 고물에 건 등
    for flip in (False, True):
        cv.im.alpha_composite((lambda q: q.flip() if flip else q)(lantern_small(w, h)).im)
    # 눈물 항아리
    for cx, foot, rx, ry, ramp in ((146, 139, 9, 9, KERCHIEFS[2]), (131, 140, 6.5, 6.5, KERCHIEFS[0]), (13, 139, 9.5, 9.5, KERCHIEFS[0]), (29, 140, 6, 6, KERCHIEFS[1])):
        jar(cv, cx, foot, rx, ry, ramp, 7650 + cx)
    cv.grid(11, 129, ["..b..", ".bbb.", "bblbb", "bbbbb", ".bbb."], {"b": BLUE[2], "l": BLUE[4]})
    return ink(cv)


def lantern_small(w: int, h: int) -> Cv:
    """침상 끝에 매단 작은 눈물 등"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cv.rect(6, 16, 1, 22, HAIR[1])
    one = like(cv)
    t = np.clip((y - 36) / 9, 0, 1)
    m = np.where(y < 45, np.abs(x - 6.5) <= 5 * t**1.2, np.hypot(x - 6.5, y - 45) <= 5) & (y >= 36)
    paint(one, 4.6 - np.hypot(x - 6.5, y - 46) / 5.4 * 3, [FOX[1], FIRE[2], FIRE[3], BRASS[3], FIRE[4]], m)
    one.rect(6, 44, 2, 4, WHITE).rect(3, 50, 8, 2, BRASS[1]).rect(3, 50, 4, 1, BRASS[3]).rect(6, 52, 1, 4, RED[2])
    lay(cv, x * 0, [INK], alpha(one.copy().outline()) & ~alpha(one))
    return cv.paste(one, 0, 0)


def props() -> dict[str, Cv]:
    out = {"boat": boat(), "oars": oars(), "hankies": hankies(), "urn": urn(), "lamp0": lamp(0), "lamp1": lamp(1), "towels": towels(), "seat": seat()}
    return {P + n: c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

SHORE_Y = 80
MOON = (238, 45, 33)


def bank_line() -> np.ndarray:
    """가까운 물가. 가운데는 뒤로 물러나고 양옆은 앞으로 파고든다"""
    x, _ = mesh(BW, BH)
    side = np.clip((np.abs(x - 240) - 90) / 150, 0, 1)
    return np.round(126 + side**1.3 * 10 + (fbm(x, x * 0, 21, 9, 7701, 2) - 0.5) * 5)


def sky(cv: Cv) -> None:
    """비가 막 갠 하늘. 찢어진 구름의 가장자리가 은빛이고 강 가까이는 등불 빛에 누렇다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 9, 7710, 3)
    near = np.hypot((x - MOON[0]) / 1.9, y - MOON[1])
    lev = np.interp(near + (n - 0.5) * 34, [0, 34, 52, 78, 130], [4.2, 3.4, 2.5, 1.6, 0.7])
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2]])
    # 강 위의 누런 기운
    w = (y - 52) / 26 + (n - 0.5) * 1.1
    lay(cv, np.clip(np.floor(w * 3), 0, 2), [HAIR[2], ROCK[3], PAPER[0]], clean((w > 0.12) + 0.0, 2) > 0)
    # 구름 두 겹. 위쪽 등에만 달빛이 앉는다
    for k, (cy, thick, seed) in enumerate(((22, 9, 7711), (50, 6, 7713))):
        c = fbm(x, y * 1.0 + k * 30, 58, 6.5, seed, 3)
        line = c - np.abs(y - cy) / (thick * 4.0) - np.clip(1 - np.abs(x - MOON[0]) / 64, 0, 1) * 0.55
        m = clean((line > 0.34) + 0.0, 3) > 0
        # 구름 등에서 배로 내려가며 어두워진다. 달에서 멀수록 한 단계씩 가라앉는다
        deep = np.cumsum(m, 0) - np.maximum.accumulate(np.where(m, 0, np.cumsum(m, 0)), 0)
        lit = 5.0 - deep * 0.42 - np.abs(x - MOON[0]) / 85 + (fbm(x, y, 11, 3, seed + 1, 2) - 0.5) * 2.4
        lay(cv, clean(np.clip(np.floor(lit), 0, 4), 2), [NIGHT[2], STEEL[0], STEEL[1], STEEL[2], STEEL[3]], m & (y > 3))
    r = rng(7715)
    for _ in range(60):
        px, py = int(r.integers(4, BW - 4)), int(r.integers(5, 50))
        if near[py, px] > 60 and cv.im.getpixel((px, py))[:3] == rgba(NIGHT[1])[:3]:
            cv.px(px, py, STEEL[4] if r.random() < 0.4 else NIGHT[4])
    # 달
    mx, my, mr = MOON
    d = np.hypot(x - mx, y - my)
    lay(cv, x * 0, [STEEL[3]], d < mr + 2.5)
    lay(cv, x * 0, [STEEL[4]], d < mr + 0.5)
    lay(cv, np.clip(np.floor((x - mx + y - my) / 26 + 0.5), 0, 1), [WHITE, IVORY[3]], d < mr - 1)
    for px, py, rx, ry in ((-17, -10, 8, 5), (-6, -21, 5, 3), (19, 12, 7, 5), (-22, 6, 4, 3), (24, -4, 4, 5)):
        lay(cv, x * 0, [STEEL[4]], (np.hypot((x - mx - px) / rx, (y - my - py) / ry) < 1) & (d < mr - 2))


def far_bank(cv: Cv) -> None:
    """건너편. 낮은 산과 갯버들 숲, 희게 드러난 모래톱"""
    x, y = mesh(BW, BH)
    for seed, base, tall, cols in ((7721, 68, 15, [NIGHT[2], HAIR[2]]), (7723, 76, 11, [ROCK[0], HAIR[1]])):
        side = np.clip(np.abs(x - 240) / 240, 0, 1)
        line = np.round(base - side * tall - fbm(x, x * 0, 26, 9, seed, 3) * 13 + 4)
        n = fbm(x + (y - line) * 0.8, y, 9, 8, seed + 1, 2)
        lay(cv, clean(((n > 0.55) & (y - line < 9)) + 0.0, 2), cols, (y >= line) & (y < SHORE_Y))
    r = rng(7725)
    clumps = []
    for bx in range(-4, BW + 6, 9):
        if abs(bx - 246) < 66:
            continue
        s = r.uniform(5, 9) * (0.7 + abs(bx - 240) / 400)
        clumps.append((bx + r.uniform(-3, 3), 77 - s * 0.4, s, s, r.uniform(-0.12, 0.10)))
    foliage(cv, clumps, [ROCK[0], ROCK[0], GRASS[0], GRASS[1]], 7726)
    crest = SHORE_Y - 3 - np.round(3 * np.exp(-(((x - 246) / 64) ** 2)) + fbm(x, x * 0, 16, 9, 7727, 1) * 2)
    lay(cv, np.clip(np.floor((y - crest) / 2 + np.abs(x - 246) / 90), 0, 3), [WHITE, IVORY[2], ROCK[5], ROCK[4]], (y >= crest) & (y < SHORE_Y))
    # 숲 사이의 작은 불빛
    for px, py in ((58, 72), (104, 73), (152, 74), (342, 74), (391, 72), (430, 73)):
        cv.rect(px, py, 2, 2, FIRE[3]).px(px, py, FIRE[4]).px(px - 1, py, FOX[1]).px(px + 2, py + 1, FOX[1])


def weeper() -> Cv:
    """강 건너에서 손수건을 흔드는 이. 숄을 두른 할머니로 보이지만 주둥이가 길고 꼬리가 있다"""
    cv = Cv(128, 72)
    dark, sheen = NIGHT[0], NIGHT[2]
    # 꼬리
    tail = [(88, 65, 6.5), (100, 66, 5.4), (112, 62, 4.2), (119, 53, 3.0), (117, 45, 2.0), (111, 43, 1.0)]
    tube(cv, smooth(tail, 6), [dark, dark, sheen], 7731, 0.1)
    for px, py in ((97, 60), (103, 59), (109, 56), (114, 50)):
        cv.poly([(px, py + 2), (px + 2, py - 3), (px + 5, py + 1)], dark)
    # 숄을 두른 굽은 몸
    cv.poly([(50, 71), (49, 54), (53, 42), (60, 33), (70, 28), (80, 31), (88, 41), (93, 54), (96, 71)], dark)
    cv.line([(60, 37), (56, 48), (56, 62)], sheen).line([(70, 36), (74, 50), (73, 66)], sheen).line([(81, 38), (87, 52), (89, 66)], sheen)
    # 흔드는 팔
    tube(cv, smooth([(80, 40, 4.6), (91, 34, 4.0), (97, 22, 3.4), (98, 11, 3.0)], 6), [dark, dark, sheen], 7732, 0.1)
    # 머릿수건과 턱 밑의 매듭
    cv.poly([(55, 9), (63, 5), (71, 6), (77, 12), (79, 21), (76, 30), (67, 36), (57, 35), (54, 24)], ROSE[1])
    cv.poly([(77, 12), (79, 21), (76, 30), (67, 36), (60, 35), (70, 28), (74, 19)], ROSE[0])
    for px, py in ((61, 8), (69, 12), (66, 20), (71, 26)):
        bloom(cv, px, py, (IVORY[3], ROSE[2]))
    # 긴 주둥이. 콧구멍과 눈두덩이 솟고 입꼬리는 올라갔다
    cv.poly([(64, 14), (58, 9), (52, 9), (49, 15), (40, 18), (31, 18), (28, 16), (24, 17), (21, 21), (22, 27), (30, 30), (46, 32), (60, 32), (65, 25)], dark)
    cv.line([(23, 24), (30, 26), (40, 25), (50, 27), (57, 25), (60, 21)], IVORY[1])
    for px in (26, 32, 38, 44, 50):
        cv.rect(px, 25 + (px in (26, 32, 50)), 2, 1, WHITE).px(px, 26 + (px in (26, 32, 50)), WHITE)
    cv.poly([(56, 34), (62, 34), (59, 44), (55, 43)], ROSE[1]).poly([(61, 34), (65, 34), (67, 41), (63, 42)], ROSE[0])
    cv.rect(53, 12, 4, 3, BRASS[3]).rect(53, 13, 1, 2, INK).rect(53, 11, 4, 1, sheen)
    # 줄줄 흐르는 눈물
    cv.rect(51, 15, 1, 8, STEEL[4]).rect(52, 16, 1, 5, BLUE[4]).rect(50, 33, 1, 3, STEEL[4]).px(50, 39, WHITE)
    # 손수건
    x, y = mesh(128, 72)
    t = x - 98
    top = 4 + np.sin(t / 4.6) * 2.4 + t * 0.12
    m = (x >= 98) & (x < 125) & (y >= top) & (y <= top + 13)
    one = like(cv)
    lay(one, np.clip(np.floor(1.6 + np.cos(t / 4.6) * 1.5), 0, 2), [STEEL[3], IVORY[3], WHITE], m)
    lay(one, x * 0, [ROSE[1]], m & ((y - top < 1) | (top + 13 - y < 1) | (x > 122)))
    for px, py in ((102, 10), (108, 7), (113, 13), (118, 9)):
        bloom(one, px, py, (ROSE[2], ROSE[1]))
    over(cv, one)
    cv.oval(95, 6, 7, 7, dark)
    return cv.outline(STEEL[4])


def grin_below() -> Cv:
    """물에 비친 참모습. 위아래를 뒤집기 전의 그림으로, 턱을 쩍 벌리고 웃는 악어다"""
    cv = Cv(150, 48)
    dark, body = ROCK[0], TEAL[0]
    tube(cv, smooth([(96, 42, 6), (114, 42, 5), (130, 36, 3.6), (138, 26, 2)], 6), [dark, dark, body], 7741, 0.1)
    cv.poly([(66, 48), (66, 38), (78, 26), (92, 20), (104, 30), (108, 48)], dark)
    # 위턱, 아래턱
    cv.poly([(98, 12), (90, 5), (74, 5), (60, 7), (36, 7), (18, 4), (10, 7), (11, 14), (40, 16), (70, 18), (98, 26)], body)
    cv.poly([(98, 20), (72, 28), (42, 35), (18, 36), (12, 40), (20, 44), (52, 43), (82, 38), (100, 30)], body)
    cv.poly([(84, 21), (70, 18), (40, 16), (13, 14), (15, 36), (42, 35), (70, 29)], RED[0])
    cv.line([(12, 8), (36, 8), (60, 8), (74, 6)], TEAL[1], 2).line([(18, 43), (52, 42), (80, 37)], TEAL[1])
    for i, px in enumerate(range(13, 69, 8)):
        cv.poly([(px, 14), (px + 5, 14), (px + 2, 22)], IVORY[3])
        k = 36 - round(max(0, px - 40) * 0.24)
        cv.poly([(px + 4, k), (px + 9, k), (px + 7, k - 8)], IVORY[3])
    cv.oval(74, 0, 15, 12, body).oval(77, 2, 9, 8, BRASS[3]).rect(80, 3, 2, 7, INK)
    return cv.outline(HAIR[0])


def river(cv: Cv, wet: np.ndarray) -> None:
    """금갈색 강. 숲과 불빛이 거꾸로 비치고 가운데로 달빛 길이 길게 난다"""
    x, y = mesh(BW, BH)
    k = np.maximum(y - SHORE_Y, 0)
    d = np.maximum(y - 68, 1)
    u, v = (x - 240) / d * 26, 900 / d
    sway = np.round((fbm(u, v, 5, 1.5, 7750, 1) - 0.5) * (2 + k * 0.34)).astype(int)
    src = np.array(cv.im)[:, :, :3].astype(float) @ np.array([0.30, 0.59, 0.11])
    lum = src[np.clip(SHORE_Y - 2 - k * 1.5, 4, BH - 1).astype(int), np.clip(x.astype(int) + sway, 0, BW - 1)]
    g = fbm(u, v, 9, 1.2, 7751, 2)
    lev = np.interp(lum, [30, 60, 100, 170, 230], [0.6, 1.3, 2.1, 3.0, 3.8]) + (g > 0.62) * 1.0 - (g < 0.34) * 0.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [DIRT[0], BRASS[0], DIRT[2], BRASS[1], PAPER[0]], wet)
    # 달빛 길. 아래로 갈수록 넓게 부서진다
    path = np.abs(x - MOON[0] + sway * 1.3) / (46 + k * 2.0) + (fbm(u, v, 5, 0.8, 7752, 2) - 0.5) * 1.7
    # 물가로 올수록 물결 등에만 남긴다. 한 덩이로 두면 얼음판으로 보인다
    path = path + np.clip((k - 14) / 26, 0, 1) * 0.30 + (np.sin(k * 1.15 + fbm(x, y, 40, 6, 7755, 2) * 9) > 0.35) * np.clip(k / 22, 0, 1) * 0.42
    lay(cv, x * 0, [PAPER[2]], wet & (clean((path < 0.66) + 0.0, 1) > 0))
    lay(cv, x * 0, [STEEL[4]], wet & (clean((path < 0.40) + 0.0, 1) > 0))
    # 건너편 불빛이 비친 자락
    for px in (58, 104, 152, 165, 342, 391, 430):
        m = (np.abs(x - px + sway * 0.8) < 1.4 + k * 0.05) & (k < 24) & (fbm(x, y, 5, 1.0, 7753 + px, 1) > 0.42)
        lay(cv, np.clip(np.floor(k / 11), 0, 2), [FIRE[3], FOX[2], FOX[1]], wet & m)
    # 뒤집힌 참모습
    ghost = np.array(grin_below().im)
    gh, gw = ghost.shape[:2]
    gy = np.round(gh - 1 - (k - 1) * gh / 34.0).astype(int)
    # 줄마다 통째로 밀어야 얼굴이 흩어지지 않고 물에 비친 것으로 보인다
    gx = np.round(x - 166 + np.sin(k * 0.9) * (0.5 + k * 0.022)).astype(int)
    ok = wet & (gy >= 0) & (gy < gh) & (gx >= 0) & (gx < gw)
    pic = ghost[np.clip(gy, 0, gh - 1), np.clip(gx, 0, gw - 1)]
    m = ok & (pic[:, :, 3] > 0)
    cv.paste(Image.fromarray(np.where(m[:, :, None], pic, 0).astype(np.uint8), "RGBA"), 0, 0)
    # 물결이 그림자를 군데군데 끊는다
    rip = wet & m & (k % 6 == 3) & (fbm(x, y, 9, 3, 7754, 2) > 0.56) & (k < 26)
    lay(cv, x * 0, [BRASS[1]], rip)
    lay(cv, np.clip(np.floor(np.abs(x - MOON[0]) / 70), 0, 2), [WHITE, IVORY[2], PAPER[1]], wet & (k < 1))


def ground(cv: Cv, bank: np.ndarray) -> None:
    """달빛을 받은 흰 모래톱. 가운데는 조용하고 바깥으로 갈수록 바람 자국과 그늘이 짙다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    e = y - bank
    far = np.hypot((x - 240) / 212, (y - 176) / 74)
    g, f = fbm(u, v, 30, 3.2, 7760, 3) - 0.5, fbm(u, v, 13, 1.1, 7761, 2) - 0.5
    lev = 3.5 - np.clip(far - 0.62, 0, 1) * 3.4 + g * 1.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [ROCK[4], ROCK[5], IVORY[2], IVORY[2]], where)
    # 푸른 달그늘이 진 바람 자국
    dune = (np.abs(((v * 0.55 + g * 5 + np.sin(u / 26) * 0.6) % 1) - 0.5) < 0.13) & (f > (0.10 - np.clip(far - 0.5, 0, 0.5) * 0.35 + (y > 196) * (far < 0.8) * 0.06))
    lay(cv, x * 0, [STEEL[3]], where & (clean(dune + 0.0, 2) > 0) & (lev >= 2))
    lay(cv, x * 0, [ROCK[4]], where & (clean(dune + 0.0, 2) > 0) & (lev < 2) & (lev >= 1))
    # 물가: 젖은 모래와 두 겹의 물거품
    lay(cv, np.clip(np.floor(e / 3.5 + g * 1.6), 0, 1), [ROCK[4], ROCK[5]], where & (e < 7 + g * 6))
    lay(cv, x * 0, [WHITE], (e >= -1) & (e < 1.5))
    lay(cv, x * 0, [ROCK[3]], (e >= 1.5) & (e < 2.5))
    lay(cv, x * 0, [PAPER[1]], (e >= -4) & (e < -1) & (g > -0.12))
    lay(cv, x * 0, [IVORY[3]], (np.abs(e + 6 + g * 8) < 0.7) & (f > -0.05) & (y > SHORE_Y + 10))
    # 등불이 모래에 떨어뜨린 노란 빛
    for lx, ly in ((60, 158), (420, 158)):
        q = np.hypot((x - lx) / 46, (y - ly) / 17) + f * 0.6
        lay(cv, clean((q < 0.55) + 0.0, 2), [PAPER[2], PAPER[3]], where & (clean((q < 0.95) + 0.0, 2) > 0) & (e > 4))
    # 물가로 내려가 돌아오지 않은 발자국
    for i in range(9):
        t = i / 8
        s = 0.62 + (1 - t) * 0.75
        px, py = 118 + 34 * t + (6 * s if i % 2 else -2 * s), 226 - 90 * t**0.85
        d = np.hypot((x - px) / (4.2 * s), (y - py) / (2.7 * s))
        toes = np.zeros_like(where)
        for q in (-3.4, -1.1, 1.3, 3.5):
            toes |= np.hypot((x - px - q * s) / (1.1 * s), (y - py + (3.6 - abs(q) * 0.3) * s) / (1.0 * s)) < 1
        lay(cv, x * 0, [ROCK[5]], where & ((d < 1) | toes))
        lay(cv, x * 0, [IVORY[3]], where & (d >= 1) & (d < 1.35) & (y > py + 1.2 * s))
    r = rng(7765)
    for _ in range(46):
        px, py = int(r.integers(0, BW)), int(r.integers(136, BH))
        if far[py, px] < 0.84:
            continue
        s = (py - 60) / 60
        cv.oval(px, py + 1, round(5 * s), round(3 * s), ROCK[3]).oval(px, py, round(5 * s), round(3 * s), (ROCK[5], STEEL[2], IVORY[1])[int(r.integers(3))]).rect(px + 1, py, max(1, round(2 * s)), 1, IVORY[3])


def pile(cv: Cv, x0: float, water: float, tall: float, half: float, seed: int) -> None:
    """물에 잠긴 나루터 말뚝 하나. 머리에 달빛이 앉고 밑동 둘레에 물결이 인다"""
    one = like(cv)
    timber(one, (x0 + rng(seed).uniform(-1, 1) * half * 0.6, water - tall), (x0, water), half, [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4], IVORY[1]], seed, grain=0.8)
    top = round(water - tall)
    if half > 1.6:
        one.oval(round(x0 - half), top - 1, round(half * 2), max(2, round(half * 0.9)), IVORY[2])
        g = round(half)
        one.rect(round(x0) - g, round(water) - max(3, g), g * 2, max(2, g - 1), LEAF[1])
    lay(cv, np.zeros((BH, BW)), [HAIR[0]], alpha(one.copy().outline()) & ~alpha(one))
    cv.paste(one, 0, 0)
    w = round(half * 2.4) + 1
    cv.rect(round(x0) - w, round(water), w * 2, 1, IVORY[3]).rect(round(x0) - w + 2, round(water) + 1, w * 2 - 2, 1, DIRT[0])


def pier(cv: Cv) -> None:
    """건너편의 불빛 쪽으로 이어지다 끊긴 나루터. 멀수록 작다"""
    steps = [(0.0, 1), (0.16, 1), (0.31, 0), (0.45, 1), (0.60, 0), (0.75, 0), (0.92, 0)]
    for t, plank in reversed(steps):
        s = (1 - t) ** 1.25
        cx, wy = 118 + 52 * t ** 0.8, 86 + 44 * s
        gap, half, tall = 5 + 15 * s, 1.0 + 3.0 * s, 5 + 21 * s
        pile(cv, cx + gap, wy - 2 * s, tall, half, 7770 + round(t * 100))
        pile(cv, cx - gap, wy, tall * 1.04, half, 7780 + round(t * 100))
        if plank:
            one = like(cv)
            timber(one, (cx - gap - 4 * s, wy - tall * 0.66), (cx + gap + 5 * s, wy - tall * 0.72 - 1), 1 + 2.2 * s, OLDWOOD, 7790 + round(t * 100), grain=0.8, jag=(0, 5 * s))
            over(cv, one, HAIR[0])


def ferry() -> Cv:
    """물 위의 나룻배와 밀짚모자를 쓴 뱃사공. 웃는 입만 보인다"""
    cv = Cv(66, 46)
    d = NIGHT[0]
    cv.poly([(3, 30), (10, 35), (52, 35), (61, 28), (56, 41), (14, 42)], DIRT[1]).line([(3, 30), (10, 35), (52, 35), (61, 28)], PAPER[1]).line([(12, 38), (54, 38)], DIRT[0]).line([(4, 31), (10, 36), (52, 36)], DIRT[3])
    # 등
    cv.rect(10, 16, 1, 19, HAIR[1]).oval(7, 17, 7, 8, FIRE[2]).oval(8, 18, 5, 6, FIRE[4]).rect(8, 16, 5, 1, BRASS[1]).rect(8, 25, 5, 1, BRASS[1])
    # 꼬리와 몸, 턱, 모자, 노
    cv.poly([(42, 34), (52, 32), (58, 24), (52, 27), (44, 25)], d).poly([(32, 35), (32, 22), (37, 18), (44, 22), (46, 35)], d)
    cv.poly([(46, 12), (36, 12), (32, 15), (20, 15), (17, 17), (18, 21), (30, 24), (46, 24)], d).line([(18, 19), (26, 20), (34, 20), (39, 17)], IVORY[3])
    for px in (20, 24, 28, 32):
        cv.px(px, 21, WHITE)
    cv.rect(35, 13, 2, 2, BRASS[3]).poly([(31, 11), (41, 3), (52, 11)], PAPER[1]).line([(30, 11), (53, 11)], PAPER[0]).line([(34, 8), (41, 3)], PAPER[3])
    cv.line([(48, 10), (28, 43)], PAPER[0], 2).line([(48, 10), (38, 27)], PAPER[2])
    return cv.outline()


def cliff(cv: Cv, flip: bool) -> None:
    """화면 양 끝의 깎인 강둑. 흙층이 물결치고 뿌리가 드러났다"""
    w, h = 104, 150
    one = Cv(w, h)
    x, y = mesh(w, h)
    s = 7800 + flip * 40
    crest = np.interp(x, [0, 26, 46, 62, 74, 104], [30, 34, 41, 47, 58, 90]) + (fbm(x, x * 0, 9, 9, s, 2) - 0.5) * 7
    face = np.interp(y, [28, 46, 70, 100, 122, 150], [56, 70, 60, 63, 72, 62]) + (fbm(y, y * 0, 11, 9, s + 1, 2) - 0.5) * 13
    m = (y >= crest) & (x < face) & (y < 136 + (fbm(x, x * 0, 8, 9, s + 9, 1) - 0.5) * 6)
    # 세로 골과 등
    b = fbm(x + y * 0.12, y, 15, 60, s + 2, 2)
    light = (b - np.roll(b, 3, 1)) * 5.5 + (b - 0.5) * 1.2
    n, g = fbm(x, y, 6, 3, s + 3, 2) - 0.5, fbm(x, y, 14, 1.8, s + 4, 2) - 0.5
    t = y - crest + (fbm(x, x * 0, 19, 9, s + 5, 2) - 0.5) * 12 + x * 0.10
    for a, c, ramp in ((-20, 14, STRATA[0][2]), (14, 34, STRATA[1][2]), (34, 58, STRATA[2][2]), (58, 76, STRATA[3][2]), (76, 200, STRATA[4][2])):
        # 맨 아래 진흙층은 넓어서 세로 골이 기둥처럼 보인다. 골을 죽이고 가로결을 살린다
        lev = 2.1 + light * (0.35 if a == 76 else 1) + n * 1.8 + g * (3.6 if a == 76 else 1.5) - np.clip((x - face + 14) / 14, 0, 1) * 1.1 - (y > 118) * 0.4
        lev = np.where(t - a < 1.6, lev + 1, np.where(c - t < 1.6, lev - 1.1, lev))
        paint(one, lev, ramp, m & (t >= a) & (t < c))
    # 자갈층에 박힌 돌
    r = rng(s + 6)
    for _ in range(26):
        px, py = int(r.integers(0, 70)), int(r.integers(80, 122))
        if m[py, px] and 60 < t[py, px] < 73 and px + 5 < face[py, 0]:
            one.oval(px, py + 1, 6, 4, DIRT[0]).oval(px, py, 6, 4, (ROCK[4], STEEL[2], ROCK[5])[int(r.integers(3))]).rect(px + 1, py, 2, 1, IVORY[3])
    # 구멍 속의 웃는 눈과 이
    hx, hy = (30, 74) if not flip else (24, 78)
    d = np.hypot((x - hx) / (13 if flip else 17), (y - hy) / (8 if flip else 11)) + (fbm(x, y, 5, 5, s + 7, 1) - 0.5) * 0.2
    lay(one, np.clip(np.floor((y - hy + 9) / 9), 0, 1), [DIRT[4], LACQ[0]], d < 1.16)
    lay(one, x * 0, [INK], d < 1)
    for ex in (-9, 5):
        one.poly([(hx + ex, hy - 4 + (ex > 0)), (hx + ex + 5, hy - 5 + (ex < 0)), (hx + ex + 4, hy - 2), (hx + ex + 1, hy - 2)], BRASS[3]).rect(hx + ex + 2, hy - 4, 1, 2, INK)
    # 오른쪽 구멍에서는 눈만 반짝인다. 양쪽이 똑같이 웃으면 무늬로 보인다
    for i in range(-12, 13) if not flip else ():
        lo = hy + 6 - round((abs(i) / 12) ** 2 * 5)
        one.rect(hx + i, lo - 2, 1, 2 if i % 4 else 1, IVORY[3]).rect(hx + i, lo + 1, 1, 2 if i % 4 == 2 else 1, IVORY[2])
    # 드러난 뿌리
    for pts in ([(58, 48, 3.6), (56, 62, 3.0), (64, 76, 2.4), (58, 92, 1.8), (66, 108, 1.0)], [(57, 60, 2.4), (47, 72, 1.8), (50, 88, 1.3), (44, 100, 0.8)], [(66, 50, 2.6), (75, 62, 2.0), (71, 78, 1.4), (80, 92, 0.8)],
                [(8, 38, 2.6), (6, 52, 2.0), (12, 62, 1.2), (8, 72, 0.7)]):
        q = like(one)
        tube(q, smooth(pts, 6), ROOT[1:] + [ROCK[5]], s + 8, 0.8)
        over(one, q, HAIR[0])
    # 풀 지붕
    grassy = Cv(w, h)
    lay(grassy, np.clip(np.floor(3.4 - (y - crest) / 3 + n * 3), 0, 4), [GRASS[0], GRASS[1], GRASS[2], GRASS[3], GRASS[4]], (y >= crest - 1) & (y < crest + 7 + n * 12) & (x < 84))
    over(one, grassy, HAIR[0])
    for px in range(0, 82, 5):
        blade(one, px, round(float(crest[0, min(px, w - 1)])) + 2, 5, (GRASS[1], GRASS[3], GRASS[5]) if px % 2 else (GRASS[0], GRASS[2], GRASS[4]), s + px)
    for px in range(4, 78, 7):
        ln = int(r.integers(5, 13))
        py = round(float(crest[0, px])) + 6
        one.line([(px, py), (px + 1, py + ln)], GRASS[2]).line([(px + 1, py), (px + 2, py + ln - 3)], GRASS[1])
    pic = one.flip() if flip else one
    x0 = BW - w if flip else 0
    big = Cv(BW, BH)
    paste_in(big, pic, x0, 0)
    lay(cv, np.zeros((BH, BW)), [HAIR[0]], alpha(big.copy().outline()) & ~alpha(big))
    cv.paste(big, 0, 0)
    # 발치에 무너져 내린 모래. 없으면 둑이 모래 위에 떠 보인다
    fx, fy = mesh(BW, BH)
    off = BW - 1 - fx if flip else fx
    heap = 137 - fbm(fx, fx * 0, 12, 9, s + 11, 2) * 9 + np.clip(off - 58, 0, 40) * 0.5
    low = 143 + (fbm(fx, fx * 0, 17, 9, s + 12, 1) - 0.5) * 4
    lay(cv, np.clip(np.floor((fy - heap + (fbm(fx, fy, 7, 2, s + 13, 1) - 0.5) * 4) / 3), 0, 1), [IVORY[2], ROCK[5]], (off < 76) & (fy >= heap) & (fy < low))


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    far_bank(cv)
    bank = bank_line()
    river(cv, (y >= SHORE_Y) & (y < bank))
    # 건너편의 등과 손을 흔드는 이
    cv.rect(158, 50, 2, 29, HAIR[0]).rect(158, 50, 9, 2, HAIR[0])
    for rad, c in ((9, FOX[1]), (7, FOX[2])):
        lay(cv, x * 0, [c], np.hypot(x - 165, y - 60) + (fbm(x, y, 3, 3, 7799, 1) - 0.5) * 3 < rad)
    cv.oval(161, 55, 9, 11, FIRE[3]).oval(163, 57, 5, 7, WHITE).rect(162, 53, 7, 2, BRASS[0]).rect(162, 66, 7, 1, BRASS[0])
    who = weeper()
    paste_in(cv, who, 238 - 72, SHORE_Y - 71)
    ground(cv, bank)
    pier(cv)
    boat_ = ferry()
    lay(cv, x * 0, [DIRT[0]], np.hypot((x - 348) / 30, (y - 107) / 2.6) < 1)
    paste_in(cv, boat_, 315, 65)
    cv.rect(320, 107, 52, 1, IVORY[3]).rect(326, 109, 14, 1, FIRE[3]).rect(323, 111, 8, 1, FOX[2])
    for px, wy, tall, half in ((392, 112, 20, 2.6), (378, 101, 12, 1.8), (408, 124, 27, 3.4)):
        pile(cv, px, wy, tall, half, 7795 + px)
    cliff(cv, False)
    cliff(cv, True)
    front(cv)
    lay(cv, x * 0, [NIGHT[1]], y < 2)
    return cv


def front(cv: Cv) -> None:
    """양옆과 앞 모서리에 걸친 가까운 물건"""
    for one, px, foot, f in ((lamp(0), 62, 152, True), (lamp(0), 394, 152, False), (hankies(), 414, 190, False), (oars(), 14, 186, False), (boat(), -6, 234, False), (urn(), 432, 236, False), (towels(), 392, 238, True)):
        cv.oval(px + 2, foot - 4, one.w - 4, 6, ROCK[3])
        paste_in(cv, one.flip() if f else one, px, foot - one.h)


# ---------------------------------------------------------------- 예시 화면과 검사

# 게임의 물가 지도처럼 물 가운데 모래섬이 디딤으로 이어진다
PLAN = ["##########################", "##########################", "##########################", "##########################", "#######........###########", "#####............#########", "###..............~~~~~~~##", "##......~~~~~~~~~~~~~~~~~#",
        "##.....~~~~~~~~~~~~~~~~~~#", "##....~~~~~~~~~~~~....~~~#", "##....~~~~~~....~~......~#", "##....======......====..~#", "##....~~~~~~......~~....~#", "##...~~~~~~~~....~~~~~=~~#", "##...~~~~~~~~~~=~~~~~~=~~#",
        "##....~~~~~~~~~=~~~~......", "####...~~~~~........#.....", "######......######..######", "##########################"]


def mob(k: int) -> Image.Image:
    name = "mobs_crocriver.png" if (OUT / "mobs_crocriver.png").exists() else "mobs_frogpond.png"
    return cell(name, 0, k, 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 그림이 아직 없으면 크기가 같은 이무기로 자리를 본다"""
    name = "weepcroc" if (OUT / "boss_weepcroc.png").exists() and (SHEETS / "boss_weepcroc.json").exists() else "imugi"
    m = json.loads((SHEETS / f"boss_{name}.json").read_text())
    return cell(f"boss_{name}.png", 0, row, m["fw"], m["fh"]), m["ox"], m["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(7999)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))[len(P):]
            elif at(i, j) == "=":
                name = f"ford{r.integers(3)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[P + name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    items = []
    if ps:
        put = [("lamp0", 3, 5), ("lamp1", 13, 8), ("lamp0", 20, 7), ("boat", 4, 10), ("oars", 6, 5), ("hankies", 14, 10), ("urn", 21, 10), ("towels", 8, 4), ("boat", 23, 14), ("towels", 3, 13), ("oars", 13, 3),
               ("hankies", 16, 14), ("urn", 5, 14), ("seat", 10, 4)]
        put = [(n, i, j + 2) for n, i, j in put]
        items = [(ps[P + n].im, i * T + 12 - ps[P + n].w // 2, j * T + 22 - ps[P + n].h, j * T + 22) for n, i, j in put]
        im, ox, oy = lord()
        items.append((im, 10 * T + 12 - ox, 7 * T + 20 - oy, 7 * T + 20))
    for k, (i, j) in enumerate(((13, 11), (12, 11), (11, 11), (4, 10))):
        items.append((cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for k, (i, j) in enumerate(((15, 11), (16, 13), (22, 10), (19, 11), (4, 14), (22, 14))):
        items.append((mob(k % 4), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for im, px, py, foot in sorted(items, key=lambda q: q[3]):
        if im.width == 48:
            shade_oval(cv, px + 24, foot, 20, 6)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px, py)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 물, 벽 윗면을 6x4칸씩 넓게 깔아 되풀이를 본다"""
    cv, r = Cv(T * 20, T * 4), rng(7998)
    for k, (name, n) in enumerate((("floor", 6), ("water", 3), ("top", 2))):
        for j in range(4):
            for i in range(6):
                cv.paste(ts[f"{P}{name}{r.integers(n)}"], (k * 7 + i) * T, j * T)
    return cv


def battle(back: Cv, king: int | None) -> Cv:
    """king은 왕의 줄 번호. 없으면 몹 다섯"""
    cv = back.copy()
    units = [(cell("heroes_battle.png", 0, k, 64, 64), hx - 32, hy - 61, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king is not None:
        im, ox, oy = lord(king)
        units.append((im, 326 - ox, 200 - oy, 326, 200))
    else:
        units += [(mob(k), hx - 24, hy - 45, hx, hy) for k, hx, hy in ((0, 280, 150), (1, 272, 212), (2, 336, 146), (3, 332, 200), (1, 388, 176))]
    for im, px, py, hx, hy in sorted(units, key=lambda q: q[4]):
        shade_oval(cv, hx, hy, 110 if im.width > 64 else 26, 8)
        cv.paste(im, px, py)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv = Cv(BW * 2, BH)
    half = back.flip()
    cv.paste(half.im.crop((BW // 2, 0, BW, BH)), 0, 0).paste(back, BW // 2, 0).paste(half.im.crop((0, 0, BW // 2, BH)), BW // 2 + BW, 0)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    names = ("map", "bg", "battle", "battle_king", "wide", "props", "tiles", "plain")
    pics = [Image.open(out / f"{n}.png").convert("RGB") for n in names]
    pics = [im.resize((960, round(im.height * 960 / im.width)), Image.Resampling.LANCZOS if im.width > 960 else Image.Resampling.NEAREST) for im in pics]
    cols: list[list[Image.Image]] = [[], []]
    for im in pics:
        min(cols, key=lambda c: sum(q.height + 8 for q in c)).append(im)
    big = Image.new("RGB", (960 * 2 + 24, max(sum(q.height + 8 for q in c) for c in cols) + 8), "#303840")
    for k, col in enumerate(cols):
        y = 8
        for im in col:
            big.paste(im, (8 + k * 968, y))
            y += im.height + 8
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 5)
        preview(plain_field(ts).im, out / "plain.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, None).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out)
    want = {f"{P}{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)} | set(shores())
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n[len(P):] for n in ps} != {"boat", "oars", "hankies", "urn", "lamp0", "lamp1", "towels", "seat"}:
        raise ValueError("소품 이름이 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_crocriver: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_crocriver")
    for im, n in ((tim, "tiles_crocriver"), (pim, "props_crocriver"), (back.im, "bg_crocriver")):
        check(im, n)
    save(tim, "tiles_crocriver.png", tpos)
    save(pim, "props_crocriver.png", ppos)
    save(back.im, "bg_crocriver.png")


if __name__ == "__main__":
    main()
