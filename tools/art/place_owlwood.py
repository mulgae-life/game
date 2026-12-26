"""올빼미 숲(owlwood)의 타일, 소품, 전투 배경을 그린다. 짙은 남색 고목 숲에 은빛 달빛 기둥이 내리고 나무 구멍마다 호박색 눈이 빛난다.

실행: python3 tools/art/place_owlwood.py [미리보기 폴더]
- 출력: public/assets/의 tiles_owlwood·props_owlwood(png)와 bg_owlwood.png, tools/art/sheets/의 json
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
from place_frogpond import dome
from place_ginsengvale import mossbed, wood
from place_spiderwood import board, over, put, rim, scatter, within
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, rng

ID = "owlwood"
NIGHT, BLUE, STEEL, IVORY, HAIR = PAL["night"], PAL["blue"], PAL["steel"], PAL["ivory"], PAL["hair"]
ROCK, DIRT, PAPER, BRASS, RED = PAL["rock"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, WATER, PURPLE = PAL["fire"], PAL["fox"], PAL["water"], PAL["purple"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
OLD = [NIGHT[0], NIGHT[1], STEEL[0], IVORY[0], IVORY[1], IVORY[2]]
MOSS = [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
LEAVES = [NIGHT[0], BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
RAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
# 징은 샛노라면 과일로 보이므로 달빛 쪽으로 바랜 놋쇠를 쓴다
MOONY = [PAPER[0], BRASS[2], PAPER[3], FIRE[4], WHITE]


# ---------------------------------------------------------------- 함께 쓰는 붓

def eye(cv: Cv, cx: float, cy: float, r: float, look: float = 0.0, lid: float = 0.0) -> None:
    """어둠 속의 호박색 눈 하나. look은 눈동자가 쏠린 쪽, lid는 위 눈꺼풀이 덮은 비율"""
    if r < 1.6:
        x, y = round(cx - 0.5), round(cy - 0.5)
        cv.rect(x, y, 2, 2 if r > 1 else 1, FIRE[3]).px(x + (look > 0), y, FIRE[4])
        return
    if r < 3:
        # 작은 눈은 원으로 셈하면 눈동자가 십자로 뭉개지므로 찍어 둔 모양을 쓴다
        rows = [".wy.", "wyyo", "yyyo", ".oo."] if r < 2.3 else [".wwy.", "wwyyy", "wyyyo", "yyyoo", ".ooo."]
        n, hide = len(rows), round(len(rows) * lid)
        x, y = round(cx - n / 2 + 0.01), round(cy - n / 2 + 0.01)
        cv.grid(x, y + hide, rows[hide:], {"w": FIRE[4], "y": FIRE[3], "o": FIRE[2]})
        cv.rect(x + 1 + (n == 5 and look > 0), y + max(1, hide), 2, min(2, n - 1 - max(1, hide)), INK)
        return
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy)
    m = (d <= r) & (y > cy - r + r * 2 * lid)
    lay(cv, np.where(d > r - 0.9, 0, np.where(y > cy + r * 0.25, 1, 2)), [FIRE[2], FIRE[3], FIRE[4]], m)
    lay(cv, x * 0, [INK], m & (np.hypot(x - cx - look, y - cy) <= max(0.8, r * 0.42)))
    if r >= 3:
        cv.px(round(cx + look - r * 0.3), round(cy - r * 0.3), WHITE)


def eyes(cv: Cv, x: float, y: float, r: float, gap: float | None = None, look: float = 0.0, lid: float = 0.0) -> None:
    g = gap if gap is not None else r + 1.2
    for way in (-1, 1):
        eye(cv, x + way * g, y, r, look, lid)


def leaf(cv: Cv, x: int, y: int, k: int, ramp: Sequence[str], wrap: bool = False) -> None:
    """고목의 둥근 잎 한 장. ramp는 그늘, 바탕, 빛 셋"""
    shape = ([".lm.", "lmmd", ".mmd", "..d."], ["lm..", "mmm.", ".mmd", "..dd"], [".lm", "lmd", ".d."], ["..lm", ".lmm", "mmd.", "dd.."])[k % 4]
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch != ".":
                a, b = x + i, y + j
                cv.px(a % cv.w if wrap else a, b % cv.h if wrap else b, ramp["dml".index(ch)])


def spray(cv: Cv, pts: Sequence[tuple[int, int]], ramp: Sequence[str] = (BLUE[1], BLUE[2], BLUE[3])) -> None:
    """가지 끝에 모인 잎"""
    one = Cv(cv.w, cv.h)
    for k, (a, b) in enumerate(pts):
        leaf(one, a, b, k, ramp)
    over(cv, one)


def bell(cv: Cv, x: int, y: int, s: int = 0) -> None:
    """놋쇠 방울. s가 1이면 큰 것"""
    if s:
        one = Cv(11, 12).grid(0, 0, ["....kk.....", "...yhyy....", "..yhyyyo...", "..hhyyyo...", ".yhyyyyoo..", ".yhyyyyoo..", ".yhyyyyoo..", "hhyyyyyyooo", "ooooooooddd", "....kk.....", "....yo....."],
                                   {"k": INK, "h": FIRE[4], "y": BRASS[3], "o": BRASS[2], "d": BRASS[1]})
    else:
        one = Cv(6, 7).grid(0, 0, ["..yy..", ".hyyo.", ".hyyo.", "hyyyoo", "oooodd", "..ky.."], {"k": INK, "h": FIRE[4], "y": BRASS[3], "o": BRASS[2], "d": BRASS[1]})
    put(cv, one, x, y)


FEATHER = ["..........hw.", "........hwwd.", "......hkwwkd.", ".....hwkkkd..", "....hwwwwd...", "...hkwwkkd...", "..hwkkkd.....", "..hwwwd......", ".qhwdd.......", ".q...........", "q............"]


def feather(cv: Cv, x: int, y: int, flip: bool = False, edge: str | None = INK) -> None:
    """얼룩 깃털"""
    one = Cv(13, 11).grid(0, 0, FEATHER, {"h": IVORY[3], "w": PAPER[2], "d": PAPER[0], "k": ROCK[3], "q": IVORY[3]})
    put(cv, one.flip() if flip else one, x, y, edge)


def crescent(cv: Cv, cx: float, cy: float, r: float, ramp: Sequence[str] = GOLD, way: float = -42, deep: float = 0.44) -> np.ndarray:
    """way 쪽(도)으로 벌어진 초승달. 바깥 테가 밝고 안쪽 턱에 그늘이 진다"""
    x, y = mesh(cv.w, cv.h)
    ux, uy = math.cos(math.radians(way)), math.sin(math.radians(way))
    d = np.hypot(x - cx, y - cy)
    bite = np.hypot(x - cx - ux * r * deep, y - cy - uy * r * deep) - r * 0.84
    m = (d <= r) & (bite > 0)
    lev = 2.7 - (x - cx) / r * 1.1 - (y - cy) / r * 0.9
    lev = np.where(d > r - 1.2, lev + 1, np.where(d > r - 2.3, lev - 1, lev))
    lay(cv, np.clip(np.floor(np.where(bite < 1.1, lev - 1.2, lev)), 0, 4), ramp, m)
    return m


# ---------------------------------------------------------------- 타일

# 잎 사이로 떨어진 달빛 얼룩. 한 덩이로 두면 같은 무늬의 되풀이가 눈에 띄므로 작고 둥근 점을 흩는다
DAPPLES = [["..mm.....", ".mmmm....", ".mmm..mm.", "......mmm", "mm....mm.", "mm......."], [".mmm...", "mmmm...", ".mm..mm", ".....mm"]]
# 달빛이 앉으면 한 단계씩 밝아진다. 바닥의 결은 그대로 남아야 돌이 아니라 빛으로 보인다
MOONLIT = {NIGHT[2]: NIGHT[3], BLUE[1]: BLUE[2], NIGHT[3]: NIGHT[4], BLUE[2]: BLUE[3], BLUE[3]: BLUE[4], WATER[2]: WATER[3]}


def moonlight(cv: Cv, m: np.ndarray) -> None:
    """m 자리의 바닥 색을 한 단계 밝힌다"""
    arr = np.array(cv.im)
    out = np.zeros_like(arr)
    for a, b in MOONLIT.items():
        out[m & (arr[:, :, :3] == rgba(a)[:3]).all(2)] = rgba(b)
    cv.paste(Image.fromarray(out, "RGBA"), 0, 0)


# 이끼 사이의 짧은 풀. l 끝, d 뿌리
SPRIGS = [["l..", "ml.", ".dm"], ["..l", ".lm", "md."], ["l.l", "mlm", ".d."], [".l", "lm", "d."]]


def floor(var: int, plain: bool = False) -> Cv:
    """밝기가 같은 쪽빛 이끼 방석과 청회색 흙이 섞이고 달빛 얼룩이 드문드문 떨어졌다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, NIGHT[3])
    r = rng(8100, var)
    # 왕의 외투가 흙과 같은 청회색이라 이끼가 땅의 절반 넘게 덮어야 묻히지 않는다
    for x, y in scatter(8110 + var, 6, 6.6, 0.8):
        w, h = int(r.integers(9, 13)), int(r.integers(6, 9))
        for j in range(h):
            t = (j + 0.5) / h * 2 - 1
            b = max(2, round(w * math.sqrt(1 - t * t * 0.9)) - int(r.integers(0, 2)))
            for i in range(b):
                cv.px((x + (w - b) // 2 + i) % T, (y + j) % T, BLUE[2])
    # 이끼 방석의 아랫단에 성긴 그늘. 없으면 두 빛깔의 얼룩이 물이나 융단으로 보인다
    arr = np.array(cv.im)
    moss = (arr[:, :, :3] == rgba(BLUE[2])[:3]).all(2)
    under = moss & ~np.roll(moss, -1, 0)
    for j, i in zip(*np.nonzero(under)):
        # 한 점씩 떨어지면 모래처럼 지글거리므로 석 점씩 잇는다
        if (i // 3 + j) % 4 == 0:
            cv.px(int(i), int(j), BLUE[1])
    # 풀과 삭은 잎은 칸 안에서 끝난다
    for k, (x, y) in enumerate(scatter(8130 + var, 5 if not plain else 4, 6.2, 0.9)):
        x, y = min(x, T - 4), min(y, T - 4)
        if k == 3 and var % 2:
            cv.rect(x, y, 2, 1, HAIR[3]).px(x + 1, y + 1, HAIR[2])
        elif k % 7 == 5:
            cv.rect(x, y, 2, 1, NIGHT[2]).px(x + 2, y + 1, NIGHT[2])
        else:
            cv.grid(x, y, SPRIGS[(k + var) % 4], {"l": BLUE[3], "m": BLUE[2] if k % 2 else WATER[2], "d": BLUE[1]})
    if not plain:
        for x, y, k in (((11, 4, 0),), (), (), ((3, 13, 1),), (), ())[var]:
            lit = Cv(T, T).grid(x, y, DAPPLES[k], {"m": INK})
            moonlight(cv, alpha(lit))
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 2 + 1, plain=True)
    if var == 0:
        cv.dots([(6 + i, 18 - i // 2) for i in range(12)], NIGHT[2])
        feather(cv, 5, 6, False, BLUE[0])
        return cv
    # 나뭇잎 틈으로 쏟아진 달빛 웅덩이. 잎 그림자가 파고든 둥근 빛 여럿이 겹친다
    x, y = mesh(T, T)
    discs = ((10.5, 12, 7.6, 4.2), (15.5, 9.5, 5.4, 3.0), (7, 15, 4.4, 2.6), (14.5, 15.5, 4.2, 2.0), (19.6, 15.2, 1.4, 1.0), (5, 6.6, 1.8, 1.2), (3, 10.4, 1.0, 0.8))
    near = np.min([np.hypot((x - a) / p, (y - b) / q) for a, b, p, q in discs], axis=0)
    core = np.min([np.hypot((x - a) / (p - 2), (y - b) / (q - 1.4)) for a, b, p, q in discs[:3]], axis=0)
    lay(cv, x * 0, [NIGHT[4]], near < 1)
    lay(cv, x * 0, [STEEL[3]], core < 1)
    # 가장자리를 파고든 잎 그림자와 빛을 받고 선 풀
    for a, b, shade in ((12, 7, ["ss.", ".ss"]), (9, 15, [".ss", "ss."]), (17, 12, ["..s", ".ss"])):
        cv.grid(a, b, shade, {"s": NIGHT[3]})
    for a, b, k in ((6, 10, 0), (14, 9, 1), (11, 13, 2)):
        cv.grid(a, b, SPRIGS[k], {"l": BLUE[3], "m": BLUE[2], "d": BLUE[1]})
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 남빛 숲 지붕. 둥근 우듬지가 겹치고 달빛 받은 잎만 칸마다 다르다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, NIGHT[1])
    x, y = mesh(T, T)
    own = rng(8201, var)
    torn = rng(8203, var).random((T, T))
    # 우듬지의 자리와 크기는 두 칸이 같아 어느 쪽으로도 이어진다
    for k, (a, b, q) in enumerate(((4, 1, 6.0), (16, 3, 6.6), (22, 9, 5.4), (9, 9, 6.2), (1, 15, 5.8), (17, 16, 6.4), (9, 20, 5.6))):
        u, v = (x - a + T / 2) % T - T / 2, (y - b + T / 2) % T - T / 2
        d = np.hypot(u, v * 1.2) + (fbm((u + 40), (v + 40), 1.7, 1.5, 8202 + k, 2) - 0.5) * 3.6
        # 오른쪽 아래 테두리의 그늘이 우듬지를 떼어 놓는다. 끊기지 않으면 칸마다 되풀이되는 금으로 보인다
        lay(cv, np.where((d > q - 1.2) & (u * 0.6 + v > 0.5) & (torn < 0.36), 0, np.where(u * 0.6 + v > q * 0.25, 1, 2)), [NIGHT[0], NIGHT[1], BLUE[0]], d <= q)
        for _ in range(3):
            t, far = own.uniform(3.3, 5.6), q * own.uniform(0.2, 0.75)
            px, py = round(a + math.cos(t) * far), round(b + math.sin(t) * far * 0.8)
            for i, j in (((0, 0), (1, 0), (0, 1)), ((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 0)))[int(own.integers(3))]:
                cv.px((px + i) % T, (py + j) % T, BLUE[1])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 아름드리 고목이 어깨를 맞대고 달빛이 왼쪽 껍질만 훑는다. 24줄에서는 모든 번호의 굵기와 자리가 같다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(8310, var)
    cv.rect(0, 0, T, h, NIGHT[0])
    for ox in (0, T):
        lay(cv, x * 0, [BLUE[0]], np.abs(x - ox + 0.5) < 1.4)
    dn = (0.6, -0.5, 0.3)[var]
    head = ([(10.6, -4, 8.0), (11, 8, 8.4), (12, 18, 9.0)], [(12.4, -4, 9.4), (12, 10, 9.8), (12, 19, 9.6)], [(16.6, -4, 4.6), (16.4, 7, 5.0), (13.4, 17, 7.8)])[var]
    trunk = Cv(T, h)
    if var == 2:
        wood(trunk, [(4.6, -4, 3.4), (6, 7, 4.0), (9.4, 18, 6.6), (11, 24, 6)], OLD, 8322, 1.0, 0.45, mramp=MOSS, bend=4)
    wood(trunk, head + [(12, 24, 9.2), (12, 28, 9.2), (12 + dn, 38, 9.8), (12 + dn, 52, 12)], OLD, 8320 + (var == 1), 1.15, 0.42, mramp=MOSS, bend=4)
    over(cv, trunk, NIGHT[0], True)
    for k, pts in enumerate(([(8, 27, 0.7), (6, 36, 2.2), (3, 46, 3.0)], [(16.4, 28, 0.7), (18.6, 37, 2.2), (21.4, 46, 2.8)], [(12 + dn, 30, 0.7), (12 + dn * 3, 39, 2.2), (12 + dn * 6, 47, 3.2)])):
        wood(cv, pts, OLD, 8330 + var * 5 + k, 0.9, 0.5, mramp=MOSS, edge=NIGHT[0])
    if var == 1:
        # 나무 구멍 속의 눈. 구멍의 턱은 왼쪽 위가 그늘이고 오른쪽 아래가 빛난다
        d = np.hypot((x - 11.5) / 8.0, (y - 14) / 6.8)
        lay(cv, ((x - 11.5) + (y - 14) * 1.2 > 1).astype(float), [STEEL[0], IVORY[1]], d <= 1.22)
        lay(cv, x * 0, [INK], d <= 1)
        eyes(cv, 11.5, 14, 2.5, 3.5)
    elif var == 2:
        # 갈라진 줄기에 돋은 은빛 버섯
        for a, b in ((15, 14), (17, 18), (3, 31)):
            cv.grid(a, b, ["..ww..", ".wwwss", "wwssss", ".kkkk."], {"w": STEEL[4], "s": STEEL[2], "k": NIGHT[0]})
    else:
        # 부러진 가지의 옹이
        d = np.hypot((x - 13) / 3.2, (y - 15) / 3.8)
        lay(cv, (d < 0.6).astype(float), [IVORY[1], NIGHT[1]], d <= 1)
        cv.px(13, 15, STEEL[0])
    # 머리 위로 늘어진 잎. 양 끝의 높이는 모든 번호가 같다
    # 가운데가 더 처져야 줄기의 머리가 둥근 말뚝처럼 보이지 않는다
    lip = np.interp(np.arange(T), [0, 5, 9, 14, 19, T], [(6, 9, 11, 8, 5, 6), (6, 7, 4, 4, 6, 6), (6, 5, 8, 11, 9, 6)][var])
    for i in range(T):
        cv.rect(i, 0, 1, int(lip[i]), BLUE[0]).px(i, int(lip[i]), NIGHT[0])
    for k, a in enumerate((-2, 2, 6, 10, 14, 18, 22)):
        # 양 끝에 걸친 잎은 이웃 칸과 이어지게 모양이 같다
        same = a in (-2, 22)
        leaf(cv, a, int(lip[min(max(a + 2, 0), T - 1)]) - 3 + (0 if same else (k + var) % 2), 0 if same else k + var, (BLUE[0], BLUE[2], BLUE[3]))
    for k, a in enumerate((0, 5, 10, 15, 20)):
        leaf(cv, a, int(lip[a]) // 2 - 2 + int(r.integers(-1, 1)), k + var + 1, (BLUE[0], BLUE[1], BLUE[3] if k % 2 == var % 2 else BLUE[2]))
    # 발치의 이끼. 맨 아랫줄은 바닥의 두 빛깔로 풀린다
    foot = np.interp(np.arange(T), np.linspace(0, T, 7), [44] + [int(v) for v in r.integers(42, 46, 5)] + [44])
    for i in range(T):
        b = int(round(foot[i])) + (i * 7 + var) % 3 % 2
        cv.px(i, b - 1, NIGHT[0]).rect(i, b, 1, h - b, BLUE[1]).px(i, b, BLUE[3] if (i * 5 + var) % 7 < 3 else BLUE[2])
        cv.px(i, 47, (NIGHT[3], BLUE[2], BLUE[1], NIGHT[2])[(i * 5 + var) % 7 % 4])
    upper, lower = Cv(T, T), Cv(T, T)
    upper.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    lower.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return upper, lower


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def bed(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """소품의 발치를 덮은 푸른 이끼와 잔풀. 둥근 덩이로만 두면 방석으로 보인다"""
    g = rng(seed)
    one = Cv(cv.w, cv.h)
    mossbed(one, cx, cy, rx, ry, seed, MOSS[:3])
    foot = min(cv.h - 2, round(cy + ry * 0.7))
    n = max(4, round(rx * 0.8))
    for k in range(-n, n + 1):
        t = k / n
        a, high = cx + t * rx * 0.96, (ry + 2.6) * (1 - abs(t) * 0.5) * g.uniform(0.5, 1.15)
        b = foot - ry * 0.8 * (1 - t * t) * g.uniform(0, 1)
        for s in range(round(high)):
            c = BLUE[1] if s == 0 else BLUE[2] if s < high - 2 or k % 3 == 0 else BLUE[4] if t < -0.1 and k % 2 else BLUE[3]
            one.px(round(a + t * s * 0.8), round(b - s), c)
    over(cv, one)


def owl_finial(cv: Cv, cx: int, y: int) -> None:
    """장대 끝에 깎아 얹은 올빼미 머리"""
    put(cv, Cv(13, 12).grid(0, 0, ["h...........d", "hm.........dd", "hmmhhhhmmmmdd", "hmyyyymyyyyod", "hyywwyoywwyyo", "hyw##yoyw##yo", "hyy##yoyy##yo", "hmyyyyboyyyod", ".hmmmmbbmmmd.", ".hmhmmbmmmdd.", "..mmdmmdmdd..", "...dddddddd.."],
                              {"h": WOOD[4], "m": WOOD[3], "d": WOOD[1], "y": FIRE[3], "w": FIRE[4], "o": FIRE[2], "#": INK, "b": IVORY[3]}), cx - 6, y)


def perch() -> Cv:
    """순찰대가 앉아 쉬는 횃대. 큰 방울과 깃털을 매달고 꼭대기에 올빼미 머리를 깎아 얹었다"""
    cv = Cv(38, 54)
    wood(cv, [(19, 14, 2.6), (18.6, 30, 2.8), (19, 48, 3.4)], WOOD, 8400, 0.7)
    for pts in ([(18, 28, 1.4), (10, 20, 1.2)], [(20, 28, 1.4), (28, 20, 1.2)]):
        wood(cv, pts, WOOD, 8402, 0.5)
    wood(cv, [(3.4, 18, 2.4), (18, 17, 2.8), (34, 18, 2.4)], WOOD, 8403, 0.6)
    # 발톱에 긁힌 자리와 감은 끈
    for a in (7, 9, 11, 27, 29):
        cv.rect(a, 15, 1, 3, WOOD[0])
    one = Cv(38, 54)
    for a in range(16, 23, 2):
        one.rect(a, 14, 1, 7, PAPER[2]).rect(a + 1, 14, 1, 7, PAPER[0])
    over(cv, one)
    owl_finial(cv, 19, 2)
    cv.rect(7, 20, 1, 5, RED[2]).rect(30, 20, 1, 4, RED[2])
    bell(cv, 2, 25, 1)
    put(cv, Cv(6, 13).grid(0, 0, ["..hd..", ".hwwd.", ".hkkd.", "hwwwwd", "hkkkkd", "hwwwwd", "hkkkkd", "hwwwwd", ".hkkd.", ".hwwd.", "..hd..", "..q...", "..q..."][::-1], {"h": IVORY[3], "w": PAPER[2], "d": PAPER[0], "k": ROCK[3], "q": IVORY[3]}), 28, 24)
    bed(cv, 19, 49, 11, 4, 8405)
    return ink(cv)


def lantern(k: int) -> Cv:
    """가지에 건 둥근 등. 종이에 그린 초승달이 불빛에 비친다"""
    cv = Cv(28, 46)
    wood(cv, [(6, 43, 2.8), (5, 30, 2.4), (4.4, 16, 2.1), (8, 6, 1.8), (15, 4, 1.4), (20, 6, 0.9)], OLD, 8410, 0.8, 0.4, mramp=MOSS)
    wood(cv, [(4.8, 24, 1.4), (2.4, 18, 0.9)], OLD, 8411, 0.6)
    spray(cv, [(10, 1), (20, 4), (3, 5), (0, 15), (6, 9)])
    sway = k
    cv.rect(16 + sway, 7, 1, 6, RED[2])
    one = Cv(28, 46)
    x, y = mesh(28, 46)
    cx, cy = 16 + sway, 22
    d = np.hypot(x - cx, (y - cy) * 1.04)
    lit = [FOX[2], FIRE[3], FIRE[4], WHITE] if k else [FOX[1], FOX[2], FIRE[3], FIRE[4]]
    lay(one, np.clip(np.floor(3.9 - np.hypot(x - cx + 1.4, y - cy + 1.6) / 8.6 * 3.3), 0, 3), lit, d <= 8.6)
    lay(one, x * 0, [BLUE[1]], (np.hypot(x - cx + 0.5, y - cy) <= 5.0) & (np.hypot(x - cx - 2.0, y - cy + 1.6) > 4.4))
    one.rect(cx - 4, 13, 9, 2, BLUE[1]).rect(cx - 4, 13, 9, 1, BLUE[3]).rect(cx - 4, 30, 9, 2, BLUE[1]).rect(cx - 4, 30, 4, 1, BLUE[3])
    over(cv, one)
    cv.rect(cx, 32, 1, 6, RED[2]).rect(cx + 1, 34, 1, 4, RED[1]).px(cx, 32, BRASS[3])
    bed(cv, 8, 42, 7, 3, 8415)
    ink(cv)
    # 빛 부스러기는 외곽선 없이 떠다닌다
    return cv.dots([(26, 12), (9, 33), (25, 35)] if k else [(24, 11), (10, 34)], FIRE[4])


def cut_top(cv: Cv, cx: float, cy: float, rx: float, ry: float) -> None:
    """톱으로 자른 나무의 나이테"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    ring = (np.round(np.hypot((x - cx + 1) / rx, (y - cy) / ry) * rx / 2.6) % 2 == 0)
    lay(cv, np.where(d > 0.88, 2, 5 - ring * 1.0 - (x > cx + rx * 0.4)), RAW, d <= 1)


def book(cv: Cv, x: int, y: int, w: int, c: tuple[str, str, str], flip: bool = False) -> None:
    """옆으로 누인 공책 한 권. 등을 실로 꿰맸다"""
    one = Cv(w, 5)
    one.rect(0, 0, w, 5, c[1]).rect(0, 0, w, 1, c[2]).rect(0, 4, w, 1, c[0])
    a = 0 if flip else 4
    one.rect(a, 1, w - 4, 3, IVORY[3]).rect(a, 2, w - 4, 1, IVORY[2]).rect(a, 3, w - 4, 1, IVORY[1])
    for s in (1, 3):
        one.px(w - 3 if flip else 2, s, WHITE)
    put(cv, one, x, y)


def log() -> Cv:
    """순찰 일지를 쌓아 둔 그루터기. 펼친 일지와 붓, 졸음을 쫓는 촛불이 놓였다"""
    cv = Cv(44, 42)
    for pts in ([(10, 30, 4), (5, 36, 2.8), (2, 39, 1.4)], [(33, 30, 4), (38, 36, 2.8), (42, 39, 1.4)]):
        wood(cv, pts, OLD, 8420, 0.8, 0.5, mramp=MOSS)
    one = Cv(44, 42)
    x, y = mesh(44, 42)
    n = fbm(x, y, 1.5, 9, 8421, 2) - 0.5
    u = (x - 21.5) / (16 + np.clip(y - 30, 0, 9) * 0.35)
    m = (np.abs(u) <= 1) & (y >= 22) & (y <= 36 + 3 * np.sqrt(np.clip(1 - u * u, 0, 1)))
    lay(one, clean(np.clip(np.floor(3.2 - u * 2.0 + n * 3.4), 0, 5)), OLD, m)
    cut_top(one, 21.5, 22, 16, 5)
    over(cv, one)
    for pts in ([(18, 33, 2.2), (16, 37, 2.6), (14, 40, 1.6)], [(27, 33, 2.2), (28, 37, 2.6), (30, 40, 1.6)]):
        wood(cv, pts, OLD, 8423, 0.8, 0.5, mramp=MOSS)
    navy, crimson, straw = (BLUE[1], BLUE[2], BLUE[3]), (RED[0], RED[1], RED[2]), (BRASS[0], BRASS[1], BRASS[2])
    for k, (a, b, w, c) in enumerate(((7, 17, 19, navy), (9, 12, 18, crimson), (7, 7, 19, navy), (9, 2, 16, straw))):
        book(cv, a, b, w, c, k % 2 == 1)
    # 촛불
    put(cv, Cv(5, 13).grid(0, 0, ["..r..", ".ryr.", ".ywy.", "..y..", "..k..", ".wwi.", ".wwi.", ".wwi.", ".wwi.", ".wwi.", "ooooo", ".ooo."], {"r": FIRE[2], "y": FIRE[3], "w": IVORY[3], "k": INK, "i": IVORY[1], "o": BRASS[2]}), 31, 9)
    bed(cv, 6, 38.4, 6, 2.4, 8425)
    bed(cv, 37, 38.4, 6, 2.4, 8426)
    return ink(cv)


def hollow() -> Cv:
    """꺾인 고목 그루. 뚫린 구멍 속에서 눈 한 쌍이 내다본다"""
    cv = Cv(44, 56)
    wood(cv, [(32, 24, 3), (38, 16, 2.2), (40, 9, 1.2)], OLD, 8430, 0.8, 0.5, mramp=MOSS)
    for k, pts in enumerate(([(12, 42, 5), (6, 49, 3.4), (2, 53, 1.4)], [(31, 42, 5), (37, 49, 3.4), (42, 53, 1.4)])):
        wood(cv, pts, OLD, 8431 + k, 1, 0.5, mramp=MOSS)
    one = Cv(44, 56)
    # 부러진 속살
    one.poly([(9, 20), (9, 11), (12, 14), (14, 3), (18, 11), (21, 6), (24, 13), (28, 9), (31, 15), (34, 13), (34, 22)], RAW[3])
    one.poly([(24, 20), (24, 13), (28, 9), (31, 15), (34, 13), (34, 22)], RAW[2])
    for a, b in ((14, 5), (21, 8), (28, 11), (10, 13)):
        one.line([(a, b), (a, 19)], RAW[5])
    for a, b in ((17, 11), (25, 14), (32, 16)):
        one.line([(a, b), (a, 20)], RAW[1])
    over(cv, one)
    wood(cv, [(21.5, 28, 12.6), (21.5, 36, 12.4), (21.5, 40.4, 12.8)], OLD, 8434, 1.2, 0.3, mramp=MOSS)
    for a in range(9, 35):
        b = 17 + (a * 7) % 5
        cv.rect(a, b, 1, 22 - b, OLD[4 if a < 18 else 3 if a < 27 else 2]).px(a, b - 1, INK)
    x, y = mesh(44, 56)
    d = np.hypot((x - 21) / 9.4, (y - 32) / 8.4)
    lay(cv, ((x - 21) + (y - 32) * 1.3 > 1).astype(float), [STEEL[0], IVORY[2]], d <= 1.2)
    lay(cv, x * 0, [INK], d <= 1)
    lay(cv, x * 0, [NIGHT[1]], (np.hypot((x - 21) / 7.4, (y - 37) / 6) <= 1) & (d <= 0.92))
    eyes(cv, 21, 31.5, 3.4, 4.4)
    cv.dots([(21, 35), (20, 35), (21, 36)], IVORY[2])
    for k, pts in enumerate(([(17, 46, 2.4), (15, 50, 2.6), (12, 53, 1.4)], [(27, 46, 2.4), (28, 50, 2.6), (31, 53, 1.4)])):
        wood(cv, pts, OLD, 8437 + k, 0.8, 0.5, mramp=MOSS)
    spray(cv, [(37, 5), (40, 9), (34, 10), (38, 13)])
    # 세 방석의 바닥 높이가 달라야 발치가 자로 그은 줄이 되지 않는다
    bed(cv, 7, 51.6, 5.4, 2.4, 8440)
    bed(cv, 36, 52.2, 6.4, 2.4, 8441)
    feather(cv, 17, 43)
    return ink(cv)


def pool() -> Cv:
    """달이 비친 옹달샘. 이끼 낀 둔덕이 물을 안고 갈대와 흰 꽃이 둘렀다"""
    cv = Cv(52, 34)
    x, y = mesh(52, 34)
    n = fbm(x, y, 4, 3, 8450, 2) - 0.5
    # 물가를 둘러 솟은 이끼 둔덕. 앞쪽이 높다
    bank = np.hypot((x - 25.5) / 24, (y - 20) / 12) + n * 0.2
    lay(cv, clean(np.clip(np.floor(2.6 - (y - 20) / 12 * 1.2 - (x - 25) / 24 * 0.7 + n * 2), 0, 3), 2), MOSS[:4], bank < 1)
    d = np.hypot((x - 25.5) / 18.6, (y - 18) / 7.6) + n * 0.10
    lay(cv, x * 0, [INK], d < 1.10)
    lay(cv, (y > 15 - n * 6).astype(float) + (y > 21.5), [NIGHT[1], WATER[1], WATER[2]], d < 1)
    # 물에 비친 은빛 보름달. 둥근 윤곽은 지키고 아래에 잔물결만 긋는다
    r = np.hypot((x - 25.5) / 6.4, (y - 18) / 5.4)
    m = (r <= 1) & (d < 0.97)
    crater = (np.hypot(x - 28, y - 16.4) < 1.5) | (np.hypot(x - 23.4, y - 18.6) < 1.2)
    lay(cv, np.where(crater, 1, np.where((r > 0.8) & (x + y > 43.5), 0, 2)), [STEEL[3], STEEL[4], WHITE], m)
    cv.rect(22, 21, 4, 1, WATER[2]).rect(27, 20, 5, 1, WATER[2]).rect(17, 21, 3, 1, STEEL[4]).rect(33, 20, 2, 1, STEEL[4]).rect(23, 24, 5, 1, STEEL[4])
    for a, b, w in ((11, 16, 4), (36, 18, 5), (14, 20, 4), (34, 14, 3), (19, 24, 5), (28, 24, 6)):
        cv.rect(a, b, w, 1, BLUE[4] if b < 22 else WATER[3])
    # 둔덕의 돌
    for a, b, q in ((6, 16, 3.4), (45, 17, 3.0), (38, 27.4, 3.6), (32, 29.6, 2.6)):
        one = Cv(52, 34)
        dome(one, a, b, q, q * 0.8, [STEEL[0], IVORY[0], IVORY[1], IVORY[2]])
        over(cv, one)
    # 갈대
    one = Cv(52, 34)
    for a, b, t, lean in ((43, 26, 14, 1), (46, 27, 20, 2), (48, 27, 13, 1)):
        one.line([(a, b), (a + lean, b - t)], WATER[3]).rect(a + lean, b - t, 2, 5, DIRT[1]).rect(a + lean, b - t, 1, 5, DIRT[3])
    over(cv, one)
    bed(cv, 14, 28, 10, 2.8, 8455)
    bed(cv, 46, 28, 5, 2.6, 8456)
    for a, b in ((8, 24), (15, 26), (21, 28)):
        put(cv, Cv(4, 4).grid(0, 0, [".ww.", "wyyw", "wyys", ".ss."], {"w": WHITE, "s": STEEL[3], "y": BRASS[3]}), a, b, BLUE[0])
    return ink(cv)


def gong() -> Cv:
    """밤 시각을 알리는 초승달 모양 징과 틀"""
    cv = Cv(50, 52)
    for a, way in ((8, -1), (41, 1)):
        board(cv, [(a - 2, 10), (a + 2, 10), (a + 2, 47), (a - 2, 47)], WOOD, 8460 + a)
        board(cv, [(a - 5, 45), (a + 5, 45), (a + 6, 49), (a - 6, 49)], WOOD, 8462 + a)
    board(cv, [(7, 41), (42, 41), (42, 44), (7, 44)], WOOD, 8464)
    one = Cv(50, 52)
    # 양 끝이 들린 들보
    x, y = mesh(50, 52)
    lift = np.round((np.abs(x - 24.5) / 22) ** 3 * 4)
    m = (y >= 7 - lift) & (y <= 11 - lift) & (x >= 2) & (x <= 47)
    lay(one, np.where(y == 7 - lift, 3, np.where(y >= 11 - lift, 0, 2 - (x % 9 == 4))), [RED[0], RED[1], RED[2], RED[3]], m)
    over(cv, one)
    for a in (8, 41):
        cv.rect(a - 1, 9, 3, 2, BRASS[2]).px(a - 1, 9, BRASS[3])
    for a, b, top in ((20, 14, 21), (37, 28, 36), (13, 21, 14)):
        cv.line([(top, 12), (a, b)], RED[2]).line([(top + 1, 12), (a + 1, b)], RED[0])
    one = Cv(50, 52)
    crescent(one, 24.5, 26, 14.4, MOONY, deep=0.5)
    over(cv, one)
    # 끈을 꿴 자리와 채로 치는 자리
    for a, b in ((19, 13), (36, 28), (12, 21)):
        cv.rect(a, b, 2, 2, RED[2]).px(a, b, RED[3])
    d = np.hypot(x - 15.5, y - 32.5)
    lay(cv, (d < 1.4).astype(float), [BRASS[1], WHITE], d <= 2.6)
    # 기대 놓은 채
    one = Cv(50, 52)
    one.line([(33, 47), (40, 30)], WOOD[3], 2).line([(32, 47), (39, 30)], WOOD[4]).oval(37, 24, 8, 8, IVORY[2]).oval(37, 24, 6, 6, IVORY[3]).line([(39, 31), (43, 30)], RED[2])
    over(cv, one)
    bed(cv, 5, 48.6, 4.6, 2, 8468)
    bed(cv, 45, 48.6, 4, 2, 8469)
    return ink(cv)


# 소품 시트의 폭(160)을 넘지 못한다. 그림은 양옆에 4px씩 여유를 두고 그린 뒤 잘라 낸다
SEAT = (160, 142)


def snag(cv: Cv, pts: Sequence[tuple[float, float]], seed: int, lit: float) -> None:
    """벼락에 쪼개진 나무의 속살. 결을 따라 세로로 뜯겨 끝이 뾰족하고 골이 깊다"""
    one = Cv(cv.w, cv.h)
    one.poly([(round(a), round(b)) for a, b in pts], RAW[3])
    x, y = mesh(cv.w, cv.h)
    m = alpha(one)
    n = fbm(x, y, 1.6, 26, seed, 2) - 0.5
    left = m & ~np.roll(m, 1, 1)
    right = m & ~np.roll(m, -1, 1)
    lay(one, clean(np.clip(np.floor(3.0 + lit + n * 5.4 + left * 1.5 - right * 1.5), 0, 5)), RAW, m)
    over(cv, one)


def seat() -> Cv:
    """파수대장의 자리. 벼락에 두 갈래로 쪼개진 고목 꼭대기에 큰 횃대를 가로질렀다. 왕이 앞에 서도 두 뾰족한 갈래와 횃대 끝이 둘레로 나온다"""
    w, h = SEAT[0] + 8, SEAT[1]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤쪽 속살. 가운데가 낮고 양옆으로 솟는다
    snag(cv, [(26, 118), (24, 34), (30, 44), (36, 28), (41, 50), (48, 42), (54, 62), (62, 54), (70, 70), (80, 62), (88, 72), (98, 56), (106, 66), (114, 46), (121, 56), (130, 38), (138, 50), (144, 40), (144, 118)], 8500, -0.7)
    # 벼락이 태운 골
    burn = np.hypot((x - 84) / 26, (y - 92) / 30) + (fbm(x, y, 3, 12, 8501, 2) - 0.5) * 0.8
    lay(cv, (burn < 0.62).astype(float), [ROCK[1], INK], (burn < 0.95) & alpha(cv) & (y > 56))
    # 왼쪽 갈래가 높고 오른쪽이 낮다
    for k, (pts, tip) in enumerate((([(24, 112, 17), (21, 84, 13), (20, 58, 11), (22, 38, 9)], [(13, 44), (11, 26), (15, 31), (18, 4), (22, 20), (26, 11), (28, 27), (32, 22), (31, 46)]),
                                    ([(146, 112, 14), (148, 90, 12.4), (149.6, 70, 11), (149, 56, 9.4)], [(139, 62), (139, 45), (143, 50), (147, 26), (150, 40), (155, 32), (156, 47), (160, 43), (158, 64)]))):
        snag(cv, tip, 8504 + k, 0.7 if k == 0 else 0.0)
        wood(cv, pts, OLD, 8506 + k, 1.3, 0.35, mramp=MOSS)
        # 껍질과 속살의 경계가 톱니처럼 물린다
        a0, a1, top = ((13, 31, 34) if k == 0 else (140, 158, 53))
        for a in range(a0, a1 + 1):
            b = top + (a * 7) % 9
            cv.rect(a, b, 1, top + 12 - b, OLD[5 - (a - a0) // 5] if k == 0 else OLD[4 - (a - a0) // 5]).px(a, b - 1, INK)
    # 왼쪽 갈래의 구멍에서 내다보는 눈과 날수를 센 칼금
    d = np.hypot((x - 20) / 7, (y - 62) / 6.4)
    lay(cv, ((x - 20) + (y - 62) * 1.3 > 1).astype(float), [STEEL[0], IVORY[2]], d <= 1.22)
    lay(cv, x * 0, [INK], d <= 1)
    eyes(cv, 20, 62, 2.4, 3.2)
    # 앞쪽 껍질 벽과 뿌리
    for k, pts in enumerate(([(22, 112, 13), (15, 128, 7), (9, 137, 3)], [(146, 112, 13), (153, 128, 7), (159, 137, 3)])):
        wood(cv, pts, OLD, 8510 + k, 1.2, 0.5, mramp=MOSS)
    one = Cv(w, h)
    rimy = 96 + 9 * np.sqrt(np.clip(1 - ((x - 84) / 66) ** 2, 0, 1)) + (fbm(x, y * 0, 3, 9, 8514, 2) - 0.5) * 7
    u = (x - 84) / (62 + np.clip(y - 112, 0, 30) * 0.32)
    n = fbm(x - 84 + 90 + np.sin(y / 9) * 2, y, 3.0, 19, 8515, 2) - 0.5
    m = (np.abs(u) <= 1) & (y >= rimy) & (y < 138)
    lay(one, clean(np.clip(np.floor(3.5 - u * 1.7 + n * 5.0 - (n < -0.15) * 1.0 - (y > 126) * 0.6), 0, 5)), OLD, m)
    lay(one, x * 0, [RAW[4]], m & (y < rimy + 1.6))
    lay(one, x * 0, [RAW[2]], m & (y >= rimy + 1.6) & (y < rimy + 2.6))
    over(cv, one)
    for k, (a, b) in enumerate(((44, -8), (66, -3), (100, 4), (124, 8))):
        # 위쪽은 벽의 결에 묻히고 발치에서만 도드라진다
        wood(cv, [(a - b * 0.2, 112, 1.2), (a, 120, 3.0), (a + b * 0.6, 130, 5.4), (a + b * 1.6, 138, 3.6)], [NIGHT[1], *OLD[2:]], 8520 + k, 1.0, 0.5, edge=None, mramp=MOSS)
    # 큰 횃대
    wood(cv, [(12, 80, 5.6), (40, 83, 6.4), (84, 84, 6.6), (128, 83, 6.2), (156, 79, 5.2)], WOOD, 8530, 1.0)
    for cx, rx in ((8.6, 3.0), (159, 2.8)):
        d = np.hypot((x - cx) / rx, (y - 79.6) / 5)
        one = Cv(w, h)
        lay(one, np.where(d > 0.8, 2, np.where(d > 0.4, 4, 3)), RAW, d <= 1)
        over(cv, one)
    # 밧줄로 갈래에 묶고 발톱에 긁혔다
    for a in (18, 146):
        one = Cv(w, h)
        for i in range(-8, 9, 3):
            # 통나무의 둥근 면을 따라 위는 밝고 아래는 어둡다
            for j in range(18):
                c = PAPER[max(0, min(3, 3 - j // 6 - (j < 1)))]
                one.rect(a + i + j // 7, 74 + j, 2, 1, c).px(a + i + 2 + j // 7, 74 + j, DIRT[1])
        over(cv, one)
        cv.line([(a - 9, 86), (a + 11, 78)], PAPER[2]).line([(a - 9, 87), (a + 11, 79)], PAPER[0])
    for a in (34, 37, 40, 126, 129, 132):
        cv.line([(a, 78), (a - 1, 84)], WOOD[0]).line([(a + 1, 78), (a, 83)], WOOD[4])
    # 횃대에 늘어뜨린 방울과 깃발
    for a, b, big in ((11, 86, 1), (156, 85, 1), (32, 91, 0), (135, 91, 0)):
        cv.rect(a, b, 1, 6, RED[2])
        bell(cv, a - 4 if big else a - 2, b + 6, big)
    # 양 갈래의 둥근 등
    for a, b, ln in ((40, 40, 6), (127, 52, 6)):
        way = 1 if a < 84 else -1
        wood(cv, [(a - way * 14, b + 4, 2.6), (a - way * 6, b - 3, 2.0), (a + way * 2, b - 4, 1.0)], OLD, 8540 + a, 0.7, 0.4, mramp=MOSS)
        cv.rect(a, b - 3, 1, ln, RED[2])
        one = Cv(w, h)
        q = np.hypot(x - a, y - b - ln - 4)
        lay(one, np.clip(np.floor(3.9 - np.hypot(x - a + 1, y - b - ln - 3) / 6.4 * 3), 0, 3), [FOX[2], FIRE[3], FIRE[4], WHITE], q <= 6.4)
        one.rect(a - 3, b + ln - 3, 7, 2, BLUE[1]).rect(a - 3, b + ln + 10, 7, 2, BLUE[1]).rect(a - 3, b + ln - 3, 7, 1, BLUE[3])
        over(cv, one)
        spray(cv, [(a - way * 10 - 2, b - 5), (a + way * 2 - 2, b - 9), (a + way * 5 - 2, b - 5)])
    # 앞벽에 새긴 날수
    for a in (30, 40, 118, 128):
        for i in range(4):
            cv.rect(a + i * 2, 113, 1, 6, NIGHT[0])
        cv.line([(a - 1, 118), (a + 7, 114)], RAW[5])
    for a, q, s in ((14, 8, 8550), (52, 10, 8551), (112, 11, 8552), (153, 8, 8553), (84, 8, 8554)):
        bed(cv, a, 137, q, 3.4, s)
    feather(cv, 60, 126)
    feather(cv, 134, 125, True)
    one = Cv(*SEAT)
    paste_in(one, cv, -4, 0)
    return ink(one)


def props() -> dict[str, Cv]:
    out = {"perch": perch(), "log": log(), "hollow": hollow(), "pool": pool(), "gong": gong(), "seat": seat()} | {f"lantern{k}": lantern(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
TOWER = 240
HAZE = [BLUE[0], BLUE[1], NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]
# (위쪽 x, 아래쪽 x, 아래쪽 반폭, 옮기는 단계). 모두 구름 뒤의 달 한 곳에서 갈라져 나온다
BEAMS = ((208, 176, 9), (178, 118, 11), (146, 62, 7), (276, 300, 10), (306, 356, 8), (334, 424, 13))


def fade(cv: Cv, m: np.ndarray, step: int) -> None:
    """HAZE 색을 step만큼 옮긴다. 이 색이 아닌 픽셀은 그대로 둔다"""
    arr = np.array(cv.im)
    out = np.zeros_like(arr)
    for i, c in enumerate(HAZE):
        hit = m & (arr[:, :, :3] == rgba(c)[:3]).all(2)
        out[hit] = rgba(HAZE[max(0, min(len(HAZE) - 1, i + step))])
    cv.paste(Image.fromarray(out, "RGBA"), 0, 0)


def sky(cv: Cv) -> None:
    """갈라진 구름. 달은 구름 뒤에 숨었고 틈마다 은빛 테가 빛난다"""
    x, y = mesh(BW, BH)
    glow = 1 - np.hypot((x - TOWER) / 190, (y - 26) / 62)
    n = fbm(x, y, 34, 8, 8601, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(0.9 + glow * 3.2 + n * 1.6), 0, 4), 2), HAZE)
    g = rng(8602)
    for _ in range(46):
        a, b = int(g.integers(0, BW)), int(g.integers(4, 60))
        if abs(a - TOWER) > 90:
            cv.px(a, b, STEEL[4] if g.random() < 0.4 else NIGHT[4])
    # 뭉게구름 세 겹. 틈 쪽을 보는 윗면에 은빛이 앉는다
    for k, (base, wide, seed, ramp) in enumerate(((44, 26, 8610, [BLUE[1], NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]), (26, 34, 8620, [BLUE[1], BLUE[1], NIGHT[3], NIGHT[4], STEEL[4]]), (8, 42, 8630, [BLUE[0], BLUE[0], BLUE[1], NIGHT[3], STEEL[3]]))):
        blobs = []
        for a in np.arange(-20, BW + 30, wide * 0.62):
            off = abs(a - TOWER) / 240
            if off * 240 < (30, 44, 0)[k] + g.uniform(-8, 8):
                continue
            blobs.append((a + g.uniform(-6, 6), base - off * (4, 6, -4)[k] + g.uniform(-5, 5), wide * g.uniform(0.55, 0.9), g.uniform(5, 9), -0.10 + 0.16 * (1 - min(1, off))))
        blobs.sort(key=lambda b: b[1])
        within(cv, 0, 0, BW, 80, lambda c: foliage(c, blobs, ramp, seed, ragged=0.26, cell=(5, 3), rough=0.25, flat=0.62))


def far_woods(cv: Cv) -> None:
    """겹겹의 고목 숲. 뒤쪽일수록 달빛 안개에 잠겨 옅다"""
    g = rng(8640)
    x, y = mesh(BW, BH)
    for k, (tone, top, size, gap, clear) in enumerate((([HAZE[2], HAZE[2], HAZE[3]], 66, 9, 15, 0), ([HAZE[1], HAZE[2], HAZE[2]], 58, 12, 22, 44), ([HAZE[0], HAZE[1], HAZE[1]], 46, 16, 31, 84))):
        m = np.zeros(x.shape, bool)
        crowns = []
        for a in np.arange(-10, BW + 20, gap):
            a = a + g.uniform(-0.3, 0.3) * gap
            off = abs(a - TOWER)
            if off < clear:
                continue
            r = size * g.uniform(0.10, 0.18)
            c = a + (y - 90) * g.uniform(-0.05, 0.05)
            m |= (np.abs(x - c) < r * (1 + np.clip(y - 92, 0, 14) * 0.10)) & (y > top) & (y < SEAM + 4)
            # 위에서 갈라진 가지
            for way in (-1, 1):
                t = (x - c) * way
                m |= (t > 0) & (t < size) & (np.abs(y - (top + size * 1.5 - t)) < r * 0.6) & (y > top)
            for i in range(5):
                crowns.append((a + (i - 2) * size * 0.45 + g.uniform(-2, 2), top - off * 0.045 + abs(i - 2) * size * 0.14 + g.uniform(-3, 3), size * g.uniform(0.6, 0.9), size * g.uniform(0.45, 0.7), g.uniform(-0.1, 0.05)))
        lay(cv, x * 0, [tone[0]], m)
        crowns.sort(key=lambda b: b[1])
        within(cv, 0, 0, BW, 104, lambda c: foliage(c, crowns, [tone[0], tone[0], tone[1], tone[1], tone[2]], 8650 + k * 40, ragged=0.4, cell=(2.6, 2.2), rough=0.5))


def beam_mask(x: np.ndarray, y: np.ndarray, a: float, b: float, w: float, foot: float = SEAM + 8) -> np.ndarray:
    t = np.clip((y - 8) / (foot - 8), 0, 1)
    return (y > 8) & (y < foot) & (np.abs(x - (a + (b - a) * t)) <= w * (0.35 + 0.65 * t))


def beams(cv: Cv) -> None:
    """구름 틈에서 부챗살로 내려오는 달빛 기둥"""
    x, y = mesh(BW, BH)
    for a, b, w in BEAMS:
        fade(cv, beam_mask(x, y, a, b, w), 1)
        fade(cv, beam_mask(x, y, a, b, w * 0.45), 1)


def owl_shape(cv: Cv, cx: float, foot: float, s: float, c: str, lit: str) -> None:
    """가지에 앉은 부엉이의 그림자. s는 키"""
    x, y = mesh(cv.w, cv.h)
    body = np.hypot((x - cx) / (s * 0.33), (y - foot + s * 0.36) / (s * 0.38)) <= 1
    head = np.hypot((x - cx) / (s * 0.30), (y - foot + s * 0.70) / (s * 0.24)) <= 1
    ear = np.zeros(x.shape, bool)
    for way in (-1, 1):
        t = np.clip((foot - s * 0.80 - y) / (s * 0.24), 0, 1)
        ear |= (np.abs((x - cx) * way - s * (0.17 + 0.10 * t)) <= s * 0.10 * (1 - t)) & (y > foot - s * 1.03) & (y < foot - s * 0.76)
    m = body | head | ear
    lay(cv, x * 0, [c], m)
    if s > 7:
        lay(cv, x * 0, [lit], m & ~np.roll(m, 1, 1) & (x < cx))


def warden(cv: Cv) -> None:
    """꼭대기에서 숲을 내려다보는 파수대장. 달빛을 등져 몸은 어둡고 윤곽과 눈만 빛난다. 횃대는 48줄에 있다"""
    x, y = mesh(cv.w, cv.h)
    u = x - 32
    one = Cv(cv.w, cv.h)
    # 꽁지깃이 횃대 아래로 내려온다
    lay(one, (np.abs(u) % 4 < 1).astype(float), [NIGHT[0], NIGHT[2]], (np.abs(u) <= 6.4 - np.clip(y - 56, 0, 9) * 0.5) & (y > 44) & (y < 60 - np.abs(u) * 0.8))
    half = np.interp(y, [13, 19, 26, 34, 42, 48, 51], [9, 15.5, 18, 17.5, 14, 9.5, 5])
    cloak = (np.abs(u) <= half) & (y >= 13) & (y < 50 - (np.abs(u) % 4 < 2) * 2)
    scale = ((np.round(y) % 4 == 0) & (np.abs((u + (np.floor(y / 4) % 2) * 3) % 6 - 3) < 1.6)) | ((np.round(y) % 4 == 3) & (np.abs((u + (np.floor(y / 4) % 2) * 3) % 6 - 3) >= 2.4))
    lev = np.where(np.abs(u) > half - 4.5, np.where(np.abs(np.abs(u) - half + 4.5) < 0.6, 2, (np.round(y + np.abs(u)) % 5 == 0) * 2), scale * (1 + (u < 0)))
    lay(one, np.where(y > 24, lev, 0), [NIGHT[0], NIGHT[1], NIGHT[2]], cloak)
    head = np.hypot(u / 14, (y - 17) / 9.4) <= 1
    t = np.clip((11 - y) / 10, 0, 1)
    ear = (np.abs(np.abs(u) - 8.6 - 6 * t) <= 4.2 * (1 - t) + 0.3) & (y >= 1) & (y <= 11)
    lay(one, x * 0, [NIGHT[0]], head | ear)
    m = alpha(one)
    lay(cv, (y > 30).astype(float) + (y > 46), [STEEL[4], STEEL[3], NIGHT[4]], rim(m))
    cv.paste(one, 0, 0)
    for way in (-1, 1):
        d = np.hypot(u - way * 5.8, y - 18)
        lay(cv, (d > 5.6).astype(float), [NIGHT[1], NIGHT[3]], (d <= 6.6) & head & (u * way > 0.5))
        eye(cv, 32 + way * 5.8, 18, 4.3)
        # 치켜 올라간 눈썹 깃과 눈 밑의 그늘
        cv.line([(32 + way * 2, 14), (32 + way * 12, 9)], STEEL[3]).line([(32 + way * 2, 15), (32 + way * 12, 10)], NIGHT[0])
        cv.line([(32 + way * 5, 24), (32 + way * 8, 24)], PURPLE[1])
    cv.rect(31, 21, 3, 2, BRASS[3]).rect(32, 23, 1, 2, BRASS[1])
    # 목에 건 징. 위로 벌리면 웃는 입으로 보이므로 옆으로 눕힌다
    cv.line([(24, 27), (31, 36)], NIGHT[4]).line([(40, 27), (33, 36)], NIGHT[4])
    crescent(cv, 32, 39, 4.6, MOONY, -20, 0.5)
    for a in (25, 35):
        cv.rect(a, 47, 5, 3, BRASS[1]).rect(a, 47, 1, 3, BRASS[3]).rect(a + 2, 47, 1, 3, BRASS[3]).rect(a + 4, 47, 1, 3, BRASS[3])


def tower(cv: Cv) -> None:
    """망루로 쓰는 벼락 맞은 고목. 꼭대기 횃대에서 파수대장이 내려다본다"""
    cx = TOWER
    dark = [NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[2], IVORY[0], IVORY[1]]
    one = Cv(BW, BH)
    for k, pts in enumerate(([(cx - 14, 92, 9), (cx - 30, 102, 6), (cx - 52, 108, 2)], [(cx + 14, 92, 9), (cx + 30, 102, 6), (cx + 54, 107, 2)], [(cx - 6, 96, 8), (cx - 12, 106, 5), (cx - 20, 111, 2)], [(cx + 8, 96, 8), (cx + 14, 106, 5), (cx + 24, 111, 2)])):
        wood(one, pts, dark, 8660 + k, 1.1, 0.45, mramp=MOSS[:4])
    # 쪼개진 꼭대기의 속살. 횃대 양옆으로 솟고 밑은 줄기 속에 묻힌다
    snag(one, [(cx - 17, 60), (cx - 21, 50), (cx - 25, 30), (cx - 21, 38), (cx - 18, 26), (cx - 14, 46), (cx, 54), (cx + 14, 46), (cx + 18, 32), (cx + 21, 41), (cx + 25, 35), (cx + 21, 50), (cx + 17, 60)], 8665, -0.3)
    trunk = Cv(BW, BH)
    wood(trunk, [(cx, 66, 19), (cx, 80, 19), (cx, 96, 22), (cx, 112, 26)], dark, 8666, 1.2, 0.3, mramp=MOSS[:4])
    x, y = mesh(BW, BH)
    arr = np.array(trunk.im)
    arr[y > 105 + 3 * np.sqrt(np.clip(1 - ((x - cx) / 26) ** 2, 0, 1))] = 0
    one.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    for a in range(cx - 19, cx + 20):
        b = 50 + (a * 7) % 9
        one.rect(a, b, 1, 58 + (a * 5) % 7 - b, dark[4 if a < cx - 8 else 3 if a < cx + 6 else 2]).px(a, b - 1, INK)
    over(cv, one, NIGHT[0], True)
    # 뿌리의 머리는 가늘게 시작해 줄기의 결에 묻힌다
    for k, pts in enumerate(([(cx - 11, 76, 0.7), (cx - 14, 88, 3), (cx - 18, 99, 5.2), (cx - 30, 110, 2.4)], [(cx + 13, 78, 0.7), (cx + 15, 89, 3), (cx + 19, 99, 5.2), (cx + 33, 110, 2.4)])):
        wood(cv, pts, dark, 8667 + k, 1.1, 0.5, mramp=MOSS[:4], edge=NIGHT[0])
    # 큰 횃대와 파수대장
    wood(cv, [(cx - 54, 47, 2.6), (cx - 20, 49, 3.4), (cx + 20, 49, 3.4), (cx + 52, 46, 2.4)], WOOD[:4], 8670, 0.8, edge=NIGHT[0])
    within(cv, cx - 32, 1, 65, 66, warden)
    # 초승달 징과 등
    one = Cv(BW, BH)
    crescent(one, cx - 44, 61, 8, MOONY, deep=0.5)
    over(cv, one, NIGHT[0], True)
    cv.line([(cx - 48, 50), (cx - 48, 54)], RED[2]).line([(cx - 38, 50), (cx - 37, 61)], RED[2])
    round_lamp(cv, cx + 44, 50, 5, 3.6)
    # 파수꾼들이 드나드는 문과 살창. 창살이 하나면 고양이 눈으로 보이므로 열십자로 나눈다
    for a, b in ((cx - 9, 66), (cx + 6, 70)):
        put(cv, Cv(7, 8).grid(0, 0, [".ooooo.", "oyyboyo", "oywbwyo", "obbbbbo", "oywbwyo", "oyybyyo", "oyybyyo", "ddddddd"], {"o": FIRE[2], "y": FIRE[3], "w": FIRE[4], "b": DIRT[0], "d": WOOD[3]}), a - 3, b - 4, NIGHT[0])
    put(cv, Cv(9, 13).grid(0, 0, ["..ooooo..", ".oyyyyyo.", "oyywwwyyo", "oywwwwwyo", "oywwwwwyo", "oywwwwwyo", "oyywwwyyo", "oyywwwyyo", "oyyyyyyyo", "oyyyyyyyo", "ooyyyyyoo", "ddddddddd", "ddddddddd"], {"o": FIRE[2], "y": FIRE[3], "w": FIRE[4], "d": WOOD[2]}), cx - 5, 81, NIGHT[0])
    # 문까지 뿌리를 타고 오르는 통나무 계단
    for i in range(6):
        wide = 9 + i // 2 * 2 + (i > 3) * 2
        a, b = cx - 1 - wide // 2, 95 + i * 3
        cv.rect(a - 1, b, wide + 2, 3, NIGHT[0]).rect(a, b, wide, 2, WOOD[2]).rect(a, b, wide, 1, WOOD[4]).rect(a + wide - 3, b, 3, 1, WOOD[3])
    for a, b in ((cx - 11, 92), (cx + 9, 92), (cx - 14, 103), (cx + 12, 103)):
        cv.rect(a - 1, b, 3, 8, NIGHT[0]).rect(a, b, 1, 8, WOOD[3]).rect(a - 1, b - 3, 3, 3, FIRE[3]).px(a, b - 2, FIRE[4]).px(a, b - 4, NIGHT[0])


def round_lamp(cv: Cv, x: int, y: int, ln: int, r: float) -> None:
    """줄에 매단 둥근 등"""
    cv.rect(x, y, 1, ln, RED[2])
    size = math.ceil(r) + 2

    def draw(c: Cv) -> None:
        u, v = mesh(c.w, c.h)
        d = np.hypot(u - size, v - size)
        lay(c, u * 0, [NIGHT[0]], d <= r + 1)
        lay(c, np.clip(np.floor(3.6 - np.hypot(u - size + 0.8, v - size + 0.8) / r * 2.6), 0, 3), [FOX[2], FIRE[3], FIRE[4], WHITE], d <= r)
        c.rect(round(size - r * 0.5), round(size - r), max(2, round(r)), 1, BLUE[2]).rect(round(size - r * 0.5), round(size + r), max(2, round(r)), 1, BLUE[2])

    within(cv, x - size, round(y + ln + r) - size, size * 2 + 1, size * 2 + 1, draw)


def patrol(cv: Cv) -> None:
    """숲길을 줄지어 도는 순찰대의 등불. 멀수록 작고 촘촘하다"""
    for path, gap in (([(478, 90, 1), (430, 97, 1), (384, 92, 1), (344, 98, 1), (306, 101, 1)], 9), ([(8, 92, 1), (52, 98, 1), (96, 94, 1), (140, 99, 1), (176, 102, 1)], 11)):
        pts = smooth(path, 16)
        run, last = 0.0, pts[0]
        for p in pts[1:]:
            run += math.hypot(p[0] - last[0], p[1] - last[1])
            last = p
            if run >= gap:
                run = 0
                a, b = round(p[0]), round(p[1])
                cv.rect(a - 1, b - 3, 3, 6, NIGHT[0]).px(a - 1, b - 4, NIGHT[0]).px(a + 1, b - 4, NIGHT[0]).rect(a - 1, b - 2, 1, 1, FIRE[3]).px(a + 1, b - 2, FIRE[3])
                cv.dots([(a - 3, b - 1), (a - 4, b), (a - 2, b), (a - 3, b + 1)], FIRE[2]).px(a - 3, b, FIRE[4])


def ground(cv: Cv) -> None:
    """달빛이 얼룩진 푸른 이끼땅. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 98), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 8701, 2) * 3)
    n = fbm(u, v, 24, 5, 8702, 3) - 0.5
    lev = 2.9 + n * (0.6 + side * 1.7) - np.clip(side - 0.66, 0, 1) * 4.4
    lev = clean(np.clip(np.floor(np.where(y < seam + 2, lev - 1, lev)), 0, 2), 3)
    where = y >= seam
    lay(cv, lev, [BLUE[0], BLUE[1], NIGHT[3]], where)
    moss = clean((fbm(u, v, 19, 8, 8703, 3) > 0.43).astype(float), 2) > 0
    lay(cv, x * 0, [BLUE[2]], where & moss & (lev == 2))
    # 빈터 가운데에 고인 은빛. 테두리는 잎 그림자가 물어뜯은 듯 둥근 점으로 흩어진다
    open_ = np.hypot((x - 240) / 176, (y - 176) / 54)
    leafy = fbm(u, v, 15, 5, 8705, 3) - 0.5
    lit = clean((open_ + leafy * 1.5 < 0.80).astype(float), 3) > 0
    lay(cv, x * 0, [NIGHT[4]], where & lit)
    # 빛 속에도 이끼와 잎 그림자가 비친다
    lay(cv, x * 0, [NIGHT[3]], where & lit & (clean((fbm(u, v, 13, 4, 8706, 3) > 0.65).astype(float), 3) > 0))
    # 기둥이 닿은 자리에 고인 달빛
    rag = fbm(u, v, 10, 1.2, 8704, 2) - 0.5
    for a, b, w in BEAMS:
        at = b + (b - a) * 0.10
        d = np.hypot((x - at) / (w * 2.5), (y - 114) / 6.5) + rag * 1.1
        lay(cv, x * 0, [NIGHT[4]], where & (clean((d < 1).astype(float), 2) > 0) & (y > seam + 1))
        lay(cv, x * 0, [STEEL[3]], where & (clean((d < 0.5).astype(float), 2) > 0) & (y > seam + 1))
    g = rng(8710)
    # 가장자리의 잎 사이 달빛 얼룩. 둥근 점 서넛이 모인다
    spots = Cv(BW, BH)
    for _ in range(34):
        px, py = int(g.integers(4, BW - 16)), int(g.integers(124, BH - 8))
        if 78 < px < 392:
            continue
        s = (py - 60) / 60
        for _ in range(5):
            q = s * g.uniform(2.0, 4.2)
            spots.oval(px + int(g.integers(-7, 8) * s * 0.7), py + int(g.integers(-2, 3) * s * 0.8), max(2, round(q * 1.8)), max(2, round(q * 0.8)), INK)
    moonlight(cv, alpha(spots))
    # 풀과 삭은 잎. 물결로 보이지 않게 풀은 세워 그린다
    for k in range(430):
        px, py = int(g.integers(2, BW - 8)), int(g.integers(112, BH - 5))
        mid = 70 < px < 410
        if mid and g.random() < 0.62:
            continue
        if k % 5 == 0:
            cv.rect(px, py, 2 + (py > 170), 1, HAIR[2] if mid else HAIR[3]).px(px + 1, py + 1, HAIR[1] if not mid else NIGHT[2])
            continue
        tip, root = (BLUE[3], NIGHT[2]) if mid else (BLUE[4] if k % 3 == 0 else BLUE[3], BLUE[1])
        tall = 2 + (py > 150) + (py > 200)
        for i, lean in enumerate((-1, 0, 1)[: 2 + k % 2]):
            for j in range(tall - (i != 1)):
                cv.px(px + i + (lean if j > 1 else 0), py - j, root if j == 0 else tip if j == tall - 1 - (i != 1) else BLUE[2])


def undergrowth(cv: Cv) -> None:
    """빈터 가장자리의 덤불. 가운데의 망루 앞은 틔운다"""
    g = rng(8720)
    for y0, ramp in ((SEAM - 3, [NIGHT[0], BLUE[0], BLUE[0], BLUE[1], NIGHT[3]]), (SEAM + 2, LEAVES)):
        blobs = []
        for a in range(-6, BW + 10, 8):
            s = g.uniform(4, 8) * np.clip((abs(a - TOWER) - 58) / 60, 0, 1)
            if s > 2:
                blobs.append((a + g.uniform(-3, 3), y0 + g.uniform(-2, 2), s * 1.4, s * 0.8, g.uniform(-0.1, 0.1)))
        within(cv, 0, 80, BW, 40, lambda c: foliage(c, [(a, b - 80, *q) for a, b, *q in blobs], ramp, 8721 + y0, flat=0.7))


def giant(cv: Cv, cx: float, foot: float, r: float, lean: float, seed: int, ramp: list[str]) -> None:
    """가까운 고목 한 그루. 뿌리가 땅을 움켜쥔다"""
    one = Cv(BW, BH)
    for k, (a, b) in enumerate(((-1.0, 0.0), (1.0, -0.1))):
        wood(one, [(cx + a * r * 0.5, foot - r * 1.7, r * 0.6), (cx + a * r * 1.3, foot - r * 0.35, r * 0.46), (cx + a * r * 2.6, foot + b * r, r * 0.12)], ramp, seed + k, 1.1, 0.45, mramp=MOSS)
    wood(one, [(cx + lean, -6, r * 0.9), (cx + lean * 0.4, foot * 0.5, r * 0.94), (cx, foot - r * 1.4, r * 1.06), (cx, foot - r * 0.6, r * 1.2)], ramp, seed + 5, 1.25, 0.3, mramp=MOSS)
    for k, (a, b, q) in enumerate(((-0.62, 0.26, 0.44), (0.66, 0.30, 0.42), (0.02, 0.5, 0.48))):
        wood(one, [(cx + a * r * 0.5, foot - r * 2.3, r * 0.05), (cx + a * r * 0.72, foot - r * 1.4, r * 0.24), (cx + a * r, foot - r * 0.5, r * q), (cx + a * r * 1.8 + r * 0.1, foot + b * r, r * 0.16)], ramp, seed + 8 + k, 1.1, 0.5, mramp=MOSS)
    over(cv, one, NIGHT[0], True)


def den(cv: Cv, cx: float, cy: float, rx: float, ry: float, r: float, look: float = 0.0, lid: float = 0.0) -> None:
    """나무 구멍과 그 속의 눈"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    lay(cv, ((x - cx) + (y - cy) * 1.3 > 1).astype(float), [NIGHT[1], IVORY[1]], d <= 1.2)
    lay(cv, x * 0, [INK], d <= 1)
    eyes(cv, cx, cy, r, look=look, lid=lid)


def boughs(cv: Cv) -> None:
    """양옆에서 뻗은 가지와 거기 앉은 크고 작은 눈"""
    for k, pts in enumerate(([(36, 52, 6), (66, 42, 4.6), (96, 44, 3.4), (124, 38, 2.2), (146, 40, 1)], [(70, 42, 3), (84, 28, 2.2), (104, 22, 1.2)], [(30, 78, 5), (54, 74, 3.6), (76, 78, 2.4), (94, 74, 1)],
                             [(446, 44, 6), (418, 34, 4.6), (386, 38, 3.2), (356, 32, 2), (340, 34, 1)], [(450, 72, 5), (424, 66, 3.8), (402, 70, 2.4), (384, 66, 1)], [(400, 36, 2.4), (388, 24, 1.6), (372, 20, 0.9)])):
        wood(cv, pts, OLD[:5], 8740 + k, 1.0, 0.55, mramp=MOSS, edge=NIGHT[0])
    # (자리, 키, 눈의 크기, 쏠림, 눈꺼풀)
    x, y = mesh(BW, BH)
    for a, b, s, r, look, lid in ((66, 40, 21, 2.6, 1, 0), (87, 41, 13, 1.8, 0, 0), (128, 37, 17, 1.9, 1, 0), (142, 39, 9, 1.2, 1, 0), (62, 71, 15, 1.9, 0, 0.3), (82, 74, 9, 1.2, 1, 0),
                                  (420, 33, 14, 1.9, -1, 0), (403, 35, 10, 1.2, 0, 0), (356, 31, 18, 2.4, -1, 0), (342, 33, 9, 1.2, -1, 0), (424, 64, 17, 2.4, -1, 0), (405, 67, 10, 1.2, 0, 0)):
        one = Cv(BW, BH)
        owl_shape(one, a, b, s, NIGHT[0], NIGHT[2])
        over(cv, one, NIGHT[3], True)
        # 빈터를 보는 쪽 어깨에만 달빛이 앉는다
        lay(cv, x * 0, [STEEL[3] if s > 14 else NIGHT[4]], rim(alpha(one)) & ((x - a) * (TOWER - a) > 0) & (y < b - s * 0.3))
        eyes(cv, a, round(b - s * 0.70), r, 3 if 2.3 <= r else 2.5 if r > 1.6 else 1.6, look, lid)


def canopy(cv: Cv) -> None:
    """머리 위의 남빛 잎 지붕. 가운데는 하늘을 틔우고 맨 위는 한 빛깔로 끝낸다"""
    g = rng(8760)
    for y0, deep, ramp in ((3, 18, [NIGHT[0], NIGHT[0], BLUE[0], BLUE[0], BLUE[1]]), (0, 11, [NIGHT[0], BLUE[0], BLUE[0], BLUE[1], BLUE[2]])):
        blobs = []
        for a in range(-8, BW + 14, 11):
            out = np.clip((abs(a - TOWER) - 92) / 150, 0, 1)
            if out <= 0:
                continue
            for j in range(1 + int(out * 2)):
                s = g.uniform(8, 13)
                blobs.append((a + g.uniform(-5, 5), y0 - 5 + out * deep * (1 - j * 0.45) + g.uniform(-3, 3), s * 1.2, s * 0.75, g.uniform(-0.14, 0.06)))
        blobs.sort(key=lambda b: b[1])
        within(cv, 0, 0, BW, 60, lambda c: foliage(c, blobs, ramp, 8761 + deep, ragged=0.42, cell=(2.4, 2.0), rough=0.55))
    # 달 쪽 아랫단에 늘어진 잔가지. 잎이 낱낱이 보여야 지붕이 검은 판으로 보이지 않는다
    for a in range(4, BW - 4, 9):
        out = np.clip((abs(a - TOWER) - 100) / 140, 0, 1)
        if out <= 0:
            continue
        way = 1 if a < TOWER else -1
        b = round(3 + out * 13 + g.uniform(-3, 3))
        # 위는 넓고 아래로 갈수록 좁은 송이
        for i, (p, q) in enumerate(((-5, -2), (4, -3), (0, -3), (-3, 0), (2, 0), (-1, 3), (1, 5))[: int(g.integers(5, 8))]):
            leaf(cv, a + way * (p + q // 2) + int(g.integers(-1, 2)), b + q, i + a, (NIGHT[0], BLUE[0], BLUE[1]) if i < 3 else (BLUE[0], BLUE[1], BLUE[2]) if i < 5 else (BLUE[0], BLUE[2], BLUE[3]))
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [NIGHT[0]], y < 2 + np.round(fbm(x, y * 0, 4, 9, 8765, 2) * 5 * np.clip(np.abs(x - TOWER) / 40 - 0.4, 0, 1)))


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    far_woods(cv)
    beams(cv)
    ground(cv)
    patrol(cv)
    undergrowth(cv)
    tower(cv)
    giant(cv, 108, 109, 6.4, 5, 8770, OLD[:5])
    giant(cv, 376, 108, 6.0, -5, 8780, OLD[:5])
    giant(cv, 27, 142, 17, -6, 8790, OLD)
    giant(cv, 455, 138, 16, 6, 8800, OLD)
    boughs(cv)
    den(cv, 25, 94, 9, 8.4, 3.4, 1)
    den(cv, 457, 98, 8, 7.4, 2.8, -1, 0.3)
    den(cv, 25, 34, 5.6, 5, 1.9, 0.5)
    canopy(cv)
    round_lamp(cv, 97, 47, 9, 5)
    round_lamp(cv, 388, 41, 11, 5)
    # 앞쪽 귀퉁이
    for one, px, py in ((lantern(1), 43, 112), (gong(), 2, 152), (hollow(), 440, 146), (log(), 6, 200), (pool(), 424, 206)):
        cv.oval(px, py + one.h - 4, one.w, 6, BLUE[0])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def mob(k: int, col: int = 0) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 개미 둑의 몹을 세운다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
    return cell(name, col, k % (Image.open(OUT / name).height // 48), 48, 48)


def lord(col: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 아직 그려지지 않았으면 수리 어미를 세운다"""
    name = "boss_eagleowl" if (SHEETS / "boss_eagleowl.json").exists() else "boss_eagle"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(8900)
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
        ("seat", 11, 3), ("lantern0", 5, 2), ("lantern1", 15, 5), ("lantern0", 3, 7), ("log", 5, 4), ("hollow", 15, 8), ("gong", 4, 5), ("pool", 7, 3), ("perch", 16, 6),
        ("log", 12, 9), ("perch", 13, 10), ("pool", 5, 9), ("hollow", 3, 8), ("lantern1", 11, 10), ("gong", 7, 10))]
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
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((262, 150), (254, 196), (268, 230)))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"perch": (38, 54), "lantern0": (28, 46), "lantern1": (28, 46), "log": (44, 42), "hollow": (44, 56), "pool": (52, 34), "gong": (50, 52), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(8950)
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
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=NIGHT[3])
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
