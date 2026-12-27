"""박쥐 종루(박쥐 대감이 사는 나무 종루)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_belltower.py [미리보기 폴더]
- 출력: public/assets/의 tiles_belltower·props_belltower(png)와 bg_belltower.png, tools/art/sheets/의 json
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

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in, rng, spots

ID = "belltower"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, PURPLE, ROSE, WATER, VOID, GRASS = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["purple"], PAL["rose"], PAL["water"], PAL["void"], PAL["grass"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
GOLD = [LACQ[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
VERD = [WATER[0], TEAL[0], TEAL[1], TEAL[1], TEAL[2], TEAL[3]]
POST = [WATER[0], TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
TILE = [VOID[1], PURPLE[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
LOG = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STONE = [PURPLE[0], STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], STEEL[3]]
HIDE = [PAPER[0], PAPER[1], IVORY[2], PAPER[3], IVORY[3]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def bronze(cv: Cv, cx: float, top: float, ln: float, r: float, seed: int, tilt: float = 0.0, sag: tuple[float, float] = (0.05, 0.05),
           green: float = 0.42, bias: float = 0.0, lotus: bool = True, light: np.ndarray | float = 0.0) -> tuple[Callable[[float, float], tuple[int, int]], np.ndarray]:
    """놋쇠 종. tilt는 기운 각도, sag는 위와 아래에서 띠가 휘는 정도(양수면 가운데가 내려온다), green은 푸른 녹의 양.
    (둘레의 각도 -1~1, 높이 0~1)을 화면 좌표로 바꾸는 함수와 그린 자리를 돌려준다"""
    x, y = mesh(cv.w, cv.h)
    ax, ay = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    v = ((x - cx) * ax + (y - top) * ay) / ln
    q = (x - cx) * ay - (y - top) * ax
    pv, pr = [-0.03, 0, 0.04, 0.09, 0.16, 0.30, 0.55, 0.80, 0.92, 1.0, 1.1], [0.30, 0.46, 0.62, 0.74, 0.83, 0.90, 0.955, 1.0, 1.0, 0.97, 0.95]
    rad = np.interp(v, pv, pr) * r
    s = np.clip(q / rad, -1, 1)
    bow = np.sqrt(1 - s * s) * np.interp(v, [0, 1], sag)
    vv = v - bow
    m = (np.abs(q) <= rad) & (v >= -0.03) & (vv <= 1)
    th = np.arcsin(s) / (math.pi / 2)
    side = np.maximum(np.cos(th * math.pi / 2) * math.pi / 2 * rad, 0.5)
    n = fbm(x, y, 3 + r / 12, 7 + r / 6, seed, 2) - 0.5
    lev = 2.75 + bias - s * 1.25 + 1.25 * np.exp(-(((s + 0.46) / 0.17) ** 2)) + 0.8 * (s > 0.86) + n * 1.0 + np.clip(0.07 - v, 0, 0.1) * 14 + light
    near = lambda b, half: np.abs(vv - b) * ln < half
    band = ((vv > 0.115) & (vv < 0.205)) | ((vv > 0.845) & (vv < 0.945))
    beads = np.abs((th * (5 + r / 7)) % 1 - 0.5) < 0.24
    lev = np.where(band, lev + np.where(beads & (near(0.16, max(0.8, ln * 0.018)) | near(0.895, max(0.8, ln * 0.018))), 1.2, -0.4), lev)
    edges = near(0.115, 0.55) | near(0.205, 0.55) | near(0.845, 0.55) | near(0.945, 0.55)
    lev = np.where(edges, lev - 1.7, lev)
    # 젖꼭지 아홉 개를 두른 네모 띠
    for t0 in (-0.5, 0.5):
        inn = (np.abs(th - t0) < 0.27) & (vv > 0.25) & (vv < 0.51)
        rim_ = ((np.abs(np.abs(th - t0) - 0.27) * side < 0.7) & (vv > 0.245) & (vv < 0.515)) | ((near(0.25, 0.6) | near(0.51, 0.6)) & (np.abs(th - t0) < 0.28))
        lev = np.where(inn, np.maximum(lev - 1.2, 1), lev)
        lev = np.where(rim_, lev + 1.0, lev)
        band = band | rim_
    if lotus:
        d = np.hypot(th * r * math.pi / 2, (vv - 0.68) * ln) / (r * 0.25)
        a = np.arctan2((vv - 0.68) * ln, th * r * math.pi / 2)
        petal = d < 0.72 + 0.28 * np.abs(np.cos(a * 4))
        lev = np.where(petal, lev + 0.9 - 1.8 * ((d > 0.34) & (d < 0.50)), lev)
        band = band | petal
    lev = np.clip(np.floor(lev), 0, 5)
    lay(cv, clean(lev), GOLD, m)
    # 위에서 흘러내린 푸른 녹. 띠와 장식은 손때에 닳아 금빛이 남았다
    rust = fbm(th * 26 + seed % 40, vv * 22 + 9, 3.0, 8.0, seed + 1, 2) < green
    lay(cv, clean(lev), VERD, m & rust & ~band & ~edges)

    def at(t: float, h: float) -> tuple[int, int]:
        sv = math.sin(t * math.pi / 2)
        h = h + math.sqrt(max(0.0, 1 - sv * sv)) * (sag[0] + (sag[1] - sag[0]) * h)
        d_ = sv * float(np.interp(h, pv, pr)) * r
        return round(cx + h * ln * ax + d_ * ay), round(top + h * ln * ay - d_ * ax)
    big = r > 40
    for t0 in (-0.5, 0.5):
        for i in range(3):
            for j in range(3):
                a, b = at(t0 + (i - 1) * 0.165, 0.305 + j * 0.075)
                hot = t0 < 0
                if big:
                    cv.rect(a - 1, b - 1, 3, 3, BRASS[2] if hot else BRASS[1]).px(a - 1, b - 1, FIRE[4] if hot else BRASS[3]).rect(a, b + 2, 2, 1, GOLD[0]).px(a + 1, b + 1, BRASS[0])
                else:
                    cv.px(a, b, BRASS[3] if hot else BRASS[2]).px(a, b + 1, GOLD[0])
    return at, m


def crown(cv: Cv, cx: float, foot: float, r: float, thick: float, tilt: float = 0.0) -> None:
    """종을 거는 용머리 고리. 두 용이 등을 맞대고 여의주를 받쳤다"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - foot
    d = np.hypot(dx, dy * 0.92)
    m = (np.abs(d - r) < thick) & (dy <= 0)
    one = Cv(cv.w, cv.h)
    lay(one, np.clip(np.floor(2.9 - dx / r * 1.2 - (d - r) / thick * 1.1), 0, 5), GOLD, m)
    for s in (-1, 1):
        # 바깥으로 튀어나온 주둥이와 갈기
        a, b = cx + s * r, foot
        one.oval(round(a - thick - 0.5), round(b - thick * 1.5), round(thick * 2 + 2), round(thick * 2), BRASS[2] if s < 0 else BRASS[1])
        one.px(round(a + s * (thick + 1)), round(b - thick * 0.6), BRASS[3] if s < 0 else BRASS[1]).px(round(a), round(b - thick * 0.9), INK)
    over(cv, one)


# 거꾸로 매달린 작은 박쥐. 발이 위, 귀가 아래다
BAT = [
    "..w.w..",
    ".wWwWw.",
    "wWbwbWw",
    "wWbwbWw",
    "wbbwbbw",
    "w.www.w",
    ".wwwww.",
    ".eewee.",
    ".wwwww.",
    ".ww.ww.",
    ".w...w.",
]


def bat(cv: Cv, x: int, y: int, asleep: bool = False) -> None:
    """작은 칸에서는 털빛보다 윤곽이 먼저 읽히므로 그림자로만 그린다"""
    cv.grid(x, y, BAT, {"w": INK, "W": HAIR[2], "b": HAIR[1], "e": HAIR[3] if asleep else BRASS[3]})


def shadow_bat(cv: Cv, x: float, y: float, s: float, c: str, eye: str | None, seed: int = 0) -> None:
    """들보에 거꾸로 매달린 그림자. s는 몸길이. 날개를 여민 것과 살짝 벌린 것이 섞인다"""
    one = Cv(cv.w, cv.h)
    wide = 0.36 if seed % 3 else 0.62
    p = lambda a, b: (round(x + a * s), round(y + b * s))
    one.line([p(-0.10, 0), p(-0.10, 0.16)], c).line([p(0.10, 0), p(0.10, 0.16)], c)
    one.poly([p(-0.14, 0.10), p(0.14, 0.10), p(wide, 0.30), p(wide * 0.92, 0.62), p(wide * 0.6, 0.52), p(0.17, 0.80), p(-0.17, 0.80), p(-wide * 0.6, 0.52), p(-wide * 0.92, 0.62), p(-wide, 0.30)], c)
    one.oval(round(x - 0.20 * s), round(y + 0.60 * s), max(3, round(0.40 * s) + 1), max(3, round(0.32 * s)), c)
    for k in (-1, 1):
        one.poly([p(0.05 * k, 0.86), p(0.21 * k, 0.78), p(0.20 * k, 1.06)], c)
    cv.paste(one, 0, 0)
    if eye:
        for k in (-1, 1):
            a, b = p(0.10 * k, 0.76)
            cv.px(a, b, eye)
            if s > 20:
                cv.px(a + k, b, eye)


def post(cv: Cv, x0: int, y0: int, w: int, h: int, seed: int, bias: float = 0.0, bands: tuple[int, ...] = ()) -> None:
    """뇌록을 칠한 둥근 기둥. 칠이 벗겨진 자리에 나뭇결이 드러난다. bands는 금테를 두른 높이"""
    x, y = mesh(w, h)
    s = (x + 0.5) / w * 2 - 1
    n = fbm(x + 7, y, 1.6, 9, seed, 2) - 0.5
    lev = 3.4 + bias - s * 1.9 + n * 1.5 - 1.2 * (s < -0.86) * (w > 8)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), POST, None, x0, y0)
    worn = fbm(x + 3, y, 2.0, 7, seed + 1, 2) > 0.70
    lay(cv, clean(np.clip(np.floor(lev), 1, 4)), [HAIR[0], HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4]], worn, x0, y0)
    for b in bands:
        hh = 2 if w < 12 else 4
        cv.rect(x0, y0 + b - 1, w, hh + 2, INK if w >= 12 else WATER[0])
        for i in range(w):
            c = 3 - round((i + 0.5) / w * 3 - 0.7)
            cv.rect(x0 + i, y0 + b, 1, hh, GOLD[max(1, min(4, c + 1))]).px(x0 + i, y0 + b + hh - 1, GOLD[max(0, min(3, c))])


def crest(cv: Cv, x: int, y: int, r: int = 3) -> None:
    """처마 끝의 둥근 막새. 가운데에 금빛 점이 박혔다"""
    d = r * 2
    cv.oval(x, y, d, d, STEEL[1]).oval(x, y, d - 1, d - 1, STEEL[2]).oval(x + 1, y + 1, d - 2, d - 2, STEEL[0])
    cv.rect(x + r - 1, y + r - 1, 2, 2, BRASS[2]).px(x + r - 1, y + r - 1, BRASS[3]).px(x + 1, y + 1, STEEL[3])


def shard(cv: Cv, x: int, y: int, k: int) -> None:
    """깨진 기와 조각"""
    cv.grid(x, y, [
        ["..lll...", ".lmmmmm.", "lmmmddmm", "mm....dd", "k......k"],
        ["lll..", "mmmm.", ".dmmd", "..kk."],
        [".lm.", "lmmd", "mdk."],
        ["ll.....", "mmll...", "dmmmll.", ".kddmmm", "...kkdd"],
    ][k % 4], {"l": STEEL[3], "m": STEEL[2], "d": STEEL[1], "k": PURPLE[0]})


def calyx(cv: Cv, x: int, y: int, flesh: bool) -> None:
    """따 먹고 남은 감꼭지. 네 갈래 꽃받침"""
    if flesh:
        cv.oval(x - 1, y + 3, 11, 7, INK).oval(x, y + 3, 9, 6, FOX[1]).oval(x, y + 3, 8, 4, FOX[2]).px(x + 1, y + 5, FOX[3])
    cv.grid(x, y, ["..a...a..", "..ab.ab..", "aaabdbaab", ".bbdsdbb.", "aaabdbabb", "..ab.ab..", "..b...b.."], {"a": GRASS[5], "b": GRASS[3], "d": GRASS[1], "s": DIRT[4]})


# ---------------------------------------------------------------- 타일

FLECKS = [["mmmm."], [".mmm", "mm.."], ["mmmmmm", "..mmm."], ["mm"], ["..mmmm", "mmmm.."], ["mmm"]]
FLOOR = PURPLE[1]


def floor(var: int, plain: bool = False) -> Cv:
    """닳은 자줏빛 박석. 밝기가 비슷한 붉은 기와 나뭇빛으로만 얼룩을 얹는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, FLOOR)
    r = rng(9020, var)
    for i, (x, y) in enumerate(spots(9011 + var, 7 if plain else 3, 0, T, 7)):
        rows = FLECKS[int(r.integers(len(FLECKS)))]
        cv.grid(min(x, T - 6), min(y, T - 2), rows, {"m": ROSE[0] if i % 3 == 1 else HAIR[2]})
    if plain:
        return cv
    # 돌 틈. (가로 여부, 시작, 끝, 자리). 타일마다 다른 자리에서 끊기므로 섞어 깔면 크기가 제각각인 돌로 읽힌다
    # 두 틈을 ㄱ자로 끝내면 고리처럼 도드라지므로 가로 틈이 세로 틈을 지나쳐 뻗는다
    joints = {0: [(True, 0, 21, 7), (False, 8, 18, 13)], 1: [(False, 2, 13, 7), (True, 1, 20, 13)], 2: [(True, 5, 24, 17), (False, 18, 24, 11), (False, 7, 17, 19)],
              3: [(False, 5, 20, 10), (True, 3, 22, 4)], 4: [(True, 2, 18, 20)], 5: [(True, 6, 24, 3)]}
    for flat, a, b, c in joints[var]:
        if flat:
            # 닳은 돌의 모서리. 틈 아래만 끊기며 밝다
            cv.rect(a, c, b - a, 1, PURPLE[0]).rect(a + 2, c + 1, (b - a) // 2 - 1, 1, HAIR[2]).rect(a + (b - a) // 2 + 4, c + 1, 3, 1, HAIR[2])
        else:
            cv.rect(c, a, 1, b - a, PURPLE[0])
    if var == 5:
        # 돌이 빠진 자리에 끼운 나무 널 두 쪽. 되풀이가 눈에 띄지 않게 바닥과 밝기가 같은 갈색을 쓴다
        for a, j, ww in ((2, 10, 18), (5, 15, 17)):
            cv.rect(a, j, ww, 5, HAIR[1]).rect(a, j + 4, ww, 1, PURPLE[0]).rect(a, j, 1, 5, PURPLE[0])
            cv.rect(a + 2, j, 9, 1, HAIR[2]).rect(a + 6, j + 2, 8, 1, HAIR[2]).rect(a + 3, j + 3, 4, 1, HAIR[2])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        cv.rect(4, 14, 9, 1, PURPLE[0]).rect(13, 18, 6, 1, PURPLE[0]).rect(15, 9, 5, 1, PURPLE[0])
        shard(cv, 4, 9, 0)
        shard(cv, 13, 14, 1)
        shard(cv, 15, 6, 2)
        cv.px(12, 7, STEEL[2]).px(10, 17, STEEL[2]).px(20, 13, STEEL[1])
        return cv
    calyx(cv, 3, 4, True)
    cv.rect(13, 20, 7, 1, PURPLE[0])
    calyx(cv, 12, 13, False)
    cv.px(6, 17, FOX[2]).px(18, 7, FOX[1]).px(7, 18, FOX[1])
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 기와지붕. 골을 이으면 배관으로 보이므로 둥근 기와 끝만 드문드문 찍는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, VOID[1])
    r = rng(9100, var)
    for i, (x, y) in enumerate(spots(9105 + var * 7, 9, 0, T - 5, 5.6)):
        c = PURPLE[0]
        if i % 3 == 0:
            cv.grid(x, y, [".aaa.", "a...a"], {"a": c})
        elif i % 3 == 1:
            cv.grid(x, y, [".aa..", "a..a."], {"a": c})
        else:
            cv.grid(x, y, ["aaa", "aab"], {"a": c, "b": VOID[1]})
        if r.random() < 0.3:
            cv.px(x + 2, y, STEEL[0])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 처마, 창방, 기둥, 중방, 주춧돌의 자리가 모든 변종에서 같다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    # 기둥 사이의 어둠
    cv.rect(0, 0, T, h, PURPLE[0])
    # 중방과 하방. 두 칸의 경계를 덮는다
    if var == 0:
        # 만살창 너머의 별
        cv.rect(8, 10, 15, 12, INK).rect(9, 11, 13, 10, NIGHT[1]).rect(9, 16, 13, 5, NIGHT[2])
        for a, b, c in ((11, 12, WHITE), (18, 13, BLUE[4]), (14, 15, IVORY[3]), (20, 18, WHITE), (10, 18, BLUE[4])):
            cv.px(a, b, c)
        for i in (12, 16, 20):
            cv.rect(i - 1, 11, 1, 10, TEAL[1])
        for j in (13, 17):
            cv.rect(9, j + 1, 13, 1, TEAL[0])
    elif var == 1:
        cv.rect(8, 10, 16, 12, PURPLE[1]).rect(8, 12, 16, 10, PURPLE[2])
        for a, b, z in ((8, 11, False), (16, 10, True)):
            bat(cv, a, b, z)
    else:
        # 처마 안쪽에 매단 풍경
        cv.line([(15, 10), (15, 13)], BRASS[1])
        cv.grid(11, 11, ["....y....", "...yyz...", "..Yyyzz..", "..Yyyzz..", ".YYyyzzz.", ".kzzzzzk.", "....k....", "...yYz...", "..y.Y.z..", "....z...."], {"y": TEAL[2], "Y": TEAL[3], "z": TEAL[1], "k": BRASS[2]})
    # 아래 칸의 널판
    cv.rect(7, 26, 17, 14, PURPLE[0])
    cv.rect(8, 27, 15, 12, INK).rect(9, 28, 13, 10, LACQ[1]).rect(9, 28, 13, 1, LACQ[2]).rect(9, 28, 1, 10, LACQ[2])
    if var == 0:
        cv.grid(10, 30, ["...yyyyy...", ".yy.....yy.", "y....y....y", "y...yyy...y", ".yy.....yy.", "...yyyyy..."], {"y": BRASS[1]})
    elif var == 1:
        # 부서진 널 안에서 내다보는 눈
        cv.poly([(11, 29), (16, 28), (20, 31), (19, 36), (13, 37), (10, 33)], INK).line([(16, 28), (20, 31)], LACQ[3]).rect(13, 32, 2, 1, BRASS[3]).rect(17, 32, 2, 1, BRASS[3]).px(12, 36, LACQ[3])
    else:
        cv.rect(12, 28, 1, 10, LACQ[0]).rect(17, 28, 1, 10, LACQ[0]).rect(9, 32, 13, 2, TEAL[0]).rect(9, 32, 13, 1, TEAL[1]).rect(14, 31, 3, 4, BRASS[1]).rect(14, 31, 2, 1, BRASS[3])
    # 처마와 창방
    cv.rect(0, 0, T, 5, VOID[1])
    for i in range(3):
        crest(cv, i * 8 + 1, -1)
        cv.rect(i * 8 + 7, 1, 2, 2, STEEL[1]).rect(i * 8 + 7, 3, 2, 1, STEEL[0])
    cv.rect(0, 5, T, 1, INK).rect(0, 6, T, 4, TEAL[1]).rect(0, 6, T, 1, TEAL[2]).rect(0, 9, T, 1, TEAL[0])
    # 머리초. 기둥 위에 붉은 꽃과 금띠
    cv.grid(9, 6, ["y.rrr.b.rrr.y", "yrooorbrooory", "y.rrr.b.rrr.y"], {"y": BRASS[2], "r": RED[2], "o": BRASS[3], "b": BLUE[3]})
    cv.rect(0, 10, T, 1, INK)
    for j, c in ((22, TEAL[2]), (23, TEAL[1]), (24, TEAL[0]), (25, INK)):
        cv.rect(0, j, T, 1, c)
    cv.rect(10, 23, 11, 1, BRASS[1]).rect(12, 23, 2, 1, BRASS[3]).rect(17, 23, 2, 1, BRASS[3])
    # 기둥
    cv.rect(7, 10, 1, 31, INK)
    post(cv, 0, 6, 7, 35, 9205, 0.2, (3, 16, 31))
    cv.rect(0, 6, 7, 1, TEAL[3])
    # 주춧돌
    n = fbm(x, y, 4, 2.4, 9230 + var, 2) - 0.5
    edge = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    lay(cv, clean(np.clip(np.floor(4.2 - (y - 40) / 7 * 2.6 + n * 1.6 * edge), 1, 5)), STONE, (y >= 41) & (y < 47))
    cv.rect(0, 40, T, 1, INK).rect(0, 41, T, 1, IVORY[1]).rect(0, 47, T, 1, INK)
    cv.rect((5, 15, 11)[var], 42, 1, 5, STEEL[0])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def bell() -> Cv:
    """땅에 내려앉은 금 간 종. 아가리 한쪽이 떨어져 나갔다"""
    w, h = 48, 56
    cv = Cv(w, h)
    one = Cv(w, h)
    at, m = bronze(one, 20.5, 14, 36, 18.5, 9300, 9, (0.05, 0.09), 0.38, 0.1)
    # 구멍이 보이는 고리라야 멀리서도 종으로 읽힌다
    x, y = mesh(w, h)
    loop = Cv(w, h)
    d = np.hypot((x - 18.8) / 6.4, (y - 9.5) / 7.2)
    lay(loop, np.clip(np.floor(3.4 - (x - 19) / 5 - (y - 9) / 7), 1, 5), GOLD, (d < 1) & (d > 0.52))
    loop.oval(16, 1, 5, 4, BRASS[3]).px(17, 2, FIRE[4]).px(20, 4, BRASS[1])
    cv.paste(loop, 0, 0)
    over(cv, one)
    # 번개처럼 갈라진 금과 떨어져 나간 이
    crack = [at(0.30, 1.0), at(0.22, 0.86), at(0.36, 0.74), at(0.20, 0.60), at(0.32, 0.47), at(0.22, 0.36)]
    cv.line(crack, INK, 2).line([(a - 1, b) for a, b in crack[1:]], BRASS[3])
    a, b = at(0.30, 0.98)
    cv.poly([(a - 4, b + 5), (a - 2, b - 5), (a + 1, b - 7), (a + 5, b - 2), (a + 6, b + 5)], INK)
    # 떨어진 조각과 부서진 돌
    cv.poly([(36, 54), (38, 48), (44, 50), (45, 54)], BRASS[1]).line([(36, 53), (38, 48), (43, 50)], BRASS[3]).line([(37, 54), (45, 54)], BRASS[0])
    for px, py, pw, ph in ((3, 48, 8, 6), (9, 50, 6, 4), (29, 51, 6, 3)):
        cv.oval(px - 1, py - 1, pw + 2, ph + 2, INK)
        ball(cv, px + pw / 2 - 0.5, py + ph / 2, pw / 2, ph / 2 + 0.6, STONE[1:6], 0.05)
    cv.rect(0, 54, w, 1, None)
    return ink(cv)


def drum() -> Cv:
    """구름 다리에 올린 큰 법고. 북면에 연꽃을 그렸다"""
    w, h = 48, 54
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 구름 모양 다리
    one = Cv(w, h)
    for s in (-1, 1):
        for a, b, r in smooth([(23.5 + s * 10, 34, 3), (23.5 + s * 14, 41, 3), (23.5 + s * 12, 46, 2.6), (23.5 + s * 17, 50.5, 2.4)], 10):
            lay(one, np.clip(np.floor(3.1 - (x - a) / r * 0.9 - (y - b) / r * 0.8 - (s > 0) * 0.6), 1, 5), POST, np.hypot(x - a, y - b) < r)
        ball(one, 23.5 + s * 17.5, 49.5, 3.6, 3.2, GOLD[1:5], 0.0 if s < 0 else -0.15)
    one.rect(13, 42, 22, 4, LACQ[2]).rect(13, 42, 22, 1, LACQ[4]).rect(13, 45, 22, 1, LACQ[0])
    for i in range(16, 33, 5):
        one.rect(i, 43, 2, 2, BRASS[2]).px(i, 43, BRASS[3])
    over(cv, one)
    # 북통의 옆면과 북면
    one = Cv(w, h)
    side = np.hypot((x - 26) / 18.6, (y - 21) / 19) < 1
    lay(one, clean(np.clip(np.floor(3.6 - (y - 21) / 12 + (fbm(x, y, 6, 3, 9310, 2) - 0.5)), 1, 5)), POST, side)
    for i in range(7):
        a = -1.1 + i * 0.37
        px, py = round(26 + 17 * math.cos(a)), round(21 + 17.4 * math.sin(a))
        one.rect(px - 1, py - 1, 3, 3, RED[2]).px(px, py, BRASS[3])
    d = np.hypot((x - 21) / 17.4, (y - 21) / 18.4)
    lay(one, np.clip(np.floor(3.0 - (x - 21 + y - 21) / 13), 0, 3), [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], d < 1)
    skin = d < 0.86
    lay(one, clean(np.clip(np.floor(3.4 - (x - 21 + y - 21) / 11 + (fbm(x, y, 7, 6, 9311, 2) - 0.5) * 1.4), 0, 4)), HIDE, skin)
    for k in range(20):
        a = math.tau * k / 20
        one.px(round(21 + 16.2 * math.cos(a)), round(21 + 17.1 * math.sin(a)), BRASS[3] if math.cos(a) + math.sin(a) < 0.5 else BRASS[1])
    # 연꽃 여덟 잎
    dx, dy = x - 21, (y - 21) * 0.95
    rad, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    lobes = np.abs(np.cos(ang * 4))
    lay(one, x * 0, [TEAL[1]], skin & (rad < 7 + 4.6 * np.abs(np.sin(ang * 4)) ** 0.8) & (rad > 5))
    lay(one, np.where(rad < 4 + 4.2 * lobes, 1, 0), [RED[1], RED[2]], skin & (rad < 5 + 5.4 * lobes ** 0.8))
    lay(one, x * 0, [ROSE[2]], skin & (rad < 3 + 3.2 * lobes) & (rad > 3))
    lay(one, (dx + dy < 0) + 0.0, [BRASS[1], BRASS[3]], rad < 3.4)
    over(cv, one)
    # 기대 놓은 북채
    cv.line([(39, 51), (46, 33)], INK, 3).line([(38, 51), (45, 33)], DIRT[3], 2)
    cv.oval(42, 27, 6, 7, INK).oval(43, 28, 4, 5, IVORY[2]).px(43, 29, IVORY[3])
    return ink(cv)


def plate_mask(w: int, h: int, cx: float, cy: float, s: float) -> np.ndarray:
    """구름 모양 운판의 윤곽. 뭉게뭉게 솟은 머리와 납작한 바닥. s가 1보다 작으면 둘레를 고르게 깎는다"""
    x, y = mesh(w, h)
    m = np.zeros((h, w), bool)
    grow = (s - 1) * 10
    for a, b, r in ((-1.5, -4.5, 6.8), (6.4, -1.6, 5.2), (-8.0, 0.4, 5.0), (-9.6, 4.6, 4.2), (9.4, 4.0, 4.8), (0, 3, 6)):
        m |= np.hypot(x - cx - a, y - cy - b) < r + grow
    return (m | ((np.abs(x - cx) < 9.6) & (y > cy))) & (y < cy + 8.6 + grow)


def cloud() -> Cv:
    """구름 모양 청동판을 매단 틀"""
    w, h = 42, 46
    cv = Cv(w, h)
    for px in (4, 33):
        post(cv, px, 6, 4, 37, 9320 + px, 0.3 if px < 9 else -0.4, (4, 32))
        cv.rect(px - 1, 6, 1, 37, INK).rect(px + 4, 6, 1, 37, INK)
        cv.rect(px - 3, 42, 10, 3, STONE[3]).rect(px - 3, 42, 9, 1, STONE[5]).rect(px - 3, 44, 10, 1, STONE[1])
    # 기와를 얹은 가로대
    cv.poly([(1, 6), (3, 2), (38, 2), (40, 6)], TILE[3]).rect(3, 2, 35, 1, TILE[5])
    for i in range(4, 39, 5):
        cv.rect(i, 3, 1, 3, TILE[1]).rect(i + 1, 5, 3, 2, TILE[4]).px(i + 2, 5, BRASS[2])
    cv.rect(7, 8, 27, 3, LACQ[2]).rect(7, 8, 27, 1, LACQ[4]).rect(7, 10, 27, 1, LACQ[0])
    one = Cv(w, h)
    for px in (14, 26):
        one.line([(px, 10), (px, 16)], PAPER[2]).px(px, 12, DIRT[2]).px(px, 14, DIRT[2])
    m = plate_mask(w, h, 20.5, 26.5, 1.0)
    x, y = mesh(w, h)
    n = fbm(x, y, 4, 4, 9322, 2) - 0.5
    lev = 3.6 - (x - 20) / 9 - (y - 27) / 11 + n * 1.6
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), VERD, m)
    core = plate_mask(w, h, 20.5, 26.5, 0.86)
    lay(one, np.clip(np.floor(3.9 - (x - 20) / 10 - (y - 27) / 12), 1, 5), GOLD, m & ~core)
    # 뭉게구름의 말린 결
    curl = [".aaaa.", "a....a", "a.aa.a", "a..a.a", ".aaa.a"]
    one.grid(9, 26, curl, {"a": BRASS[3]}).grid(26, 25, [r[::-1] for r in curl], {"a": BRASS[2]}).grid(16, 18, curl, {"a": BRASS[3]})
    # 치는 자리의 놋 혹과 아래에 단 술
    one.oval(16, 26, 9, 8, INK).oval(17, 27, 7, 6, BRASS[2]).oval(17, 27, 5, 4, BRASS[3]).rect(18, 28, 2, 1, FIRE[4])
    one.rect(20, 35, 1, 3, BRASS[2]).rect(19, 38, 3, 2, BRASS[3]).rect(19, 40, 1, 3, RED[2]).rect(20, 40, 1, 3, RED[3]).rect(21, 40, 1, 3, RED[1])
    over(cv, one)
    return ink(cv)


def striker() -> Cv:
    """종 치는 통나무. 밧줄이 끊겨 받침돌 위에 내려앉았다"""
    w, h = 62, 30
    cv = Cv(w, h)
    for px in (14, 42):
        # 바닥이 납작해야 바퀴가 아니라 받침돌로 읽힌다
        cv.poly([(px + 1, 20), (px + 9, 20), (px + 12, 24), (px + 12, 28), (px - 3, 28), (px - 3, 24)], STONE[2])
        cv.poly([(px + 1, 20), (px + 9, 20), (px + 10, 23), (px - 1, 23)], STONE[4]).rect(px - 2, 24, 6, 3, STONE[3]).rect(px + 8, 25, 4, 4, STONE[1])
    one = Cv(w, h)
    timber(one, (8, 16), (59, 13), 6.2, LOG, 9330, 0.5)
    # 앞머리에 두른 쇠테와 종에 닿아 눌린 자리
    x, y = mesh(w, h)
    for a, ww in ((13, 3), (19, 2)):
        lay(one, np.clip(np.floor(3.4 - (y - 15.5 + (x - 8) * 0.06) / 3.4), 0, 4), STEEL, alpha(one) & (x >= a) & (x < a + ww))
    face = np.hypot((x - 8) / 4.2, (y - 16) / 6.6)
    lay(one, np.clip(np.floor(face * 4.4), 0, 3), [DIRT[2], DIRT[4], DIRT[3], PAPER[2]], face < 1)
    one.line([(6, 13), (8, 16), (7, 19)], DIRT[1])
    over(cv, one)
    # 감긴 밧줄과 풀린 끝
    for a in (29, 46):
        one = Cv(w, h)
        for k in range(3):
            c = round(14.6 - (a - 30) * 0.06)
            for j in range(-7, 8):
                i = a + k * 2 + round(math.sqrt(max(0, 1 - (j / 7) ** 2)) * -1.4)
                one.rect(i, c + j, 2, 1, PAPER[3] if (j + k) % 3 == 0 else PAPER[1] if j < 4 else PAPER[0])
        over(cv, one)
    one = Cv(w, h)
    for a, b, r in smooth([(32, 8, 1.1), (31, 3.5, 1.1), (35, 2.6, 1.1), (39, 6, 1.1)], 8):
        lay(one, ((x + y) % 3 < 1) + 0.0, [PAPER[1], PAPER[3]], np.hypot(x - a, y - b) < r)
    one.dots([(40, 5), (41, 7), (40, 8)], PAPER[2])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """처마 끝을 떼어 세운 기둥에 매단 청동 등. 장마다 불빛과 흔들린 자리가 다르다"""
    w, h = 26, 44
    cv = Cv(w, h)
    post(cv, 18, 8, 4, 33, 9340, 0.4, (5, 28))
    cv.rect(15, 40, 10, 3, STONE[3]).rect(15, 40, 9, 1, STONE[5]).rect(15, 42, 10, 1, STONE[1])
    # 추녀와 기와
    cv.poly([(1, 3), (4, 6), (12, 7), (24, 7), (24, 4), (13, 4), (6, 3)], TILE[3]).line([(1, 3), (6, 4), (13, 4), (23, 4)], TILE[5]).rect(16, 1, 8, 3, TILE[4]).rect(16, 1, 7, 1, TILE[5])
    for i in (8, 12, 16, 20):
        cv.px(i, 6, TILE[1]).px(i, 5, TILE[1])
    cv.rect(8, 8, 16, 2, LACQ[2]).rect(8, 8, 15, 1, LACQ[4])
    dx = 0 if k == 0 else 1
    one = Cv(w, h)
    one.line([(9, 10), (9 + dx, 13)], BRASS[1])
    one.poly([(9 + dx, 12), (3 + dx, 17), (15 + dx, 17), (10 + dx, 12)], TEAL[1]).line([(9 + dx, 12), (3 + dx, 17)], TEAL[3]).rect(2 + dx, 17, 15, 1, BRASS[2])
    # 불빛을 머금은 등갓
    x, y = mesh(w, h)
    m = (np.abs(x - 9 - dx) <= 5.6 - np.abs(y - 23) * 0.12) & (y >= 18) & (y < 29)
    d = np.hypot((x - 9 - dx) / 6.5, (y - 24) / 7)
    glow = [BRASS[1], FOX[2], FIRE[3], BRASS[3], FIRE[4], WHITE]
    lay(one, np.clip(np.floor((5.9 if k == 0 else 4.7) - d * 3.6), 0, 5), glow, m)
    # 등갓에 뚫린 박쥐 무늬는 빛 속의 그림자로 보인다
    one.grid(5 + dx, 20, ["...k.k...", "...kkk...", "kk.kkk.kk", "kkkkkkkkk", "k.kkkkk.k", "...kkk...", "....k...."], {"k": LACQ[1]})
    one.rect(3 + dx, 29, 13, 2, TEAL[1]).rect(3 + dx, 29, 12, 1, BRASS[2]).rect(9 + dx, 31, 1, 2, BRASS[1])
    one.grid(8 + dx * 2 - 1, 33, [".y.", "yyz", "y.z"], {"y": BRASS[3], "z": BRASS[1]})
    over(cv, one)
    return ink(cv)


def heap() -> Cv:
    """떨어진 기와를 모아 쌓은 더미"""
    w, h = 48, 34
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤에 포갠 암키와. 옆에서 보면 휜 판이 겹겹이다
    for k in range(6):
        one = Cv(w, h)
        by = 30 - k * 3.6
        cx = 14 + (k % 2) * 1.6 - k * 0.2
        arc = by - 3.4 * np.clip(1 - ((x - cx) / 12.4) ** 2, 0, 1)
        m = (np.abs(x - cx) < 12.4) & (y >= arc - 1.4) & (y < arc + 1.8)
        lay(one, np.clip(np.floor(4.4 - (y - arc + 1.4) * 1.1 - (x - cx) / 14 - (k % 3 == 1) * 0.6), 1, 5), TILE, m)
        if k in (2, 4):
            lay(one, x * 0, [TEAL[1]], m & (fbm(x, y, 3, 3, 9350 + k, 1) > 0.66))
        over(cv, one)
    # 앞에 뉘어 쌓은 수키와. 둥근 막새 면이 보인다
    for a, b, r in ((27, 26, 6.2), (39.5, 26, 6.2), (33.5, 15.6, 6.2)):
        one = Cv(w, h)
        d = np.hypot(x - a, y - b)
        lay(one, np.clip(np.floor(3.9 - (x - a + y - b) / r * 1.2), 1, 5), TILE, d < r)
        lay(one, x * 0, [TILE[1]], (d < r - 1.4) & (d >= r - 2.4))
        ang = np.arctan2(y - b, x - a)
        lay(one, x * 0, [STEEL[1]], d < r - 2.4)
        lay(one, (x + y < a + b) + 0.0, [STEEL[2], STEEL[3]], (d < 1.6 + 2.2 * np.abs(np.cos(ang * 3))) & (d > 1.4))
        one.rect(round(a) - 1, round(b) - 1, 2, 2, BRASS[2]).px(round(a) - 1, round(b) - 1, BRASS[3])
        over(cv, one)
    # 꼭대기의 깨진 조각
    one = Cv(w, h)
    one.poly([(9, 9), (12, 3), (20, 5), (18, 9)], TILE[4]).line([(9, 8), (12, 3), (20, 5)], TILE[5]).line([(10, 9), (18, 9)], TILE[2])
    over(cv, one)
    return ink(cv)


SEAT = (160, 142)


def roof(cv: Cv, cx: int, y0: int, half: int, ridge: int, tall: int, lift: int, seed: int) -> None:
    """기와를 얹은 팔작지붕. half는 처마의 반너비, ridge는 용마루의 반너비, lift는 추녀가 들린 높이"""
    x, y = mesh(cv.w, cv.h)
    dx = np.abs(x - cx)
    eave = y0 + tall - lift * np.clip(dx / half, 0, 1) ** 2.6
    # 처마로 갈수록 너그럽게 퍼지는 지붕면
    v = np.clip((y - y0) / np.maximum(eave - y0, 1), 0, 1.001)
    wide = ridge + (half - ridge) * v ** 1.7
    m = (dx <= wide) & (y >= y0) & (y < eave)
    # 기왓골은 용마루에서 처마로 벌어진다
    u = (x - cx) / np.maximum(wide, 1) * (half / 6.4)
    f = u - np.floor(u)
    rows = (v * 7.0) % 1
    n = fbm(x, y, 9, 5, seed, 2) - 0.5
    lev = 3.0 + np.where(f < 0.56, 1.0 - np.abs(f - 0.24) * 2.6, -1.1) - (x - cx) / half * 0.8 + n * 1.5 - (rows < 0.16) * 0.9 - (1 - v) * 0.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), TILE, m)
    # 군데군데 푸른 이끼
    lay(cv, clean(np.clip(np.floor(lev), 1, 4)), VERD, m & (fbm(x, y, 8, 4, seed + 1, 2) > 0.68))
    # 처마 끝의 막새와 그 아래 부연
    for i in range(cx - half, cx + half + 1):
        e = round(y0 + tall - lift * (abs(i - cx) / half) ** 2.6)
        cv.rect(i, e, 1, 4, INK).rect(i, e + 4, 1, 3, LACQ[2] if (i - cx) % 5 in (0, 1, 2) else LACQ[0]).px(i, e + 4, INK)
        if (i - cx) % 5 == 1:
            cv.px(i, e + 6, BRASS[2])
    for i in range(-half + 1, half - 4, 8):
        e = round(y0 + tall - lift * (abs(i + 3) / half) ** 2.6)
        crest(cv, cx + i, e - 1)


def bird_mask(cv: Cv, x: int, y: int) -> None:
    """붉은 볏과 노란 부리의 새 탈. 16x17"""
    one = Cv(20, 21)
    one.oval(5, 6, 13, 13, BLUE[3]).oval(5, 6, 11, 11, BLUE[4]).oval(7, 13, 9, 6, IVORY[2])
    one.poly([(7, 8), (6, 3), (9, 5), (11, 1), (13, 5), (16, 3), (15, 8)], RED[2]).line([(6, 3), (7, 7)], RED[3]).line([(11, 1), (10, 6)], RED[3])
    one.oval(6, 8, 6, 6, WHITE).oval(12, 8, 5, 6, WHITE).rect(8, 10, 2, 2, INK).rect(13, 10, 2, 2, INK)
    one.poly([(1, 15), (9, 12), (12, 14), (9, 17)], BRASS[2]).line([(2, 15), (9, 12)], BRASS[3]).line([(3, 16), (9, 16)], BRASS[0])
    paste_in(cv, one.outline(), x, y)


def beast_mask(cv: Cv, x: int, y: int) -> None:
    """갈기를 두른 짐승 탈. 18x17"""
    one = Cv(21, 21)
    for k in range(12):
        a = math.tau * k / 12
        one.poly([(round(10 + 5 * math.cos(a - 0.5)), round(10 + 5 * math.sin(a - 0.5))), (round(10 + 9 * math.cos(a)), round(10 + 9 * math.sin(a))), (round(10 + 5 * math.cos(a + 0.5)), round(10 + 5 * math.sin(a + 0.5)))], FOX[1] if k % 2 else FOX[0])
    one.oval(2, 2, 5, 5, FOX[1]).oval(14, 2, 5, 5, FOX[1]).rect(4, 4, 2, 2, ROSE[1]).rect(15, 4, 2, 2, ROSE[1])
    one.oval(3, 3, 15, 15, FOX[1]).oval(4, 4, 12, 11, FOX[2]).rect(9, 4, 3, 3, FOX[3])
    # 치켜뜬 눈과 송곳니라야 작아도 해가 아니라 짐승으로 읽힌다
    one.grid(4, 6, [
        "kk.........kk",
        "kkkk.....kkkk",
        ".yykk...kkyy.",
        ".yyyk...kyyy.",
        ".....kkk.....",
        "...iikkkii...",
        "..iiiikiiii..",
        "..kwkkkkkwk..",
        "..kwkrrrkwk..",
        "...kkkkkkk...",
    ], {"k": INK, "y": BRASS[3], "i": IVORY[3], "w": WHITE, "r": RED[1]})
    paste_in(cv, one.outline(), x, y)


def windbell(cv: Cv, x: int, y: int) -> None:
    """추녀 끝의 풍경"""
    one = Cv(9, 17)
    one.line([(4, 1), (4, 3)], BRASS[1]).poly([(4, 3), (2, 6), (1, 9), (7, 9), (6, 6)], TEAL[1]).line([(3, 4), (1, 9)], TEAL[3]).rect(1, 9, 7, 1, BRASS[2]).line([(4, 10), (4, 12)], BRASS[1])
    one.grid(2, 12, [".yYz.", "yYYzz", ".yz.z"], {"y": BRASS[3], "Y": BRASS[2], "z": BRASS[1]})
    paste_in(cv, one.outline(), x, y)


def seat() -> Cv:
    """기둥 넷이 받친 종각과 큰 종. 용마루 양 끝에 새와 짐승의 탈이 등을 돌리고 앉았다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 종각 안의 어둠. 종 둘레만 금빛이 번진다
    halo = np.hypot((x - 80) / 52, (y - 92) / 44) + (fbm(x, y, 6, 5, 9400, 2) - 0.5) * 0.25
    lay(cv, np.clip(np.floor(4.2 - halo * 3.6), 0, 3), [VOID[1], PURPLE[0], LACQ[1], FOX[0]], (x >= 22) & (x < 138) & (y >= 50) & (y < 124))
    # 뒤 기둥과 난간
    for px in (45, 109):
        post(cv, px, 56, 6, 66, 9402 + px, -0.9, (10, 56))
        cv.rect(px - 1, 56, 1, 66, INK).rect(px + 6, 56, 1, 66, INK)
    for a, b in ((30, 45), (115, 130)):
        cv.rect(a, 101, b - a, 3, TEAL[0]).rect(a, 101, b - a, 1, TEAL[1]).rect(a, 112, b - a, 2, TEAL[0])
        for i in range(a + 2, b, 4):
            cv.rect(i, 104, 1, 14, TEAL[0])
    # 돌 기단. 두 단이고 윗면이 종의 빛을 받는다
    one = Cv(w, h)
    for x0, x1, y0, y1, s in ((8, 152, 118, 131, 1), (2, 158, 130, 141, 2)):
        m = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
        n = fbm(x, y, 7, 2.5, 9405 + s, 2) - 0.5
        slab_ = y < y0 + 5
        lev = np.where(slab_, 5.2 - np.abs(x - 80) / 60, 3.0 - (y - y0 - 5) / 9) + n * 1.8 - (x - 80) / 130
        lay(one, clean(np.clip(np.floor(lev), 1, 6)), STONE, m)
        one.rect(x0, y0 + 5, x1 - x0, 1, PURPLE[0])
        for i in range(x0 + 14 + s * 7, x1 - 4, 25):
            one.rect(i, y0 + 6, 1, y1 - y0 - 6, STEEL[0]).rect(i + 1, y0 + 6, 1, y1 - y0 - 7, STEEL[2])
    over(cv, one)
    warm = np.hypot((x - 80) / 44, (y - 121) / 4.4) < 1
    lay(cv, np.clip(np.floor(3 - np.hypot((x - 80) / 44, (y - 121) / 4.4) * 3), 0, 2), [PAPER[0], BRASS[2], BRASS[3]], warm & (y >= 118) & (y < 123))
    # 큰 종
    for px in (77, 81):
        cv.rect(px, 50, 2, 9, STEEL[2]).rect(px + 1, 50, 1, 9, STEEL[0])
    crown(cv, 80, 67, 7, 2.6)
    one = Cv(w, h)
    bronze(one, 80, 66, 48, 28, 9410, 0, (0.02, 0.05), 0.36, 0.45)
    over(cv, one)
    # 앞 기둥
    for px, s in ((20, 0), (128, 1)):
        one = Cv(w, h)
        post(one, px, 54, 12, 68, 9420 + s, 0.3 - s * 0.4, (12, 58))
        one.rect(px - 3, 119, 18, 6, STONE[3]).rect(px - 3, 119, 17, 2, STONE[5]).rect(px - 3, 124, 18, 1, STONE[1])
        over(cv, one)
    # 단청을 올린 창방과 공포
    cv.rect(13, 54, 134, 9, INK).rect(14, 55, 132, 7, TEAL[1]).rect(14, 55, 132, 1, TEAL[3]).rect(14, 61, 132, 1, TEAL[0])
    for i in range(20, 146, 24):
        cv.grid(i - 5, 56, ["y..rrr..y", "y.rooor.y", "yrobbbory", "y.rooor.y", "y..rrr..y"], {"y": BRASS[2], "r": RED[2], "o": BRASS[3], "b": BLUE[3]})
        cv.rect(i + 7, 58, 8 if i < 130 else 0, 1, BRASS[1])
    roof(cv, 80, 14, 77, 40, 33, 8, 9430)
    # 용마루
    one = Cv(w, h)
    one.rect(37, 9, 86, 7, TILE[3]).rect(37, 9, 86, 2, TILE[5]).rect(37, 12, 86, 1, TILE[1]).rect(37, 15, 86, 1, TILE[2])
    for i in range(44, 120, 9):
        one.rect(i, 13, 3, 2, BRASS[1]).px(i, 13, BRASS[3])
    over(cv, one)
    # 반은 깃, 반은 털인 둥근 부채 문장
    one = Cv(w, h)
    d = np.hypot(x - 80, y - 19)
    lay(one, (x < 80) + 0.0, [HAIR[1], IVORY[2]], d < 13)
    lay(one, x * 0, [IVORY[3]], (d < 13) & (x < 80) & ((x + y * 2) % 5 < 2))
    lay(one, x * 0, [BLUE[3]], (d < 13) & (x < 80) & ((x // 4 + y // 3) % 2 == 0) & (y % 3 == 0))
    lay(one, x * 0, [HAIR[2]], (d < 13) & (x >= 80) & ((x * 2 - y) % 6 < 2))
    lay(one, np.clip(np.floor(3.6 - (x - 80 + y - 19) / 14), 1, 4), GOLD, (d < 14.4) & (d >= 12))
    one.rect(79, 7, 2, 25, RED[2]).rect(79, 7, 1, 25, RED[3]).oval(77, 16, 6, 6, BRASS[2]).px(78, 17, FIRE[4])
    over(cv, one)
    bird_mask(cv, 26, -1)
    beast_mask(cv, 113, 0)
    windbell(cv, 3, 47)
    windbell(cv, 148, 47)
    return ink(cv)


def props() -> dict[str, Cv]:
    return {f"{ID}_bell": bell(), f"{ID}_drum": drum(), f"{ID}_cloud": cloud(), f"{ID}_log": striker(), f"{ID}_lamp0": lamp(0), f"{ID}_lamp1": lamp(1),
            f"{ID}_tiles": heap(), f"{ID}_seat": seat()}


# ---------------------------------------------------------------- 전투 배경

EYE = 80  # 벽의 가로줄이 모이는 눈높이
FLAT, LEAN = 76, 0.0058  # 정면으로 보이는 안쪽 벽의 반너비, 옆벽이 앞으로 다가오는 정도
BAYS = (76, 108, 155, 229)  # 가운데에서 기둥까지의 거리


def near_by(x: np.ndarray | float) -> np.ndarray | float:
    """벽의 그 자리가 얼마나 가까운가. 안쪽 벽이 1"""
    return 1 + np.maximum(np.abs(x - 240) - FLAT, 0) * LEAN


def storeys(cv: Cv) -> None:
    """층층이 올라가는 종루의 안벽. 눈높이에서 멀어질수록 가로줄이 벌어진다"""
    x, y = mesh(BW, BH)
    k = near_by(x)
    up = (EYE - y) / k
    n = fbm(x, y, 8, 6, 9600, 2) - 0.5
    lit = np.clip(1.25 - np.hypot((x - 240) / 150, (y - 62) / 86), 0, 1)
    wall = y < 122
    # 맨 위층은 트여서 별이 보인다
    sky_n = fbm(x, y, 34, 9, 9601, 3)
    lay(cv, clean(np.floor(np.clip(sky_n * 3.4 - 0.4, 0, 2.9)), 2), [NIGHT[0], NIGHT[1], BLUE[0]], wall)
    r = rng(9602)
    for _ in range(130):
        a, b = int(r.integers(0, BW)), int(r.integers(4, 60))
        c = (WHITE, IVORY[3], BLUE[4], NIGHT[4])[int(r.integers(4))]
        cv.px(a, b, c)
        if r.random() < 0.12:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cv.px(a + i, b + j, BLUE[3])
    # 아래층의 어둠. 종 쪽이 자줏빛으로 물든다
    lay(cv, clean(np.clip(np.floor(1.5 + n * 1.2 + lit * 1.7 - np.clip((up - 8) / 6, 0, 1)), 0, 3)), [VOID[1], PURPLE[0], PURPLE[1], ROSE[0]], wall & (up < 14))


def feast(cv: Cv, x0: int, x1: int, birds: bool, seed: int) -> None:
    """2층의 잔칫방. 왼쪽은 새들, 오른쪽은 짐승들이 상을 받았다. 불빛 앞의 그림자로만 보인다"""
    x, y = mesh(BW, BH)
    up = (EYE - y) / near_by(x)
    m = (x >= x0) & (x < x1) & (up >= 17) & (up < 37)
    c = (x0 + x1) / 2
    k = float(near_by(c))
    foot = EYE - 25 * k
    d = np.hypot((x - c) / ((x1 - x0) * 0.66), (y - foot) / (17 * k))
    lev = 5.4 - d * 3.6
    lay(cv, np.clip(np.floor(lev), 0, 4), [FOX[0], LACQ[3], FOX[1], FOX[2], FIRE[3]], m)
    s = LACQ[0]
    one = Cv(BW, BH)
    # 좁은 방에 여럿을 넣으면 한 덩이로 뭉친다
    n = {229: 3, 155: 2}.get(max(abs(x0 - 240), abs(x1 - 240)), 1)
    for i in range(n):
        a = x0 + (i + 0.5) * (x1 - x0) / n
        kk = float(near_by(a))
        base = EYE - 21 * kk
        q = kk * (2.7 + (i * 7 + seed) % 2 * 0.25)
        way = 1 if i < n / 2 else -1
        p = lambda u, v: (round(a + way * u * q), round(base - v * q))
        kind = (i + seed) % 3
        # 몸통과 머리
        one.poly([p(-0.95, 0), p(-0.8, 1.9), p(0, 2.5), p(0.8, 1.9), p(0.95, 0)], s)
        hy = 3.0 if not birds or kind != 1 else 4.1
        ax, ay = p(0.1, hy)
        rr = max(2, round(q * 0.85))
        one.oval(ax - rr, ay - rr, rr * 2 + 1, rr * 2 + 1, s)
        if birds:
            one.poly([p(0.6, hy + 0.4), p(2.0, hy - 0.05), p(0.6, hy - 0.45)], s)
            if kind == 0:
                one.poly([p(-0.6, hy + 0.6), p(-0.5, hy + 1.6), p(-0.05, hy + 1.1), p(0.2, hy + 1.8), p(0.5, hy + 1.0), p(0.8, hy + 1.3), p(0.7, hy + 0.5)], s)
            elif kind == 1:
                one.poly([p(-0.35, 2.2), p(-0.2, hy), p(0.4, hy), p(0.3, 2.2)], s)
            else:
                one.poly([p(-0.9, hy), p(-1.7, hy + 1.4), p(-0.2, hy + 0.9)], s)
        elif kind == 0:
            for e in (-0.55, 0.45):
                one.poly([p(e - 0.3, hy + 0.5), p(e - 0.25, hy + 2.3), p(e + 0.2, hy + 2.3), p(e + 0.35, hy + 0.5)], s)
        elif kind == 1:
            for e in (-0.75, 0.75):
                bx, by = p(e, hy + 0.85)
                rb = max(1, round(q * 0.38))
                one.oval(bx - rb, by - rb, rb * 2 + 1, rb * 2 + 1, s)
        else:
            one.poly([p(-0.9, hy + 0.2), p(-0.8, hy + 1.8), p(0, hy + 0.8), p(0.8, hy + 1.8), p(0.9, hy + 0.2)], s).poly([p(0.5, hy + 0.3), p(1.5, hy - 0.3), p(0.4, hy - 0.6)], s)
    cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(one.im), 0).astype(np.uint8), "RGBA"), 0, 0)


def frame(cv: Cv) -> None:
    """층을 나누는 들보, 난간, 기둥"""
    x, y = mesh(BW, BH)
    k = near_by(x)
    up = (EYE - y) / k
    far = np.abs(x - 240) >= FLAT - 12
    span = np.abs(x - 240)
    run = np.where(span > FLAT, (1 - 1 / k) / LEAN, span - FLAT)
    lit = np.clip(1.3 - np.hypot((x - 240) / 170, (y - 62) / 90), 0, 1)
    n = fbm(x, y, 9, 2, 9610, 2) - 0.5

    def level(lo: float, hi: float, bias: float) -> np.ndarray:
        return np.clip(np.floor(1.5 + bias + (up - lo) / (hi - lo) * 2.6 + lit * 1.2 + n * 1.1), 0, 5)
    # 난간. 낮은 살과 손잡이
    for lo, hi in ((17.5, 22.5), (41, 46.5)):
        rail = far & (up >= hi - 1.8) & (up < hi)
        bar = far & (up >= lo) & (up < hi) & ((run % 4.5) < 1.1)
        lay(cv, x * 0, [TEAL[0]], bar)
        lay(cv, level(hi - 1.8, hi, 0.3), POST, rail)
    # 들보와 단청 띠
    for lo, hi in ((13, 18), (36.5, 41.5)):
        m = far & (up >= lo) & (up < hi)
        lay(cv, level(lo, hi, 0.0), POST, m)
        lay(cv, x * 0, [INK], far & (np.abs(up - lo) * k < 0.8))
        mid = m & (np.abs(up - (lo + hi) / 2) < 1.2)
        pat = (run + 1.5) % 13.5
        lay(cv, x * 0, [BRASS[1]], mid & (pat > 3.4))
        lay(cv, (lit > 0.35) + 0.0, [RED[1], RED[2]], m & (pat < 3) & (np.abs(up - (lo + hi) / 2) < 1.8))
        lay(cv, x * 0, [BRASS[3]], mid & (np.abs(pat - 1.5) < 0.6) & (np.abs(up - (lo + hi) / 2) < 0.7))
    # 기둥. 가까울수록 굵다
    for d in BAYS[:3]:
        for s in (-1, 1):
            px = 240 + s * d
            kk = float(near_by(px))
            half = 3.1 * kk
            u = (x - px) / half
            m = (np.abs(u) < 1) & (up < 62) & (y < EYE + 18 * kk)
            # 종의 금빛은 가운데 쪽에서 온다
            warm = (u * -s) > 0.42
            lev = 2.4 - u * s * 1.5 + (fbm(x + d, y, 2, 13, 9620 + d, 2) - 0.5) * 1.6
            lay(cv, clean(np.clip(np.floor(lev), 0, 4)), POST, m)
            if d < 150:
                lay(cv, x * 0, [BRASS[1]], m & warm & (up < 40))
            lay(cv, x * 0, [INK], (np.abs(u) >= 1) & (np.abs(u) < 1 + 1.1 / half) & (up < 62) & (y < EYE + 18 * kk))
            for b in (10.5, 34):
                lay(cv, np.clip(np.floor(3 - u * -s * -1.2), 1, 4), GOLD, m & (np.abs(up - b) < 1.0))
            foot = round(EYE + 18 * kk)
            cv.rect(round(px - half - 2), foot - 3, round(half * 2 + 5), 4, STONE[2]).rect(round(px - half - 2), foot - 3, round(half * 2 + 5), 1, STONE[4])


def king_shadow(cv: Cv) -> None:
    """들보에 거꾸로 매달려 종을 등진 박쥐 대감. 한 손에 새 탈, 한 손에 짐승 탈"""
    one = Cv(BW, BH)
    c = INK
    p = lambda a, b: (round(240 + a), round(b))
    # 반쯤 편 날개. 살마다 끝이 뾰족하고 사이가 패었다
    for s in (-1, 1):
        one.poly([p(6 * s, 24), p(26 * s, 17), p(45 * s, 24), p(52 * s, 44), p(43 * s, 40), p(38 * s, 51), p(30 * s, 42), p(23 * s, 54), p(17 * s, 43), p(8 * s, 52)], c)
    # 두 발과 몸통. 두루마기 자락이 아래로 흘러내렸다
    for s in (-1, 1):
        one.poly([p(3 * s, 12), p(7 * s, 12), p(8 * s, 24), p(3 * s, 24)], c)
        one.poly([p(8 * s, 42), p(10 * s, 47), p(33 * s, 62), p(35 * s, 59)], c)
    one.poly([p(-8, 20), p(8, 20), p(13, 34), p(11, 52), p(-11, 52), p(-13, 34)], c)
    # 머리와 큰 귀, 감투
    one.oval(229, 49, 23, 19, c)
    for s in (-1, 1):
        one.poly([p(4 * s, 63), p(11 * s, 57), p(16 * s, 79), p(9 * s, 76)], c)
    one.poly([p(-7, 65), p(7, 65), p(6, 72), p(3, 75), p(-3, 75), p(-6, 72)], c)
    cv.paste(one, 0, 0)
    # 그림자 속에서도 읽히는 것. 날개의 살, 눈, 송곳니, 옷고름
    for s in (-1, 1):
        for a, b in ((44, 25), (37, 47), (23, 50)):
            cv.line([p(26 * s, 18), p(a * s, b)], PURPLE[1])
        cv.poly([p(3 * s, 60), p(9 * s, 57), p(8 * s, 61), p(4 * s, 62)], BRASS[3])
        cv.px(240 + 6 * s, 60, INK).px(240 + 3 * s, 53, WHITE).px(240 + 3 * s, 52, WHITE)
        cv.line([p(9 * s, 63), p(13 * s, 75)], ROSE[0])
    cv.line([p(-4, 54), p(4, 54)], RED[1]).rect(231, 40, 19, 2, RED[1]).rect(231, 67, 19, 1, BRASS[1])
    # 두 탈은 바로 서 있다
    bird_mask(cv, 240 - 47, 53)
    beast_mask(cv, 240 + 27, 53)


def hanging_log(cv: Cv) -> None:
    """종을 겨눈 큰 통나무. 두 가닥 밧줄에 매달렸다"""
    for px in (344, 400):
        for j in range(12, 78):
            cv.rect(px, j, 2, 1, (PAPER[2], PAPER[1], DIRT[2])[j % 3])
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    timber(one, (324, 84), (432, 81), 7.4, LOG, 9640, 0.2)
    m = alpha(one)
    for a in (332, 341):
        lay(one, np.clip(np.floor(3.0 - (y - 83) / 4), 0, 4), STEEL, m & (x >= a) & (x < a + 4))
    for a in (346, 402):
        lay(one, ((x + y) % 3), [PAPER[0], PAPER[1], PAPER[2]], m & (np.abs(x - a) < 3.4))
    d = np.hypot((x - 324) / 4.6, (y - 84) / 7.8)
    lay(one, np.clip(np.floor(d * 4), 0, 3), [DIRT[2], DIRT[4], DIRT[3], BRASS[3]], d < 1)
    over(cv, one)


# 마당의 빛깔과 같은 자리의 돌 틈 빛깔
GLOW = [VOID[1], PURPLE[0], PURPLE[1], HAIR[2], HAIR[2], HAIR[3], PAPER[0], BRASS[2]]
DEEP = [VOID[1], VOID[1], PURPLE[0], ROCK[2], ROCK[2], HAIR[2], ROCK[3], PAPER[0]]


def ground(cv: Cv) -> None:
    """닳은 박석 마당. 종 아래에서 번진 금빛이 가운데를 밝힌다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    foot = EYE + 18 * near_by(x)
    where = y >= np.round(foot)
    n = fbm(u, v, 26, 4.2, 9701, 3) - 0.5
    fine = fbm(u, v, 7, 1.3, 9702, 2) - 0.5
    # 어긋나게 깐 큰 돌
    pl, bay = 12.0, 40.0
    row = np.floor(v / pl).astype(int)
    fv = v - row * pl
    shift = rng(9703).random(64)[row % 64] * bay
    col = np.floor((u + shift) / bay).astype(int)
    fu = (u + shift) - col * bay
    tone = rng(9704).random((64, 64))[row % 64, col % 64] - 0.5
    calm = np.clip(1.35 - ((x - 240) / 205) ** 2 - ((y - 174) / 72) ** 2, 0, 1)
    # 빛은 종 아래에서 부챗살로 번져 앞으로 올수록 자줏빛에 잠긴다
    # 돌마다 한가운데의 밝기를 따르게 해 빛의 가장자리가 얼룩이 아니라 돌의 모서리에서 끊긴다
    deep = 9000 / ((row + 0.5) * pl)
    cx, cy = 240 + ((col + 0.5) * bay - shift) * deep / 100, 52 + deep
    whole = np.clip((y - 112) / 24, 0, 1) * 0.8
    px, py = x + (cx - x) * whole, y + (cy - y) * whole
    d = np.hypot((px - 240) / 262, (py - 96) / 158) + tone * (0.16 - calm * 0.10) - (n * 0.26 + fine * 0.10) * (1 - whole)
    lev = np.interp(d, [0, 0.10, 0.20, 0.34, 0.68, 0.71, 1.14, 1.32], [7, 6, 5, 4, 3, 2, 1, 0])
    # 단계의 경계를 자리대로 끊는다
    lev = np.ceil(np.clip(lev, 0, 7) - 1e-6)
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    keep = fbm(u, v, 13, 3, 9705, 2) > 0.40
    gap = ((fv * per_v < 1.0) & (per_v > 0.42) & keep) | ((fu * per_u < 1.0) & (y > 112))
    lev = clean(lev, 1)
    # 자줏빛 돌은 종을 보는 먼 쪽 모서리만 빛을 받는다
    lip = ((pl - fv) * per_v < 1.0) & (y > 118) & (fbm(u, v, 9, 3, 9706, 1) > 0.42)
    lev = np.where(lip & (lev == 2), 3, lev)
    # 종소리의 파문. 돌에 새긴 듯 한 단계만 밝은 고리가 군데군데 끊기며 퍼진다
    for k, r in enumerate((0.40, 0.62, 0.90)):
        ring = np.hypot((x - 240) / 262, (y - 96) / 118)
        arc = (np.abs(ring - r) * 118 < 0.55 + (y - 96) / 200) & (fbm(x, y, 26, 9, 9710 + k, 1) > 0.42) & (y > 112)
        lev = np.where(arc & (lev >= 2) & (lev < 6), lev + 1 + (lev == 2), lev)
    lay(cv, lev, GLOW, where)
    lay(cv, lev, DEEP, where & gap)
    # 자줏빛 돌에 앉은 얼룩. 지도의 바닥과 같은 무늬라야 한곳으로 읽힌다
    r = rng(9720)
    for i in range(420):
        a, b = int(r.integers(0, BW - 8)), int(r.integers(120, BH - 3))
        rows = FLECKS[int(r.integers(len(FLECKS)))][:1 if b < 160 else 2]
        if ((lev == 2) & ~gap)[b:b + 2, a:a + 7].all():
            cv.grid(a, b, rows, {"m": ROSE[0] if i % 3 == 1 else HAIR[2]})


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, VOID[1])
    storeys(cv)
    for i, (a, b) in enumerate(((BAYS[2], BAYS[3]), (BAYS[1], BAYS[2]), (BAYS[0], BAYS[1]))):
        feast(cv, 240 - b, 240 - a, True, 9650 + i)
        feast(cv, 240 + a, 240 + b, False, 9660 + i)
    frame(cv)
    ground(cv)
    # 큰 종
    x, y = mesh(BW, BH)
    crown(cv, 240, 22, 12, 4)
    one = Cv(BW, BH)
    glow = 0.7 * np.clip(1 - np.abs(y - 80) / 46, 0, 1)
    bronze(one, 240, 18, 72, 68, 9670, 0, (-0.05, 0.03), 0.36, 0.0, False, glow)
    # 땅에서 뜬 아가리 안쪽의 어둠과 거기서 새는 빛
    lay(cv, x * 0, [INK], np.hypot((x - 240) / 67, (y - 91) / 5.4) < 1)
    lay(cv, x * 0, [FIRE[3]], (np.hypot((x - 240) / 52, (y - 97.5) / 2.6) < 1))
    lay(cv, x * 0, [FIRE[4]], (np.hypot((x - 240) / 34, (y - 97.5) / 1.6) < 1))
    over(cv, one)
    # 맨 앞의 굵은 들보
    cv.rect(0, 3, BW, 12, INK)
    n = fbm(x, y, 14, 2, 9680, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(4.2 - (y - 4) / 3.2 + n * 1.4 - np.abs(x - 240) / 260), 0, 5)), POST, (y >= 4) & (y < 14))
    for i in range(0, BW, 48):
        cv.rect(i - 9, 7, 19, 4, BRASS[1]).rect(i - 9, 7, 19, 1, BRASS[2]).rect(i - 5, 5, 10, 8, RED[1]).rect(i - 5, 5, 9, 1, RED[2]).oval(i - 3, 6, 6, 6, BRASS[2]).px(i - 2, 7, FIRE[4]).rect(i + 20, 8, 8, 2, BLUE[2]).rect(i + 20, 8, 8, 1, BLUE[3])
    cv.rect(0, 0, BW, 3, VOID[1])
    # 들보마다 매달린 그림자
    for a, b, s, k in ((143, 15, 17, 1), (166, 15, 14, 2), (313, 15, 14, 1), (338, 15, 17, 0)):
        shadow_bat(cv, a, b, s, INK, BRASS[3] if k != 2 else None, k)
    for a, s, k in ((34, 25, 1), (62, 23, 0), (98, 20, 1), (120, 17, 2), (147, 15, 1), (448, 25, 1)):
        b = round(EYE - 13 * float(near_by(a)))
        shadow_bat(cv, a, b, s, VOID[0], BRASS[2] if k != 2 else None, k)
    hanging_log(cv)
    for a, s, k in ((366, 14, 1), (381, 12, 2), (418, 15, 1)):
        shadow_bat(cv, a, 90, s, INK, BRASS[3] if k != 2 else None, k)
    king_shadow(cv)
    # 양옆의 가까운 기둥
    for s in (0, 1):
        one = Cv(BW, BH)
        px = -8 if s == 0 else BW - 22
        post(one, px, 3, 30, 118, 9690 + s, 0.2, (16, 92))
        one.oval(px - 7, 114, 44, 16, STONE[3]).oval(px - 7, 112, 44, 13, STONE[5]).oval(px - 1, 113, 32, 8, STONE[4])
        over(cv, one)
        cv.rect(0, 0, BW, 3, VOID[1])
    ps = props()

    def put(name: str, px: int, py: int) -> None:
        im = ps[f"{ID}_{name}"]
        cv.oval(px + 1, py + im.h - 5, im.w - 2, 7, VOID[1])
        paste_in(cv, im, px, py)
    put("drum", 0, 112)
    put("cloud", 437, 108)
    # 등은 뒤 소품의 발과 떨어뜨려 세워 한 덩이로 붙어 보이지 않게 한다
    put("lamp0", 22, 170)
    put("lamp0", 453, 158)
    put("tiles", -6, 207)
    put("bell", 424, 186)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

# 키 큰 자리의 지붕까지 보이게 위에 벽을 넉넉히 둔다
SKY = 2
PLAN = ["####################"] * SKY + ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_granary.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in range(6)]


def king(row: int = 0) -> tuple[Image.Image, int, int]:
    name = "boss_batlord" if (OUT / "boss_batlord.png").exists() and (SHEETS / "boss_batlord.json").exists() else "boss_wellfrog"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, row, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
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
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 3), ("drum", 4, 3), ("cloud", 8, 3), ("bell", 2, 6), ("lamp0", 9, 3), ("lamp1", 16, 8), ("log", 14, 10), ("tiles", 16, 6),
        ("tiles", 6, 9), ("bell", 13, 8), ("lamp0", 6, 5), ("drum", 3, 9), ("log", 9, 9))]
    put += [(gate().im, 6, 2, None), (chest(False).im, 1, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (8, 8)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (7, 5), (14, 7), (10, 10), (12, 8), (11, 5)))]
    im, ox, oy = king()
    put.append((im, 13, 4, (ox, oy)))
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, (j + SKY) * T + 21
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def battle(back: Cv, lord: int) -> Cv:
    """lord가 0보다 작으면 몹 여섯, 아니면 그 모습의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if lord >= 0:
        im, ox, oy = king(lord)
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
    cv, r = Cv(20 * T, 8 * T), rng(9950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def wide(back: Cv) -> Cv:
    """넓은 화면. 게임처럼 좌우로 뒤집어 양옆에 이어 붙인다"""
    cv = Cv(BW + 240, BH)
    side = back.flip().im
    cv.im.paste(side.crop((BW - 120, 0, BW, BH)), (0, 0))
    cv.im.paste(back.im, (120, 0))
    cv.im.paste(side.crop((0, 0, 120, BH)), (BW + 120, 0))
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[1])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"bell": (48, 56), "drum": (48, 54), "cloud": (42, 46), "log": (62, 30), "lamp0": (26, 44), "lamp1": (26, 44), "tiles": (48, 34), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=PURPLE[1])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 1).im, out / "battle_king.png", 3)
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
