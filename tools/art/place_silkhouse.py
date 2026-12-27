"""누에 치던 집(silkhouse)의 타일, 소품, 전투 배경을 그린다. 연보라 그늘이 진 흰 비단과 등잔 빛을 머금은 고치의 방이다.

실행: python3 tools/art/place_silkhouse.py [미리보기 폴더]
- 출력: public/assets/의 tiles_silkhouse·props_silkhouse(png)와 bg_silkhouse.png, tools/art/sheets/의 json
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
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, HORIZON, T, alpha, check, chest, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in, rng, spots

ID = "silkhouse"
HAIR, ROCK, DIRT, PAPER, IVORY, STEEL = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["steel"]
BRASS, RED, FIRE, FOX, LACQ, ROSE = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["rose"]
PURPLE, GRASS, LEAF, TEAL, NIGHT, BLUE = PAL["purple"], PAL["grass"], PAL["leaf"], PAL["teal"], PAL["night"], PAL["blue"]
CREAM, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
SILK = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4], STEEL[4], WHITE]
DUSK = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4], STEEL[4]]
WARM = [PURPLE[2], ROSE[2], CREAM, CREAM, IVORY[3], WHITE]
AMBER = [FOX[1], FOX[2], FOX[3], CREAM, FIRE[4], WHITE]
WOOD = [HAIR[0], LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3]]
CANE = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]

# ---------------------------------------------------------------- 함께 쓰는 붓

def pleats(s: np.ndarray, seed: int, fold: float) -> np.ndarray:
    """천의 세로 주름. 폭이 제각각이고 등은 둥글고 골은 오른쪽에서 급하게 떨어진다. 0~1"""
    r = rng(seed)
    wide = r.uniform(0.55, 1.6, 240) * fold
    at = np.cumsum(wide) - 20 * fold
    i = np.clip(np.searchsorted(at, s.ravel(), side="right"), 1, 239)
    t = ((s.ravel() - at[i - 1]) / wide[i]).reshape(s.shape)
    deep = r.uniform(0.55, 1, 240)[i].reshape(s.shape)
    b = np.where(t < 0.36, 0.55 + 0.45 * np.sin(t / 0.36 * math.pi / 2), np.cos(np.clip((t - 0.36) / 0.64, 0, 1) * math.pi / 2) ** 0.8)
    return 1 - (1 - b) * deep


def cloth(cv: Cv, mask: np.ndarray, s: np.ndarray, seed: int, fold: float, ramp: list[str] = SILK, bias: np.ndarray | float = 0.0,
          warm: np.ndarray | None = None, amp: float = 4.6) -> None:
    """주름 잡힌 비단. s는 폭 방향의 자리, warm은 등잔 빛을 받는 자리"""
    lev = clean(np.clip(np.floor(1.3 + pleats(s, seed, fold) * amp + bias), 0, 5))
    lay(cv, lev, ramp, mask)
    if warm is not None:
        lay(cv, lev, WARM, mask & warm)


def cocoon(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str] = SILK, bias: float = 0.0, line: str | None = PURPLE[0], seed: int = 0) -> None:
    """허리가 살짝 잘록한 고치. 실 올이 비스듬히 감겼다"""
    # 배경에는 수백 개를 매달므로 제 크기의 작은 캔버스에 그려 얹는다
    x0, y0 = math.floor(cx - rx) - 2, math.floor(cy - ry) - 2
    one = Cv(math.ceil(rx * 2) + 5, math.ceil(ry * 2) + 5)
    x, y = mesh(one.w, one.h)
    x, y = x + x0, y + y0
    a, b = (x - cx) / rx, (y - cy) / ry
    along = a if rx >= ry else b
    across = b if rx >= ry else a
    waist = 1 - 0.13 * np.exp(-((along / 0.3) ** 2))
    d = np.hypot(along, across / waist)
    lev = (0.66 - a * 0.26 - b * 0.42 + bias) * 6
    lev = lev - 0.9 * ((np.floor(x + y * 2 + seed) % 5 == 0) & (d > 0.25) & (max(rx, ry) > 4))
    lay(one, np.clip(np.floor(lev), 0, 5), ramp, d < 1)
    paste_in(cv, one.outline(line) if line else one, x0, y0)


def twine(cv: Cv, pts: Sequence[tuple[float, float]], edge: str | None = INK, n: int = 14) -> None:
    """붉은 실. 위쪽 올이 밝다"""
    one = Cv(cv.w, cv.h)
    path = [(round(a), round(b)) for a, b, _ in smooth([(a, b, 1) for a, b in pts], n)]
    one.line(path, RED[2])
    for k, (a, b) in enumerate(path):
        if k % 5 == 0:
            one.px(a, b, RED[3])
    if edge:
        one.outline(edge)
    cv.paste(one, 0, 0)


def bow(cv: Cv, x: int, y: int, big: bool = False) -> None:
    """붉은 실로 맨 나비매듭. 7x6 또는 13x11"""
    if big:
        rows = [".RR.....RR...", "RrrR...RrrR..", "RrorR.RrorR..", "RrrrRrRrrrR..", ".RRRrorRRR...", "...RrrrR.....", "..Rr.R.rR....", ".Rr..R..rR...", ".R...r...R...", "....rR......."]
    else:
        rows = ["rr.rr", "roror", ".rRr.", "r.r.r", "R.R.R"]
    cv.grid(x, y, rows, {"R": RED[1], "r": RED[2], "o": RED[3]})


def leaf(cv: Cv, x: int, y: int, k: int, dim: int = 0) -> None:
    """뽕잎 한 장. 톱니가 있고 가운데 맥이 밝다"""
    shapes = [["..dm..", ".dmlmd", "dmlmmd", "mlmmd.", ".md..."], [".mmd..", "dmlmd.", ".dmlmm", "..dmmd"], [".dm.", "mlmd", "dmld", ".mmd", "..d."], ["d.md..", "mmlmmd", ".dmmld", "...d.."]]
    r = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    cv.grid(x, y, shapes[k % 4], {"d": r[max(0, 1 - dim)], "m": r[2 - dim], "l": r[3 - dim]})


def silkworm(cv: Cv, x: int, y: int, flip: bool = False) -> None:
    """채반 위의 누에. 9x4"""
    rows = [".ww..ww..", "wwswwswww", "wkwvwwvwv", ".v.v.v.v."]
    cv.grid(x, y, [r[::-1] for r in rows] if flip else rows, {"w": WHITE, "s": STEEL[4], "v": PURPLE[3], "k": INK})


# ---------------------------------------------------------------- 타일

def floor(var: int, plain: bool = False) -> Cv:
    """뽕잎이 떨어진 멍석. 흰 누에와 갈색 번데기가 모두 뜨도록 바랜 풋짚빛의 가운데 밝기로 둔다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    # 올을 두 줄씩 엇걸어 짠 결. 24px 안에서 맞물려 어느 칸과도 이어진다
    row = np.floor(y / 2).astype(int)
    lay(cv, ((x + row % 2 * 4) % 8 < 1) + 0.0, [ROCK[4], HAIR[3]])
    # 색이 바랜 올과 아직 푸른 올
    r = rng(9010, var)
    for i, (a, b) in enumerate(spots(9020 + var, 11, 0, T - 1, 5)):
        b -= b % 2
        start = a - (a + b // 2 % 2 * 4) % 8 + 1
        ln = int(r.integers(1, 3)) * 8 - 1
        for k in range(max(0, start), min(T, start + ln)):
            if (k + b // 2 % 2 * 4) % 8:
                cv.rect(k, b, 1, 2 if i % 3 == 0 and i % 4 != 3 else 1,(PAPER[0], GRASS[5], PAPER[0], IVORY[1])[i % 4])
    if plain:
        return cv
    if var == 1:
        a, b = spots(9040 + var, 1, 4, T - 9, 1)[0]
        cv.rect(a + 1, b + 4, 4, 1, ROCK[3])
        leaf(cv, a, b, var, 1)
    if var == 4:
        # 온전한 잎이 두 장에 있으면 가로로 줄지어 보인다. 한 장은 누에가 갉다 만 부스러기로 둔다
        cv.grid(15, 5, ["mm.", ".ml", "..d"], {"d": GRASS[2], "m": GRASS[3], "l": GRASS[5]}).grid(5, 17, ["ml", "d."], {"d": GRASS[2], "m": GRASS[3], "l": GRASS[5]})
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        cv.rect(3, 13, 11, 2, ROCK[2]).rect(11, 18, 10, 2, ROCK[2])
        cocoon(cv, 8, 9, 5.6, 4.2, line=INK)
        cocoon(cv, 16, 15, 5.2, 3.9, AMBER, line=INK, seed=2)
        return cv
    # 고리를 한 번 지으며 흘러간 붉은 실
    path = [(round(p), round(q)) for p, q, _ in smooth([(2, 13, 1), (5, 17, 1), (11, 17, 1), (15, 12, 1), (13, 7, 1), (9, 8, 1), (9, 13, 1), (14, 18, 1), (19, 16, 1), (21, 11, 1)], 14)]
    for p, q in path:
        cv.px(p, q + 1, ROCK[2])
    cv.line(path, RED[2])
    for p, q in path[::9]:
        cv.px(p, q, RED[3])
    return cv


def wall_top(var: int) -> Cv:
    """그늘에 잠긴 비단. 주름의 줄은 빗줄기나 금 간 돌로 보이므로, 천과 같은 빛깔로 짠 잔꽃 무늬로 비단임을 알린다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, PURPLE[1])
    # 나방은 이 크기에서 박쥐나 어둠 속의 눈으로 보여 꽃으로 둔다
    bloom = [".d.d.", "dd.dd", "..h..", "dd.dd", ".d.d."]
    bud = [".d.", "d.d", ".d."]
    # 두 장이 서로 다른 자리에 놓여 줄이 길게 서지 않는다
    for x, y, rows in (((2, 3, bloom), (15, 14, bloom), (15, 5, bud), (4, 16, bud)), ((14, 2, bloom), (3, 13, bloom), (4, 4, bud), (15, 17, bud)))[var]:
        cv.grid(x, y, rows, {"d": PURPLE[0], "h": PURPLE[2]})
    return cv


def swag_low(i: int) -> int:
    """벽 위에 드리운 비단 자락의 아래 선. 어느 변종이나 같다"""
    p = (i % T + 0.5) / T
    return 4 + round(math.sin(p * math.pi) * 4)


SHELF = ((22, 9, 21), (36, 25, 35))


def open_cocoon(cv: Cv, x: int, y: int) -> None:
    """활짝 열린 고치와 떨어진 뚜껑. 둥근 윤곽 한가운데에 빛을 두면 늘어선 눈알로 보이므로, 위가 터지고 빛이 넘쳐오르게 한다"""
    ramp = {"d": PURPLE[2], "p": PURPLE[3], "l": PURPLE[4], "s": STEEL[4], "w": WHITE, "o": FOX[1], "O": FIRE[2], "y": FIRE[3], "Y": FIRE[4]}
    one = Cv(cv.w, cv.h)
    one.grid(x, y, [
        "..w...........l..", ".www...yYy...lll.", ".wws..yYYYy..wlp.", "wwwwoyYYYYYyoslpp", "wwswwoyYYYyowwllp", "wwwswwoyYyowsllpp",
        ".wwwswwoOowsllsp.", ".wwswwwsowslllpp.", "..wwwswwssllspp..", "...wwsswsllppp...", ".....sslllpp....."], ramp)
    one.grid(x + 17, y + 7, ["..wl.", ".wslp", "wsllp", "dpdpd"], ramp)
    cv.paste(one.outline(INK), 0, 0)
    # 껍질 위로 피어오른 빛 알갱이
    cv.px(x + 6, y - 1, FIRE[3]).px(x + 10, y - 2, FIRE[4]).px(x + 8, y - 1, FIRE[4])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 비단 자락, 시렁 두 층, 굽도리의 높이가 모든 변종에서 같다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    # 시렁 안쪽. 아래로 갈수록 등잔 빛이 고인다
    cv.rect(0, 0, T, h, PURPLE[0])
    for foot, top, _ in SHELF:
        cv.rect(0, foot - 4, T, 4, PURPLE[1])
    r = rng(9200, var)
    # 뒤에 쌓인 고치. 어둑하게 묻힌다
    for k, foot in enumerate((21, 35)):
        for i in range(-1, 5):
            cocoon(cv, i * 6 + 3 * (k % 2) + 2, foot - 7 - (i % 2), 3.6, 2.8, [PURPLE[0], PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3]], line=None)
    rows = {
        0: ([(5, 18, 4.6, 3.4, SILK), (15, 17.4, 4.6, 3.9, AMBER), (10.5, 12.6, 4.2, 3, SILK)], [(5.4, 31.5, 4.2, 3.6, AMBER), (16, 31.8, 4.9, 3.3, SILK)]),
        1: ([], [(6, 31.6, 4.9, 3.5, SILK), (17, 31.6, 4.6, 3.5, SILK), (11.5, 27.4, 4, 2.6, SILK)]),
        2: ([(5, 17.6, 4.2, 3.8, SILK), (18, 18, 4.6, 3.4, SILK)], []),
    }[var]
    for part in rows:
        for k, (cx, cy, rx, ry, c) in enumerate(part):
            cocoon(cv, cx, cy, rx, ry, c, line=INK, seed=k * 2 + var)
    if var == 1:
        open_cocoon(cv, 1, 11)
    if var == 2:
        # 채반 가득한 뽕잎과 잠자는 누에
        one = Cv(T, h)
        for i, (a, b) in enumerate(((2, 27), (7, 26), (12, 27), (16, 26), (4, 29), (10, 29), (15, 29))):
            leaf(one, a, b, i, i % 2)
        silkworm(one, 7, 27)
        cv.paste(one, 0, 0)
        cv.rect(1, 32, 22, 4, INK).rect(2, 32, 20, 3, CANE[2]).rect(2, 32, 20, 1, CANE[4])
        for i in range(3, 22, 3):
            cv.px(i, 33, CANE[1]).px(i + 1, 34, CANE[1])
    # 시렁의 널. 두 칸의 경계가 널에 묻힌다
    for foot in (22, 36):
        for j, c in enumerate((WOOD[5], WOOD[4], WOOD[2], INK)):
            cv.rect(0, foot - 1 + j, T, 1, c)
        for i in ((4, 5, 13, 14, 15), (9, 10, 11, 19), (2, 3, 16, 17))[var]:
            cv.px(i, foot - 1, WOOD[4]).px(i, foot, WOOD[3])
    # 굽도리. 흰 비단을 둘러 바닥과 또렷이 갈린다
    # 폭이 제각각인 주름. 고르면 울타리로 보인다
    ends = np.array([0, 7, 11, 19, 24])
    i = np.clip(np.searchsorted(ends, x.astype(int), side="right") - 1, 0, 3)
    p = (x - ends[i]) / (ends[i + 1] - ends[i])
    lay(cv, np.clip(np.floor(4.7 - np.abs(p - 0.28) * 3.8 - (y - 40) * 0.2), 0, 4), SILK[:5], y >= 39)
    cv.rect(0, 39, T, 1, PURPLE[1]).rect(0, 46, T, 1, RED[2]).rect(0, 47, T, 1, PURPLE[0])
    # 위에서 드리운 비단 자락
    for i in range(T):
        low = swag_low(i)
        for j in range(low):
            v = j / low
            lev = 4.7 - v * 1.2 - 1.8 * (abs((v * 2.6 + 0.3 * math.sin((i + 0.5) / T * math.pi)) % 1 - 0.5) < 0.16) - 1.5 * (i in (0, T - 1))
            cv.px(i, j, SILK[min(5, max(0, math.floor(lev)))])
        cv.px(i, low, PURPLE[2]).px(i, low + 1, INK)
    cv.rect(0, 0, T, 1, WHITE).rect(0, 9 - 4, 1, 2, RED[2]).rect(T - 1, 5, 1, 2, RED[1])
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

SEAT = (160, 138)


def tray(cv: Cv, cx: float, cy: float, rx: float, ry: float, load: str, seed: int) -> None:
    """누에 채반. 위에서 비스듬히 본 둥근 대소쿠리에 뽕잎과 누에, 고치가 담겼다"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    low = (np.hypot((x - cx) / rx, (y - cy - 3) / ry) < 1) | ((np.abs(x - cx) < rx) & (y >= cy) & (y < cy + 3))
    lay(one, np.clip(np.floor(2.6 - (x - cx) / rx * 1.4 - ((np.floor(x / 2) + np.floor(y)) % 2) * 0.9), 0, 4), CANE, low)
    lay(one, x * 0, [CANE[4]], np.hypot((x - cx) / rx, (y - cy) / ry) < 1)
    well = np.hypot((x - cx) / (rx - 1.6), (y - cy) / (ry - 1.1)) < 1
    lay(one, x * 0, [LEAF[1]], well)
    top = Cv(cv.w, cv.h)
    r = rng(9300, seed)
    for k in range(26):
        t, q = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0, 0.8))
        leaf(top, round(cx - 3 + math.cos(t) * q * (rx - 3)), round(cy - 2 + math.sin(t) * q * (ry - 1)), k, k % 3 == 0)
    arr = np.array(top.im)
    arr[~well] = 0
    one.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    over(cv, one)
    if load == "worm":
        for a, b, f in ((-13, -3, False), (3, -4, True), (-5, 0, False)):
            w = Cv(cv.w, cv.h)
            silkworm(w, round(cx + a), round(cy + b), f)
            over(cv, w, LEAF[0])
    else:
        for k, (a, b, c) in enumerate(((-11, -2, SILK), (0, -3.4, SILK), (11, -2, AMBER), (-5, 1, AMBER), (6, 1, SILK))):
            cocoon(cv, cx + a, cy + b, 4.8, 3.3, c, line=INK, seed=k)


def trays() -> Cv:
    """채반 넷을 층층이 끼운 시렁"""
    w, h = 54, 66
    cv = Cv(w, h)
    for a in (11, 41):
        timber(cv, (a, 4), (a, 60), 1.5, [CANE[0], CANE[0], CANE[1], CANE[2]], 9310 + a)
    for k, cy in enumerate((13, 27, 41, 54)):
        tray(cv, 26.5, cy, 21, 5.4, ("cocoon", "worm", "cocoon", "worm")[k], k)
    for a in (4, 48):
        one = Cv(w, h)
        timber(one, (a, 3), (a, 64), 2, CANE, 9320 + a, grain=0.4)
        for b in (16, 30, 44, 57):
            one.rect(a - 2, b, 5, 2, RED[2]).rect(a - 2, b, 2, 1, RED[3])
        for b in (9, 36, 50):
            one.rect(a - 2, b, 5, 1, CANE[0])
        over(cv, one)
    return ink(cv)


def wheel() -> Cv:
    """물레. 대살을 엮은 큰 바퀴와 고치실이 감긴 가락"""
    w, h = 50, 48
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx, cy, rad = 29.5, 20.5, 17.0
    # 뒤쪽 테와 살
    one = Cv(w, h)
    for k in range(6):
        t = math.radians(k * 60 + 18)
        one.line([(round(cx), round(cy)), (round(cx + math.cos(t) * rad), round(cy + math.sin(t) * rad))], CANE[1], 2)
        one.line([(round(cx), round(cy)), (round(cx + math.cos(t) * rad), round(cy + math.sin(t) * rad))], CANE[3])
    d = np.hypot(x - cx, y - cy)
    lit = 2.6 - (x - cx) / rad * 0.9 - (y - cy) / rad * 1.5
    lay(one, np.clip(np.floor(lit), 0, 4), CANE, (d < rad + 1.4) & (d > rad - 1.6))
    for k in range(12):
        t = math.radians(k * 30 + 18)
        a, b = round(cx + math.cos(t) * rad), round(cy + math.sin(t) * rad)
        one.rect(a - 1, b - 1, 2, 2, RED[2]).px(a - 1, b - 1, RED[3])
    over(cv, one)
    # 바퀴를 받친 기둥
    one = Cv(w, h)
    timber(one, (29.5, 19), (29.5, 43), 2.4, WOOD, 9341, bias=1, grain=0.5)
    one.oval(26, 17, 8, 8, WOOD[4]).oval(27, 18, 5, 5, WOOD[5]).rect(29, 20, 2, 2, INK)
    over(cv, one)
    # 받침 널
    one = Cv(w, h)
    one.rect(3, 40, 44, 4, WOOD[4]).rect(3, 40, 44, 1, WOOD[5]).rect(3, 43, 44, 1, WOOD[2])
    for a in (5, 40):
        one.rect(a, 44, 5, 3, WOOD[3]).rect(a, 44, 1, 3, WOOD[5])
    over(cv, one)
    # 가락 기둥과 실뭉치
    one = Cv(w, h)
    one.rect(7, 26, 3, 14, WOOD[4]).rect(7, 26, 1, 14, WOOD[5]).rect(3, 28, 13, 1, BRASS[2])
    over(cv, one)
    cocoon(cv, 8.6, 27.6, 5.4, 4.4, line=INK)
    # 바퀴에서 가락으로 이어진 실
    cv.line([(24, 4), (10, 23)], WHITE).line([(24, 37), (11, 32)], PURPLE[4])
    # 손잡이
    one = Cv(w, h)
    one.line([(30, 21), (38, 27)], WOOD[5], 2).rect(37, 26, 3, 6, RED[2]).rect(37, 26, 1, 6, RED[3])
    over(cv, one)
    return ink(cv)


def roll(cv: Cv, x0: int, cy: float, ln: int, r: float, ramp: list[str], seed: int, dot: str | None = None) -> None:
    """옆으로 누인 비단 두루마리. 왼쪽 마구리에 말린 결이 보인다"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    v = (y - cy) / r
    m = (np.abs(v) < 1) & (x >= x0) & (x <= x0 + ln + np.sqrt(np.clip(1 - v * v, 0, 1)) * r * 0.45)
    lev = 3.0 - v * 1.7 - 0.8 * ((fbm(x, y, 8, 30, seed, 1) > 0.62) & (v > -0.4))
    lay(one, np.clip(np.floor(lev), 0, 4), ramp, m)
    if dot:
        for a in range(x0 + 9, x0 + ln - 1, 7):
            for b, off in ((-0.3, 0), (0.35, 3)):
                p, q = a + off, round(cy + b * r)
                one.px(p, q - 1, dot).px(p - 1, q, dot).px(p + 1, q, dot).px(p, q + 1, dot)
    d = np.hypot((x - x0 - 1) / (r * 0.62), v)
    lay(one, np.floor(d * 5.2) % 2, [ramp[1], ramp[4]], d < 1)
    lay(one, x * 0, [ramp[0]], d < 0.2)
    over(cv, one)


def bolts() -> Cv:
    """비단 두루마리 더미. 흰 것 하나가 풀려 흘러내린다"""
    w, h = 52, 40
    cv = Cv(w, h)
    lilac = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
    white = [PURPLE[2], PURPLE[3], PURPLE[4], STEEL[4], WHITE]
    gold = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
    crim = [RED[0], RED[1], RED[2], RED[2], RED[3]]
    green = [TEAL[0], TEAL[1], TEAL[2], TEAL[2], TEAL[3]]
    roll(cv, 8, 31, 34, 5.6, green, 9351, TEAL[3])
    roll(cv, 5, 22, 37, 5.8, crim, 9352, BRASS[2])
    roll(cv, 9, 13, 33, 5.6, lilac, 9353, PURPLE[4])
    roll(cv, 13, 5.6, 25, 4.6, white, 9354)
    # 앞으로 흘러내린 자락
    one = Cv(w, h)
    x, y = mesh(w, h)
    l, q = np.interp(y, [4, 14, 26, 38], [25, 24, 23, 19]), np.interp(y, [4, 14, 26, 38], [37, 38, 40, 45])
    m = (x >= l) & (x <= q) & (y >= 4) & (y < 36 + np.sin(x * 0.9) * 1.6)
    cloth(one, m, (x - l) / (q - l) * 17, 9355, 5.4)
    hem = m & (y > 32) & (y < 34)
    lay(one, x * 0, [RED[2]], hem)
    over(cv, one)
    return ink(cv)


OILFLAME = [
    ["...r...", "...r...", "..ror..", "..roor.", ".royor.", ".royyor", "royywor", "roywwor", ".royyr.", "..rrr.."],
    ["....r..", "...rr..", "..roor.", ".roor..", ".royor.", "royyor.", "roywwor", "roywyor", ".royyr.", "..rrr.."],
    [".......", "..r....", "..rr...", ".roor..", "..royr.", ".royyor", "rowwyor", "roywwor", ".royyr.", "..rrr.."],
]


def lamp(k: int) -> Cv:
    """기름 등잔. 등잔대 뒤에 나방 날개 꼴의 놋 반사판이 서서 불빛을 퍼뜨린다"""
    w, h = 26, 44
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 나방 날개 반사판. 불이 클수록 환하다
    one = Cv(w, h)
    for s in (-1, 1):
        at = lambda pts: [(round(12.5 + s * p), q) for p, q in pts]
        one.poly(at([(0.5, 17), (0.5, 10), (4.5, 5), (10.5, 1), (11.5, 3), (11, 9), (8, 14)]), WHITE)
        one.poly(at([(0.5, 14), (7, 15), (9.5, 18), (8.5, 23), (5.5, 25), (0.5, 22)]), WHITE)
    m = alpha(one)
    d = np.hypot((x - 12.5) / 12, (y - 15) / 13)
    lay(one, np.clip(np.floor((4.9, 5.5, 4.5)[k] - d * 4.2), 0, 4), [BRASS[1], BRASS[2], FIRE[3], BRASS[3], FIRE[4]], m)
    for s in (-1, 1):
        # 날개의 맥과 끝의 무늬
        one.line([(round(12.5 + s * 1.5), 13), (round(12.5 + s * 8.5), 4)], BRASS[1])
        one.rect(round(12.5 + s * 8.5) - 1, 6, 2, 3, FOX[0]).px(round(12.5 + s * 6.5), 20, FOX[0])
    over(cv, one)
    # 머리와 더듬이
    one = Cv(w, h)
    one.line([(12, 8), (9, 2)], BRASS[1]).line([(13, 8), (16, 2)], BRASS[1]).rect(11, 7, 4, 5, BRASS[1]).rect(11, 7, 2, 4, BRASS[3])
    over(cv, one)
    one = Cv(w, h)
    one.rect(11, 25, 4, 13, WOOD[4]).rect(11, 25, 1, 13, WOOD[5]).rect(14, 25, 1, 13, WOOD[2]).rect(10, 29, 6, 2, WOOD[4]).rect(10, 29, 6, 1, WOOD[5]).rect(10, 34, 6, 2, WOOD[4]).rect(10, 34, 6, 1, WOOD[5])
    over(cv, one)
    one = Cv(w, h)
    one.oval(4, 37, 18, 6, WOOD[3]).oval(4, 36, 18, 5, WOOD[4]).oval(6, 36, 11, 3, WOOD[5])
    over(cv, one)
    # 등잔 종지
    one = Cv(w, h)
    one.poly([(6, 21), (19, 21), (17, 25), (8, 25)], STEEL[4]).rect(6, 21, 14, 1, WHITE).poly([(15, 22), (19, 22), (17, 25), (13, 25)], PURPLE[3]).rect(8, 23, 7, 1, BLUE[3])
    over(cv, one)
    one = Cv(w, h)
    one.grid(9, 11, OILFLAME[k], {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    cv.paste(one, 0, 0)
    return ink(cv)


def kettle() -> Cv:
    """고치 삶는 솥. 뜬 고치에서 실을 뽑아 올리고 김이 오른다"""
    w, h = 44, 50
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 김. 가늘어지며 말려 올라가는 줄기. 고치와 섞이지 않게 연보라로 둔다
    for cx, top, ln in ((10, 6, 11), (18, 3, 13), (26, 6, 11)):
        for j in range(ln):
            a = cx + round(math.sin(j / ln * 2 * math.pi + 0.6) * 1.8)
            cv.rect(a, top + j, 2, 1, STEEL[4] if j > 2 else PURPLE[4])
    # 아궁이 돌과 불
    one = Cv(w, h)
    one.rect(9, 38, 26, 9, FIRE[0]).oval(12, 37, 20, 11, FIRE[1]).oval(15, 39, 14, 8, FIRE[2]).oval(18, 41, 8, 6, FIRE[3])
    for a, b in ((12, 45), (21, 46), (28, 45)):
        one.rect(a, b, 7, 2, DIRT[0]).rect(a, b, 5, 1, FIRE[2])
    over(cv, one)
    for a, b, r0 in ((7, 42.5, 5.4), (36.5, 42.5, 5.4)):
        one = Cv(w, h)
        ball(one, a, b, r0, 5.4, [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]])
        over(cv, one)
    # 무쇠솥
    one = Cv(w, h)
    m = (np.hypot((x - 21.5) / 17, (y - 24) / 15.5) < 1) & (y >= 24)
    lay(one, np.clip(np.floor(2.9 - (x - 21.5) / 17 * 1.9 - (y - 24) / 15 * 1.7), 0, 4), [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2]], m)
    lay(one, x * 0, [FIRE[1]], m & (y > 36) & (np.hypot((x - 21.5) / 16, (y - 24) / 14.4) > 1))
    one.rect(2, 28, 39, 3, STEEL[1]).rect(2, 28, 39, 1, STEEL[3]).rect(2, 30, 39, 1, NIGHT[1])
    over(cv, one)
    one = Cv(w, h)
    one.oval(4, 18, 35, 11, STEEL[1]).oval(4, 18, 34, 10, STEEL[2]).oval(6, 19, 31, 8, PURPLE[2])
    lay(one, x * 0, [PURPLE[3]], (np.hypot((x - 21) / 15, (y - 22.5) / 3.6) < 1) & (np.sin(x * 0.7 + y * 2.1) > 0.45))
    over(cv, one)
    for k, (a, b, c) in enumerate(((12, 21, SILK), (30, 21.4, AMBER), (21, 19.6, SILK), (17, 24, AMBER), (26, 24.4, SILK))):
        cocoon(cv, a, b, 4.6, 3.1, c, line=INK, seed=k)
    # 고치를 건지는 긴 국자
    one = Cv(w, h)
    timber(one, (31, 23), (40, 5), 1.2, CANE, 9371, grain=0.3)
    one.rect(38, 4, 3, 3, RED[2]).px(38, 4, RED[3])
    over(cv, one)
    return ink(cv)


def tassel(cv: Cv, x: int, y: int, ln: int) -> None:
    """붉은 술"""
    one = Cv(cv.w, cv.h)
    one.oval(x - 2, y, 5, 5, BRASS[2]).rect(x - 1, y + 1, 2, 1, FIRE[4]).rect(x - 1, y + 5, 3, 1, RED[3])
    for i in range(-2, 3):
        one.rect(x + i, y + 6, 1, ln - abs(i) % 2, (RED[1], RED[2], RED[3], RED[2], RED[1])[i + 2])
    over(cv, one)


def veil() -> Cv:
    """천장에서 내린 비단 자락. 대나무 막대에 걸려 바닥까지 물결친다"""
    w, h = 38, 70
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for a in (7, 30):
        cv.line([(18, 1), (a, 8)], RED[2])
    one = Cv(w, h)
    sway = np.sin(y / 9.5) * 1.6
    l, r = 6 + sway + np.interp(y, [8, 40, 60, 68], [0, 1.5, -0.5, -3]), 31 + sway + np.interp(y, [8, 40, 60, 68], [0, -2, 0, 3.4])
    m = (x >= l) & (x <= r) & (y >= 9) & (y < 67 + np.sin(x * 0.8) * 1.2)
    s = (x - l) / (r - l) * 26 + np.sin(y / 12) * 1.2
    cloth(one, m, s, 9382, 6.5, bias=-np.clip((y - 60) / 8, 0, 1) * 0.8)
    # 자락에 수놓은 나방과 붉은 선
    lay(one, x * 0, [RED[2]], m & (np.floor(y - np.sin(x * 0.8) * 1.2) == 62))
    for a, b in ((11, 23), (20, 41)):
        one.grid(a + round(math.sin(b / 9.5) * 1.6), b, ["yy...yy", "yoyryoy", ".yyryy.", "..yry..", ".yy.yy."], {"y": BRASS[2], "o": RED[2], "r": FOX[1]})
    over(cv, one)
    one = Cv(w, h)
    timber(one, (2, 9), (36, 9), 1.6, CANE, 9381, grain=0.4)
    for a in (2, 33):
        one.rect(a, 7, 3, 4, BRASS[2]).rect(a, 7, 3, 1, BRASS[3])
    over(cv, one)
    tassel(cv, 4, 11, 7)
    tassel(cv, 34, 11, 7)
    return ink(cv)


def duck(cv: Cv, x: int, y: int, flip: bool, red: bool) -> None:
    """혼례상에 오르는 나무 기러기. 16x12"""
    rows = ["...kk...........", "..khhk..........", ".bhwhhk.........", "bbhhhhk.........", "..kccck......kk.", "..kcccckkkkkktk.", "..kwccaaattttk..", "..kwwaaaatttk...", "...kwwwaawwk....", "....kwwwwwk.....", ".....kkkkk......"]
    a = [RED[2], RED[3], RED[1]] if red else [BLUE[2], BLUE[3], BLUE[1]]
    cv.grid(x, y, [r[::-1] for r in rows] if flip else rows,
            {"k": INK, "h": a[0] if red else TEAL[1], "w": IVORY[3], "b": FIRE[3], "c": FOX[2], "a": a[1], "t": a[0]})


def seat() -> Cv:
    """비단 휘장을 드리운 중매쟁이의 자리. 왕이 희므로 등 뒤는 짙은 자줏빛으로 가라앉히고, 볼거리는 위와 양 끝에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = w / 2 - 0.5
    # 안쪽 휘장
    back = (np.abs(x - mid) < 62) & (y > 18) & (y < 118)
    s = x + np.sin(y / 17) * 1.4
    lev = 0.8 + pleats(s, 9401, 9) * 2.4 - np.clip((y - 90) / 30, 0, 1)
    lay(cv, np.clip(np.floor(lev), 0, 3), [PURPLE[0], ROSE[0], PURPLE[1], PURPLE[1]], back)
    # 등잔 빛을 받은 둥근 비단 창
    d = np.hypot(x - mid, y - 52)
    lay(cv, x * 0, [INK], d < 41)
    lay(cv, np.clip(np.floor(3 - (x - mid + y - 52) / 24), 0, 3), [BRASS[1], BRASS[1], BRASS[2], BRASS[3]], d < 40)
    lay(cv, x * 0, [INK], d < 37)
    lay(cv, clean(np.clip(np.floor(4.6 - d / 36 * 3.4 + (fbm(x, y, 13, 5, 9402, 2) - 0.5) * 2.2), 0, 4), 2), [FOX[0], FOX[1], FOX[2], FIRE[3], BRASS[3]], d < 36)
    for t in range(0, 360, 30):
        a = math.radians(t)
        if math.sin(a) < 0.6:
            cocoon(cv, mid + math.cos(a) * 38, 52 + math.sin(a) * 38, 4.6, 4.6, line=INK, seed=t)
    # 기둥 넷 가운데 앞의 둘
    for a in (22, 137):
        one = Cv(w, h)
        timber(one, (a, 14), (a, 122), 3.6, [LACQ[0], RED[0], RED[1], RED[2], RED[3]], 9410 + a, grain=0.25)
        for b in (20, 70, 112):
            one.rect(a - 4, b, 8, 4, BRASS[2]).rect(a - 4, b, 8, 1, BRASS[3]).rect(a - 4, b + 3, 8, 1, BRASS[0])
        over(cv, one)
    # 단
    one = Cv(w, h)
    one.poly([(20, 112), (139, 112), (148, 121), (11, 121)], PURPLE[2]).rect(20, 112, 120, 1, PURPLE[3])
    one.rect(10, 121, 140, 12, WOOD[3]).rect(10, 121, 140, 1, WOOD[5]).rect(10, 122, 140, 1, WOOD[4]).rect(10, 131, 140, 2, WOOD[1])
    for a in range(16, 140, 22):
        one.rect(a, 125, 18, 5, INK).rect(a + 1, 126, 16, 3, RED[1]).rect(a + 1, 126, 16, 1, RED[2])
        one.oval(a + 6, 125, 6, 5, FIRE[4]).px(a + 9, 128, BRASS[2])
    for a in (12, 142):
        one.rect(a, 133, 7, 4, WOOD[3]).rect(a, 133, 2, 4, WOOD[5])
    over(cv, one)
    # 방석 두 겹
    for px, py, pw, ph, c in ((38, 105, 84, 14, [RED[0], RED[1], RED[2], RED[2], RED[3]]), (46, 97, 68, 13, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4], WHITE])):
        one = Cv(w, h)
        u, v = np.abs(2 * (x - px) / (pw - 1) - 1), 2 * (y - py) / (ph - 1) - 1
        m = (np.abs(v) <= np.clip(1 - u**8, 0, 1) ** 0.5) & (u < 1)
        lay(one, np.clip(np.floor(2.9 - v * 1.7), 0, 4), c, m)
        lay(one, x * 0, [BRASS[2]], m & (np.abs(v - 0.25) < 1.1 / ph))
        over(cv, one)
    # 양 끝의 붉은 실을 건 틀
    for flip in (False, True):
        one = Cv(w, h)
        for a in (4, 32):
            timber(one, (a, 74), (a, 120), 1.8, CANE, 9430 + a, grain=0.4)
        for b in (77, 116):
            timber(one, (2, b), (35, b), 1.6, CANE, 9440 + b, grain=0.4)
        cv2 = Cv(w, h)
        over(cv2, one)
        # 위아래 못을 오가며 건 실 한 가닥. 가운데에서 매듭으로 묶인다
        cv2.rect(6, 80, 25, 34, PURPLE[0])
        ups, dns = [9, 18, 27], [13, 23]
        path = [(9, 80), (13, 113), (18, 80), (23, 113), (27, 80)]
        cv2.line(path, RED[2])
        cv2.line([(9, 113), (9, 108)], RED[1]).line([(27, 113), (27, 106)], RED[1])
        for a in ups:
            cv2.rect(a - 1, 78, 3, 3, BRASS[3])
        for a in dns:
            cv2.rect(a - 1, 113, 3, 3, BRASS[2])
        knot = Cv(w, h)
        bow(knot, 12, 90, True)
        over(cv2, knot)
        over(cv, cv2.flip() if flip else cv2)
    # 위에서 갈라져 내려오는 흰 비단
    for flip in (False, True):
        one = Cv(w, h)
        inner = np.interp(y, [6, 24, 44, 62, 70, 84, 104, 124], [82, 62, 42, 26, 20, 23, 26, 24])
        outer = np.interp(y, [6, 24, 44, 62, 70, 84, 104, 124], [18, 8, 5, 8, 10, 5, 2, 2])
        m = (x >= outer) & (x <= inner) & (y >= 6) & (y < 76)
        cloth(one, m, (x - outer) / (inner - outer) * 40 + y * 0.12, 9450 + flip, 7.5, warm=(inner - x < 7) & (y > 22))
        # 끈 아래로 짧게 벌어진 자락
        over(cv, one.flip() if flip else one)
        one = Cv(w, h)
        one.rect(8, 66, 15, 5, INK).rect(9, 67, 13, 3, RED[2]).rect(9, 67, 13, 1, RED[3])
        over(cv, one.flip() if flip else one)
    # 처마처럼 늘어진 앞자락
    one = Cv(w, h)
    for i in range(8, w - 8):
        p = ((i - 8) % 24 + 0.5) / 24
        low = 12 + round(math.sin(p * math.pi) * 7)
        for j in range(6, low):
            v = (j - 6) / (low - 6)
            lev = 5.4 - v * 1.6 - 1.7 * (abs((v * 2.4 + 0.4 * math.sin(p * math.pi)) % 1 - 0.5) < 0.15) - p * 0.8
            one.px(i, j, SILK[min(5, max(1, math.floor(lev)))])
        one.px(i, low, RED[2]).px(i, low + 1, RED[1])
    over(cv, one)
    one = Cv(w, h)
    timber(one, (5, 6), (w - 6, 6), 2.6, [LACQ[0], RED[0], RED[1], RED[2], RED[3]], 9460, grain=0.25)
    for a in (4, w - 11):
        one.rect(a, 2, 7, 8, BRASS[2]).rect(a, 2, 7, 1, BRASS[3]).rect(a, 9, 7, 1, BRASS[0]).rect(a + 2, 5, 3, 2, RED[2])
    over(cv, one)
    for a in range(32, w - 20, 24):
        cocoon(cv, a - 0.5, 15, 3.6, 5, AMBER, line=INK, seed=a)
    # 붉은 실로 이어진 기러기 한 쌍
    one = Cv(w, h)
    duck(one, 12, 110, True, True)
    duck(one, w - 28, 110, False, False)
    cv.paste(one, 0, 0)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"trays": trays(), "wheel": wheel(), "bolts": bolts(), "lamp0": lamp(0), "lamp1": lamp(1), "lamp2": lamp(2), "kettle": kettle(), "veil": veil(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

MID = BW / 2 - 0.5
MOON = (62, 39)  # 안쪽 둥근 창의 높이와 반지름


def back_wall(cv: Cv) -> None:
    """맨 안쪽. 등잔을 켠 둥근 비단 창과 고치 시렁"""
    x, y = mesh(BW, BH)
    cv.rect(0, 0, BW, 112, PURPLE[0])
    halo = 1 - np.hypot(x - MID, y - MOON[0]) / 150
    lay(cv, clean(np.clip(np.floor(halo * 3.1 + (fbm(x, y, 9, 6, 9501, 2) - 0.5) * 0.25), 0, 2), 2), [PURPLE[0], PURPLE[1], ROSE[0]], (np.abs(x - MID) < 130) & (y < 108))
    r = rng(9502)
    # 시렁마다 빼곡한 고치. 창에 가까울수록 환하다
    for foot in (36, 48, 60, 72, 84, 96):
        for a in np.arange(MID % 7, BW, 7):
            gap = abs(a - MID)
            if gap < MOON[1] + 7 and abs(foot - MOON[0]) < 46 and gap < 48 or gap > 150:
                continue
            lit = [PURPLE[1], PURPLE[2], ROSE[2], FOX[3], CREAM, FIRE[4]] if gap < 74 else [PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3], PURPLE[4]]
            # 빈자리와 두 겹으로 쌓인 자리를 섞는다. 고르게 늘어서면 이빨로 보인다
            pick = r.random()
            if pick < 0.14:
                continue
            if pick > 0.6:
                cocoon(cv, a + 3.5, foot - 7, 2.7, 2.1, lit, bias=-0.18, line=None)
            wide = r.uniform(2.6, 3.5)
            cocoon(cv, a + r.uniform(-0.8, 0.8), foot - 1.2 - wide * 0.75, wide, wide * 0.8, lit, bias=r.uniform(-0.2, 0.05), line=None)
        for s in (-1, 1):
            a0, a1 = sorted((MID + s * 48, MID + s * 150))
            cv.rect(round(a0), foot - 1, round(a1 - a0), 1, LACQ[3]).rect(round(a0), foot, round(a1 - a0), 1, HAIR[0])


def lady(cv: Cv) -> None:
    """창에 비친 누에 부인. 소매로 얼굴을 가리고 두 손끝에서 붉은 실을 늘어뜨린다"""
    one = Cv(BW, BH)
    c = PURPLE[0]
    x, y = mesh(BW, BH)

    def both(pts: list[tuple[float, float]]) -> None:
        for s in (-1, 1):
            one.poly([(round(MID + s * a), b) for a, b in pts], c)
    # 종처럼 퍼진 치마와 등 뒤로 접은 날개
    both([(0, 68), (7, 70), (10, 80), (17, 91), (21, 101), (0, 101)])
    both([(7, 67), (16, 67), (26, 75), (33, 86), (30, 93), (23, 92), (15, 83)])
    # 머리와 털깃
    lay(one, x * 0, [c], np.hypot((x - MID) / 9, (y - 55) / 8.6) < 1)
    lay(one, x * 0, [c], np.hypot((x - MID) / 12.5, (y - 66) / 5) < 1 + 0.2 * np.sin(np.arctan2(y - 66, x - MID) * 11))
    # 깃털처럼 넓은 더듬이. 이 왕의 가장 또렷한 윤곽이다
    for s in (-1, 1):
        path = smooth([(3, 48, 1), (7, 42, 1), (15, 37, 1), (24, 38, 1), (31, 45, 1)], 14)
        for k, (a, b, _) in enumerate(path):
            t = k / len(path)
            one.rect(round(MID + s * a), round(b), 1, 2, c)
            if round(MID + s * a) % 2 == 0 and t > 0.2:
                ln = 7 * math.sin((t - 0.2) / 0.8 * math.pi) ** 0.6
                one.line([(round(MID + s * a), round(b)), (round(MID + s * (a + ln * 0.3)), round(b + ln))], c)
                one.line([(round(MID + s * a), round(b)), (round(MID + s * (a + ln * 0.3)), round(b - ln * 0.7))], c)
    cv.paste(one, 0, 0)
    # 그림자 안에서 읽히는 것. 큰 눈, 입을 가린 두 소매, 치마의 층, 날개의 무늬
    for s in (-1, 1):
        cv.oval(round(MID + s * 4.5) - 1, 52, 4, 5, FIRE[3]).rect(round(MID + s * 4.5), 53, 1, 2, FIRE[4])
        cv.poly([(round(MID + s * a), b) for a, b in ((0.5, 61), (6, 61), (11, 70), (8, 77), (3, 72), (0.5, 66))], PURPLE[2])
        cv.line([(round(MID + s * a), b) for a, b in ((0.5, 60), (6, 61), (11, 70))], FOX[2])
        for b, q in ((86, 10), (94, 15)):
            cv.line([(round(MID + s * a), b + d) for a, d in ((0.5, 1), (q / 2, 2), (q, 0))], ROSE[0])
        cv.oval(round(MID + s * 26) - 2, 81, 5, 5, ROSE[0]).rect(round(MID + s * 26), 83, 1, 1, FIRE[3])


def window(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    d = np.hypot(x - MID, y - MOON[0])
    lay(cv, x * 0, [INK], d < MOON[1] + 5)
    lay(cv, np.clip(np.floor(2.6 - (x - MID + y - MOON[0]) / 26), 0, 3), [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], d < MOON[1] + 4)
    lay(cv, x * 0, [INK], d < MOON[1] + 1)
    lev = 5.0 - d / MOON[1] * 2.7 + (fbm(x, y, 14, 4, 9511, 2) - 0.5) * 1.2
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4], WHITE], d < MOON[1])
    lady(cv)


# 양옆으로 물러나는 비단 폭. (안쪽 끝, 바깥 끝, 발치, 주름, 빛깔, 테두리, 물결의 폭)
WINGS = [
    (92, 170, 106, 6.5, DUSK, PURPLE[0], 4),
    (128, 206, 110, 8, SILK, PURPLE[0], 6),
    (166, 250, 118, 10, SILK, PURPLE[0], 8),
    (206, 262, 132, 12, DUSK, INK, 9),
]


def wing(cv: Cv, k: int, side: int) -> None:
    """물결치며 늘어진 비단 한 폭. 안쪽 가장자리가 창의 불빛을 받는다"""
    a0, a1, foot, fold, ramp, edge, wave = WINGS[k]
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    g = (x - MID) * side
    inner = a0 + np.sin(y / (15 + k * 3) + k * 1.9 + side * 0.25) * wave * np.clip(y / 40, 0.2, 1) + np.interp(y, [0, 30, foot - 12, foot], [-wave * 1.5, 0, 0, -wave])
    outer = a1 + np.sin(y / 17 + k) * 3
    low = foot + np.sin(g / (4.5 + k) + k) * (1.4 + k * 0.4)
    m = (g >= inner) & (g <= outer) & (y < low)
    s = (g - inner) * (1 + 0.12 * np.sin(y / 20 + k)) + np.sin(y / 14 + k * 2) * wave * 0.35
    # 옆 화면에 뒤집어 이어 붙으므로 화면 끝에서는 주름을 곧게 세운다. 비스듬하면 이음매에 화살촉 무늬가 생긴다
    e = np.clip((g - 206) / 26, 0, 1)
    s = s * (1 - e) + (g - a0) * e
    # 자락을 가로지르는 물결의 등과 골
    swell = np.sin(y / (9 + k * 2) + (g - inner) * (1 - e) / (13 + k * 4) + k) * 0.55 * (1 - e * 0.6)
    bias = swell - np.clip((34 - y) / 34, 0, 1) ** 1.4 * 4.5 - np.clip((g - inner) / (a1 - a0), 0, 1) * 1.1
    cloth(one, m, s, 9520 + k * 2 + (side > 0), fold, ramp, bias, warm=(g - inner < (6 + k * 2.4) * np.clip((y - 20) / 40, 0, 1)) & (k != 0))
    hem = m & (y > low - 5) & (y <= low - 3)
    lay(one, x * 0, [RED[2] if k else RED[1]], hem)
    line = one.copy().outline(edge)
    cv.paste(line, 0, 0)


def swags(cv: Cv, y0: int, tall: int, x0: int, x1: int, n: int, ramp: list[str], seed: int, lit: float, edge: str) -> None:
    """천장을 가로질러 물결치는 비단 한 줄"""
    one = Cv(BW, BH)
    r = rng(seed)
    w = (x1 - x0) / n
    # 좌우가 같은 폭으로 처져야 옆 화면과 이어진다
    dips = r.uniform(0.75, 1.15, n)
    dips = (dips + dips[::-1]) / 2
    for i in range(max(0, x0), min(BW, x1)):
        q = (i - x0) / w
        k = min(n - 1, int(q))
        p = q - k
        bow_ = math.sin(p * math.pi)
        top = y0 + bow_ * tall * 0.25
        low = y0 + tall * (0.42 + 0.58 * bow_ * dips[k])
        for j in range(max(0, round(y0 - 3)), round(low)):
            v = (j - top) / (low - top)
            # 주름은 매단 자리에서 깊고 처진 배에서 풀린다
            f = math.sin(v * 8 + bow_ * 2.6 + k * 2.1)
            lev = 3.3 + f * (0.35 + 1.5 * abs(2 * p - 1)) + lit + (v - 0.4) * 1.9 - p * 0.7 - 1.6 * (min(p, 1 - p) < 0.025) - 4.5 * max(0, 1 - j / 11)
            one.px(i, j, ramp[min(5, max(0, math.floor(lev)))])
    cv.paste(one.outline(edge), 0, 0)


def hanging(cv: Cv, x: float, y0: int, ln: int, r: float, ramp: list[str], edge: str | None, seed: int) -> None:
    """실에 매달린 고치. 등잔 빛을 머금어 속이 환하고 가장자리로 갈수록 붉다"""
    cv.line([(round(x), y0), (round(x), round(y0 + ln))], PURPLE[3])
    cy, x0, top = y0 + ln + r * 1.25, math.floor(x - r) - 2, math.floor(y0 + ln) - 2
    one = Cv(math.ceil(r * 2) + 5, math.ceil(r * 2.6) + 5)
    a, b = mesh(one.w, one.h)
    a, b = (a + x0 - x) / (r * 0.82), (b + top - cy) / (r * 1.25)
    d = np.hypot(a, b)
    lev = 5.6 - np.hypot(a + 0.2, b - 0.12) * 4.4 - 0.7 * ((np.floor(a * r + b * r * 2 + seed) % 5 == 0) & (r > 4))
    lay(one, np.clip(np.floor(lev), 0, 5), ramp, d < 1)
    paste_in(cv, one.outline(edge) if edge else one, x0, top)


def ceiling(cv: Cv, k: int) -> None:
    """천장에 건 비단 물결 한 줄과 거기 매달린 고치들. k가 클수록 가깝다"""
    r = rng(9560, k)
    glow = [FOX[1], FOX[2], FIRE[3], FOX[3], FIRE[4], WHITE]
    dim = [ROSE[0], FOX[0], FOX[1], FOX[2], FIRE[3], FIRE[4]]
    y0, tall, x0, x1, n, ramp, lit, count, size, reach = (
        (19, 11, 126, 354, 6, [PURPLE[0], PURPLE[0], PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[3]], 0.0, 38, 2.2, 16),
        (11, 14, 60, 420, 6, DUSK, 0.0, 34, 3.2, 20),
        (3, 16, 0, 480, 6, SILK, 0.2, 24, 4.8, 28))[k]
    for i in range(count):
        a = x0 + (x1 - x0) * (i + 0.5) / count + r.uniform(-2, 2)
        off = abs(a - MID)
        # 창과 그림자를 가리지 않도록 가운데는 짧게 매단다
        ln = r.uniform(0.15, 1) * np.interp(off, [0, 44, 74, 240], [1, 4, reach * 0.8, reach])
        if off < (44, 44, 60)[k]:
            continue
        hanging(cv, a, y0 + tall - 4, round(ln), size, dim if k == 0 else glow, PURPLE[0] if k < 2 else INK, i)
    swags(cv, y0, tall, x0, x1, n, ramp, 9570 + k, lit, PURPLE[0])


def ground(cv: Cv) -> None:
    """멍석을 이어 깐 방. 자줏빛 선을 두른 멍석이 창 쪽으로 멀어진다. 싸우는 자리는 결만 남겨 잔잔하다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 30, 4, 9601, 3) - 0.5
    fine = fbm(u, v, 9, 0.9, 9602, 2) - 0.5
    away = np.clip(np.hypot((x - MID) / 270, (y - 158) / 96) - 0.6, 0, 1)
    # 창에서 흘러나온 빛이 가운데로 길게 눕는다
    glow = np.clip(1.15 - np.abs(x - MID) / (44 + (y - 104) * 0.9), 0, 1) * np.clip(1 - (y - 104) / 60, 0, 1)
    row = np.floor((v - 48) / 19).astype(int)
    slip = np.array([30, 104, 62])[row % 3]
    mat = np.floor((u + slip) / 150).astype(int)
    tone = rng(9603).random((64, 64))[row % 64, mat % 64] - 0.5
    lev = 3.75 + n * 0.8 + fine * 1.1 + tone * 0.6 - away * 3.4 + glow * 2.3
    m = y >= HORIZON + 8
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 1), [PURPLE[1], ROCK[3], HAIR[3], ROCK[4], PAPER[0], PAPER[1], PAPER[2]], m)
    # 엇걸어 짠 올의 매듭
    line = np.floor(y / 2).astype(int)
    lay(cv, x * 0, [HAIR[3]], m & (y > 134) & (np.floor(lev) == 3) & (np.abs((u + line % 2 * 3) % 6 - 3) < 50 / np.maximum(y - 52, 1)))
    # 두 줄에 한 번씩 짧게 끊긴 올. 타일의 멍석과 같은 결이다
    r = rng(9604)
    for b in range(HORIZON + 10, BH, 2):
        ln = 5 + (b - HORIZON) // 12
        for _ in range(9 + (b - HORIZON) // 30):
            a = int(r.integers(0, BW - ln))
            c = (GRASS[5], PAPER[0], PAPER[0], HAIR[3])[int(r.integers(4))]
            if away[b, a] < 0.16:
                cv.rect(a, b, int(r.integers(ln // 2, ln + 1)), 1, c)
    # 긴 쪽에만 연보라 비단 선을 둘렀다. 네 변에 다 두르면 돌판으로 보인다
    du = np.abs((u + slip + 75) % 150 - 75)
    dv = np.abs((v - 48 + 9.5) % 19 - 9.5)
    lay(cv, x * 0, [ROCK[3]], (du < 0.6) & m)
    # 싸우는 자리에서는 선 아래의 짙은 그늘을 옅게 한다. 그대로 두면 난간처럼 다리를 가로지른다
    calm = np.hypot((x - MID) / 200, (y - 172) / 78) < 1
    hem = dv < 0.95
    last = hem & (np.roll(dv, -1, 0) >= 0.95)
    lay(cv, x * 0, [PURPLE[2]], hem & m)
    lay(cv, x * 0, [PURPLE[1]], last & m)
    lay(cv, x * 0, [ROCK[3]], last & m & calm)
    lay(cv, x * 0, [PURPLE[3]], (dv < 0.8) & ((u + slip) % 12 < 2) & m & (y > 150) & (np.roll(dv, -1, 0) < 0.8) & (np.roll(dv, 1, 0) < 0.8))


def litter(cv: Cv) -> None:
    """발치에 흩어진 뽕잎. 싸우는 자리 밖에만 둔다"""
    r = rng(9650)
    n = 0
    while n < 46:
        a, b = int(r.integers(2, BW - 8)), int(r.integers(116, BH - 6))
        d = math.hypot((a - MID) / 196, (b - 170) / 66)
        if (d < 1 and r.random() < 0.94) or b < 112 + max(0, abs(a - MID) - 120) * 0.24 or (a > 418 and b < 176):
            continue
        cv.rect(a + 1, b + 4, 5, 1, HAIR[1])
        leaf(cv, a, b, n, int(d < 1.1))
        n += 1


def red_thread(cv: Cv) -> None:
    """두 손끝에서 나와 방을 가로지르는 붉은 실 한 가닥. 양 끝의 높이가 같아 옆 화면과 이어진다"""
    for s in (-1, 1):
        at = lambda a: MID + s * a
        twine(cv, [(at(24), 69), (at(37), 84), (at(58), 91), (at(84), 82), (at(112), 70), (at(136), 78), (at(150), 92), (at(172), 97), (at(196), 86), (at(220), 80), (at(MID + 1), 82)], PURPLE[0], 20)
    twine(cv, [(MID - 24, 69), (MID - 12, 86), (MID, 90), (MID + 12, 86), (MID + 24, 69)], None, 20)
    one = Cv(BW, BH)
    bow(one, round(MID) - 5, 85, True)
    cv.paste(one.outline(PURPLE[0]), 0, 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    back_wall(cv)
    window(cv)
    ground(cv)
    # 창 아래의 낮은 단
    cv.poly([(182, 104), (297, 104), (307, 111), (172, 111)], ROSE[0]).rect(182, 104, 116, 1, ROSE[1]).rect(172, 111, 136, 5, LACQ[1]).rect(172, 111, 136, 1, BRASS[2]).rect(172, 112, 136, 1, BRASS[0]).rect(172, 116, 136, 1, INK)
    cv.poly([(214, 104), (265, 104), (269, 111), (210, 111)], FOX[1]).poly([(222, 104), (257, 104), (260, 108), (219, 108)], FOX[2])
    for a in range(180, 304, 12):
        cv.rect(a, 113, 6, 2, RED[2] if a % 24 else BRASS[2])
    ceiling(cv, 0)
    for k in range(4):
        for s in (-1, 1):
            wing(cv, k, s)
        if k in (1, 2):
            ceiling(cv, k)
    red_thread(cv)
    litter(cv)
    x, y = mesh(BW, BH)
    # 화면이 높으면 게임이 맨 위의 빛깔을 위로 잇는다
    lay(cv, x * 0, [PURPLE[0]], y < 2)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, HAIR[1])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_lamp1"], 44, 92)
    near(ps[f"{ID}_lamp1"].flip(), 410, 92)
    near(ps[f"{ID}_trays"], 0, 114)
    near(ps[f"{ID}_wheel"], 428, 126)
    near(ps[f"{ID}_kettle"], 2, 186)
    near(ps[f"{ID}_bolts"], 426, 196)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_granary.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in range(5)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    name = "boss_silklady" if (OUT / "boss_silklady.png").exists() and (SHEETS / "boss_silklady.json").exists() else "boss_oldginseng"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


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
        ("seat", 13, 5), ("trays", 4, 3), ("veil", 8, 3), ("wheel", 5, 5), ("lamp0", 2, 6), ("lamp1", 16, 6), ("bolts", 3, 9), ("kettle", 15, 9),
        ("trays", 12, 9), ("lamp2", 7, 9), ("bolts", 14, 10), ("veil", 1, 8), ("wheel", 6, 10))]
    put += [(gate().im, 6, 2, None), (chest(False).im, 9, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (9, 9)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (7, 4), (14, 7), (10, 10), (12, 6)))]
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
        who += [(im, px, py, 24, 45) for im, (px, py) in zip(mobs(), ((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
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


SIZES = {"trays": (54, 66), "wheel": (50, 48), "bolts": (52, 40), "lamp0": (26, 44), "lamp1": (26, 44), "lamp2": (26, 44), "kettle": (44, 50), "veil": (38, 70), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[2])
        preview(back.im, out / "bg.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(spread(ts).im, out / "field.png", 3)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "field", "wide"])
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
