"""긴 대청마루(문제 내는 뱀 할머니의 끝없는 집)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_longporch.py [미리보기 폴더]
- 출력: public/assets/의 tiles_longporch·props_longporch(png)와 bg_longporch.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_granary import cut, turned
from place_oldhouse import gather, wide
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, HORIZON, T, alpha, check, chest as coffer, clean, clipped, fbm, flat_top, gate, ground_uv, ink, lay, mesh, paste_in, rng,
                   tube)

ID = "longporch"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, ROSE, FOXF, LEAF, GRASS = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["rose"], PAL["foxfire"], PAL["leaf"], PAL["grass"]
PURPLE, GLOW, WHITE = PAL["purple"], PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서. 오래 닦아 붉은 기가 도는 기둥과 문틀
WOOD = [HAIR[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
# 볕을 등진 한지
MILK = [ROCK[5], IVORY[2], IVORY[3], WHITE]
BRASSY = [LACQ[1], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
# 벗어 놓은 허물. 비쳐 보이는 연보라
SLOUGH = [PURPLE[2], PURPLE[3], IVORY[2], PURPLE[4], IVORY[3], WHITE]
SILKS = {
    "purple": (PURPLE[4], PURPLE[3], PURPLE[2], PURPLE[1]),
    "rose": (ROSE[2], ROSE[1], ROSE[0], RED[0]),
    "teal": (TEAL[3], TEAL[2], TEAL[1], TEAL[0]),
    "gold": (FIRE[4], BRASS[3], BRASS[2], BRASS[1]),
    "blue": (BLUE[4], BLUE[3], BLUE[2], BLUE[1]),
    "cream": (WHITE, IVORY[3], IVORY[2], IVORY[1]),
}


# ---------------------------------------------------------------- 타일

# 공용 색에는 꿀빛이 없어 누런 나무색에 밝기가 같은 붉은 결과 호박빛 윤기를 섞어 낸다
BOARD, GRAIN, SEAM, SHEEN = DIRT[3], SKIN[1], DIRT[2], LACQ[4]
# 널의 아래 끝. 너비가 저마다 달라 24px마다 되풀이되는 티가 덜 난다
ROWS = [(0, 6), (7, 14), (15, 23)]


def floor(var: int, plain: bool = False) -> Cv:
    """길든 우물마루. 이음매는 군데군데 닳아 끊기고, 널의 맞닿은 자리와 윤기는 타일 안에서 끝난다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BOARD)
    r = rng(14010, var)
    for a, b in ROWS:
        # 결. 긴 줄 여럿과 볕에 익은 짧은 한 줄
        for k in range(6):
            j, i, ln = int(r.integers(a, b)), int(r.integers(-6, 21)), int(r.integers(6, 14))
            cv.rect(i, j, ln if k < 5 else ln // 2, 1, GRAIN if k < 5 else SHEEN)
        cv.rect(0, b, T, 1, SEAM)
        for _ in range(int(r.integers(1, 3))):
            cv.rect(int(r.integers(0, 20)), b, int(r.integers(2, 5)), 1, BOARD)
    if not plain and var in (1, 4):
        a, b = ROWS[(0, 0, 0, 0, 2)[var]]
        i = (0, 15, 0, 0, 7)[var]
        cv.rect(i, a, 1, b - a, SEAM).px(i - 2, a + 2, SEAM).px(i + 2, a + 2, SEAM)
    if not plain and var == 3:
        cv.rect(8, 10, 5, 1, DIRT[4])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        # 문살 그림자가 비친 볕. 살 그림자가 바닥만큼 어두우면 조각조각 나뉘어 돌바닥으로 보인다
        for j in range(18):
            x0 = 1 + j // 3
            for i in range(16):
                dim = i in (4, 8, 12) or j in (8, 9) or 3 + j in (6, 14)
                cv.px(x0 + i, 3 + j, DIRT[4] if dim else FOX[3] if i + j < 17 else DIRT[5])
        return cv
    key = {"k": INK, "y": BRASS[3], "g": BRASS[2], "o": BRASS[1], "d": BRASS[0], "w": SKIN[3], "s": SKIN[1], "S": SKIN[0], "l": LACQ[0], "h": SKIN[2]}
    # 엽전 하나와 호두 반쪽, 부스러기
    cv.grid(2, 4, [
        "..kkkk..",
        ".kyyygk.",
        "kyykkggk",
        "kyk..kgk",
        "kgk..kok",
        "kggkkook",
        ".kgoodk.",
        "..kkkk..",
    ], key)
    cv.grid(12, 11, [
        "...kkkk...",
        ".kkhhhskk.",
        "khswwlwwsk",
        "khwswlswsk",
        "ksswwlwsSk",
        ".kSssssSk.",
        "..kkkkkk..",
    ], key)
    cv.grid(6, 17, ["kk.", "khk", ".kk"], key).grid(15, 4, [".kk", "ksk", "kk."], key)
    return cv


# 남색으로 칠하면 밤바다로 보여 잿빛 기와색을 쓴다
TILE_TOP = [NIGHT[1], STEEL[0], STEEL[1]]


def wall_top(var: int) -> Cv:
    """기와지붕. 고랑을 곧게 그으면 울타리로 보여, 겹친 암키와의 둥근 끝만 비늘처럼 엇갈려 놓고 군데군데 끊는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, TILE_TOP[1])
    r = rng(14100, var)
    for row in range(4):
        for c in range(-1, 3):
            x0, y0 = c * 8 + (row % 2) * 4, row * 6
            q = r.random()
            # 옆은 곧고 아래가 둥근 기와 한 장. 옆까지 비스듬하면 그물로, 옆이 없으면 물결로 보인다
            edge = [(0, 0), (0, 1), (0, 2), (0, 3), (1, 4), (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (7, 4)]
            for k, (i, j) in enumerate(edge):
                if not (q < 0.22 and k < 3 or 0.22 <= q < 0.4 and k > 7):
                    cv.px((x0 + i) % T, (y0 + j) % T, TILE_TOP[0])
            if q > 0.6:
                cv.rect((x0 + 2) % T, (y0 + 4) % T, 3 if q > 0.8 else 2, 1, TILE_TOP[2])
    return cv


RAIL, SILL = 21, 42


def lattice(cv: Cv, x: int, y: int, w: int, h: int, cols: list[int], rows: list[int], c: str) -> None:
    for i in cols:
        cv.rect(x + i, y, 1, h, c)
    for j in rows:
        cv.rect(x, y + j, w, 1, c)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸. 처마, 문중방, 문지방의 높이가 모든 변종에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    cv.rect(0, 0, T, h, WOOD[3])
    n = fbm(x, y, 5, 5, 14200 + var, 2) - 0.5
    pane = (x >= 2) & (x < 22) & (y >= 6) & (y < RAIL)
    if var == 0:
        # 띠살문. 볕이 왼쪽 위에서 밝다
        lay(cv, clean(np.clip(np.floor(3.2 - (x + y - 8) / 26 + n), 2, 3)), MILK, pane)
        lattice(cv, 2, 6, 20, 15, [3, 7, 12, 16], [2, 4, 10, 12], SKIN[1])
    elif var == 1:
        # 회벽의 둥근 달창. 창호지 뒤로 긴 몸이 지나간다
        lay(cv, clean(np.clip(np.floor(1.6 + n * 1.6), 0, 2)), [PAPER[1], PAPER[2], PAPER[3]], pane)
        d = np.hypot(x - 11.5, y - 13)
        lay(cv, x * 0, [WOOD[1]], (d < 8.2) & pane)
        lay(cv, x * 0, [WOOD[4]], (d < 7.6) & pane)
        disc = d < 6.4
        lay(cv, (x + y < 22) + 0.0, [IVORY[3], WHITE], disc)
        # 가는 살이 있어야 달이나 구슬이 아니라 창으로 보인다. 살이 짙으면 그림자와 엉킨다
        lay(cv, x * 0, [IVORY[2]], disc & ((x == 8) | (x == 15) | (y == 10) | (y == 16)))
        # 굵은 물결 하나는 태극으로 보인다. 머리를 왼쪽에 두고 가는 몸을 한 번 접는다
        cv.grid(5, 9, ["..qqq........", ".qwqqq..qqq..", "qqqqqqqqqqqq.", ".qqqqqqqq.qqq", "r.........qqq", "...ppp...qqq.", ".qqqqqqqqqqq.", "qqqqqqqqqqq..", "pp...qqqq...."], {"p": PURPLE[3], "q": PURPLE[2], "w": WHITE, "r": RED[2]})
        lay(cv, x * 0, [WOOD[4]], (d < 7.6) & (d >= 6.4) & pane)
    else:
        # 세 폭 병풍. 해와 물결, 매화, 달과 산
        for k, a in enumerate((2, 9, 16)):
            w = 7 if k < 2 else 6
            lit = k != 1
            cv.rect(a, 6, w, 15, PURPLE[2] if lit else PURPLE[1]).rect(a + 1, 7, w - 2, 12, IVORY[3] if lit else IVORY[2]).rect(a, 6, w, 1, PURPLE[3] if lit else PURPLE[2])
            cv.rect(a + w - 1, 6, 1, 15, PURPLE[0])
        # 해는 네 칸이라야 둥글다. 세 칸이면 붉은 십자로 보인다
        cv.rect(3, 7, 5, 8, PAPER[3]).rect(4, 8, 2, 4, RED[2]).rect(3, 9, 4, 2, RED[2]).rect(4, 8, 1, 2, RED[3]).rect(3, 15, 5, 1, BLUE[4]).rect(3, 16, 5, 1, BLUE[3]).rect(3, 17, 5, 2, BLUE[2]).px(5, 14, BLUE[4])
        cv.line([(12, 18), (11, 14), (13, 11), (13, 8)], SKIN[0]).dots([(10, 10), (11, 9), (14, 9), (12, 13), (14, 13), (10, 14)], RED[2]).dots([(11, 10), (13, 14)], ROSE[1])
        cv.rect(18, 8, 2, 2, BRASS[3]).poly([(17, 18), (18, 14), (20, 18)], TEAL[2]).rect(17, 17, 4, 2, TEAL[1])
    # 아래 칸
    low = (x >= 2) & (x < 22) & (y >= RAIL + 3) & (y < SILL)
    if var == 0:
        lay(cv, clean(np.clip(np.floor(2.3 - (y - 24) / 12 + n), 1, 2)), MILK, low & (y < 33))
        lattice(cv, 2, 24, 20, 9, [3, 7, 12, 16], [3, 5], SKIN[1])
        cv.rect(2, 33, 20, 9, WOOD[2]).rect(3, 34, 18, 7, WOOD[3]).rect(3, 34, 18, 1, WOOD[1]).rect(5, 36, 14, 3, WOOD[2]).rect(5, 38, 14, 1, WOOD[4]).rect(2, 33, 20, 1, WOOD[4])
    elif var == 1:
        # 머름. 널 두 장에 안상을 팠다
        for a in (2, 12):
            cv.rect(a, 24, 10, 18, WOOD[1]).rect(a, 25, 9, 16, WOOD[3]).rect(a, 25, 9, 1, WOOD[4]).rect(a, 25, 1, 16, WOOD[4])
            cv.grid(a + 1, 29, ["...l...", ".lldll.", "ldddddl", "ldDDDdl", ".lllll."], {"l": WOOD[1], "d": WOOD[2], "D": WOOD[2]}).rect(a + 1, 38, 7, 1, WOOD[2])
    else:
        # 자개를 박은 낮은 문갑
        cv.rect(2, 25, 20, 16, HAIR[0]).rect(2, 25, 20, 1, HAIR[2]).rect(2, 40, 20, 1, INK)
        for a in (3, 13):
            cv.rect(a, 27, 8, 12, INK).rect(a, 27, 8, 1, HAIR[1])
        cv.grid(4, 29, ["..c...", ".cwd..", "..d.b.", ".b..bc", ".bb.cw", "..bb.d", "...b.."], {"b": TEAL[1], "c": FOXF[2], "d": PURPLE[3], "w": WHITE})
        cv.grid(14, 29, ["....d.", "...cwc", "b...d.", ".b.b..", "cb.b..", "wcbb..", ".d.b.."], {"b": TEAL[1], "c": FOXF[2], "d": PURPLE[3], "w": WHITE})
        cv.rect(11, 31, 2, 3, BRASS[2]).px(11, 31, BRASS[3])
    # 문설주
    for a, c in ((0, WOOD[5]), (1, WOOD[3]), (22, WOOD[3]), (23, WOOD[1])):
        cv.rect(a, 5, 1, h - 5, c)
    # 기와 끝의 막새와 처마 그늘
    for a in range(0, T, 8):
        cv.grid(a, 0, [".22.2222", "2332.222", "2ss2.111", ".22.1..1"], {"1": STEEL[0], "2": STEEL[1], "3": STEEL[2], "s": STEEL[3], ".": HAIR[0]})
    for j, c in ((4, INK), (5, WOOD[1])):
        cv.rect(0, j, T, 1, c)
    for j, c in enumerate((WOOD[5], WOOD[4], WOOD[2])):
        cv.rect(0, RAIL + j, T, 1, c)
    for j, c in enumerate((WOOD[5], WOOD[4], WOOD[4], WOOD[3], WOOD[2], INK)):
        cv.rect(0, SILL + j, T, 1, c)
    r = rng(14240, var)
    for j, c in ((RAIL + 1, WOOD[3]), (SILL + 1, WOOD[3]), (SILL + 2, WOOD[3]), (SILL + 3, WOOD[4])):
        cv.rect(int(r.integers(1, 12)), j, int(r.integers(4, 10)), 1, c)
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

def brazier(k: int) -> Cv:
    """놋쇠 화로. 재 위의 숯이 붉고 밤 두 톨을 굽는다. 장마다 불꽃과 숯의 밝기가 다르다"""
    w, h = 34, 38
    cv = Cv(w, h)
    # 짐승 발 모양 다리 셋
    for a, s in ((7, -1), (26, 1), (16.5, 0)):
        one = Cv(w, h)
        a0 = 36 if s == 0 else 35
        one.poly([(a - 3, 25), (a + 3, 25), (a + 2 + s, 31), (a + 3 + s, a0), (a - 3 + s, a0), (a - 2 + s, 31)], BRASS[1])
        one.line([(a - 2, 25), (a - 1 + s, 31), (a - 2 + s, a0)], BRASS[3]).line([(a + 3, 25), (a + 2 + s, 31), (a + 3 + s, a0)], BRASS[0]).rect(round(a - 3 + s), a0, 7, 1, BRASS[2])
        over(cv, one)
    # 몸통
    one = Cv(w, h)
    body = [(17, 14.5), (19, 13), (22, 13.5), (25, 12.5), (28, 9), (30, 5)]
    turned(one, 16.5, body, BRASSY, 14301, 0.3, 0.35, gloss=0.9)
    one.rect(4, 19, 25, 1, BRASS[0])
    # 몸에 새긴 뱀 무늬
    one.dots([(8, 24), (9, 23), (10, 22), (11, 23), (12, 24), (13, 25), (14, 25), (15, 24), (16, 23), (17, 22), (18, 23), (19, 24), (20, 24), (21, 23), (22, 22), (23, 23)], LACQ[1])
    one.dots([(9, 24), (12, 25), (16, 24), (19, 25), (22, 23)], FIRE[4])
    over(cv, one)
    # 양쪽 고리
    for a in (0, 29):
        one = Cv(w, h)
        one.oval(a, 21, 5, 7, BRASS[2]).oval(a + 1, 22, 3, 5, INK).rect(a + 1, 20, 3, 2, BRASS[3])
        over(cv, one)
    # 넓은 전과 속의 재
    one = Cv(w, h)
    one.oval(1, 11, 31, 10, BRASS[1]).oval(1, 10, 31, 10, BRASS[2]).oval(1, 10, 29, 9, BRASS[3]).oval(4, 12, 25, 6, LACQ[0]).oval(5, 12, 23, 5, IVORY[0]).oval(6, 12, 17, 3, IVORY[1])
    over(cv, one)
    # 숯
    hot = [(FIRE[1], FIRE[2], FIRE[3]), (FIRE[2], FIRE[3], FIRE[4])]
    for i, (a, b) in enumerate(((9, 13), (13, 11), (18, 11), (21, 13), (15, 14))):
        c = hot[(i + k) % 2]
        cv.rect(a, b, 5, 3, INK).rect(a, b, 4, 2, c[0]).rect(a, b, 3, 1, c[1]).px(a + 1, b, c[2])
    rows = [["....r.....", "...ro.....", "...ooo..r.", "r..oyo.ro.", "ro.oyyooo.", ".oooyyyoo.", ".oyyywyyo.", "..oywwyo.."],
            [".....r....", ".....oo...", ".r..oyo...", ".oo.oyyo..", "..oooyyo.r", ".ooyyyyooo", ".oyyywyyo.", "..oywwyo.."]][k]
    cv.grid(12, 5, rows, {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    cv.dots([[(10, 7), (23, 5)], [(11, 4), (22, 8)]][k], FIRE[3])
    # 군밤 둘과 부젓가락
    for a in (7, 23):
        one = Cv(w, h)
        one.grid(a, 14, [".ss.", "shsS", "iiii"], {"s": SKIN[0], "h": SKIN[2], "S": LACQ[1], "i": PAPER[2]})
        over(cv, one)
    one = Cv(w, h)
    one.line([(25, 13), (29, 1)], STEEL[2]).line([(27, 14), (32, 3)], STEEL[1]).px(29, 1, STEEL[4]).px(32, 3, STEEL[3])
    over(cv, one)
    return ink(cv)


def chest() -> Cv:
    """자개 문갑. 검은 옻칠에 학과 매화가 오색으로 빛난다. 위에 매화를 꽂은 청자와 책"""
    w, h = 46, 44
    cv = Cv(w, h)
    # 매화 가지
    one = Cv(w, h)
    one.line([(12, 16), (13, 11), (17, 7), (22, 5), (26, 2)], SKIN[0]).line([(13, 11), (8, 7), (7, 3)], SKIN[0]).line([(12, 16), (12, 11), (16, 7)], LACQ[0]).line([(17, 7), (18, 3)], SKIN[0])
    for a, b in ((7, 2), (5, 6), (10, 7), (17, 2), (21, 6), (25, 1), (14, 9)):
        one.dots([(a, b - 1), (a - 1, b), (a + 1, b), (a, b + 1)], ROSE[2]).px(a, b, WHITE).px(a + 1, b + 1, ROSE[1])
    over(cv, one)
    # 청자
    one = Cv(w, h)
    turned(one, 12, [(12, 2), (13, 2.4), (14, 1.8), (16, 4.6), (18, 5), (20, 4), (22, 3), (23, 3)], TEAL, 14320, 0.6, 0.2, gloss=0.8)
    one.dots([(12, 17), (13, 18), (11, 18)], WHITE)
    over(cv, one)
    # 책 두 권
    one = Cv(w, h)
    one.rect(24, 19, 16, 4, BLUE[2]).rect(24, 19, 16, 1, BLUE[3]).rect(25, 20, 14, 2, IVORY[3]).rect(25, 21, 14, 1, IVORY[2]).rect(24, 22, 16, 1, BLUE[1])
    one.rect(26, 15, 15, 4, ROSE[1]).rect(26, 15, 15, 1, ROSE[2]).rect(27, 16, 13, 2, IVORY[3]).rect(27, 17, 13, 1, IVORY[2]).rect(26, 18, 15, 1, ROSE[0])
    over(cv, one)
    # 상판과 몸통
    one = Cv(w, h)
    one.poly([(3, 21), (42, 21), (44, 24), (1, 24)], HAIR[2]).rect(1, 24, 44, 2, HAIR[1]).rect(1, 24, 44, 1, HAIR[3]).rect(3, 26, 40, 14, HAIR[0]).rect(3, 26, 1, 14, HAIR[2])
    one.poly([(3, 40), (9, 40), (6, 43), (3, 43)], HAIR[1]).poly([(37, 40), (42, 40), (42, 43), (40, 43)], HAIR[0]).rect(9, 40, 28, 1, HAIR[1])
    over(cv, one)
    cv.rect(5, 21, 8, 1, IVORY[1]).rect(30, 23, 8, 1, HAIR[3])
    pearl = {"a": TEAL[1], "b": TEAL[2], "c": FOXF[2], "d": FOXF[3], "w": WHITE, "p": PURPLE[3], "q": PURPLE[4], "r": RED[2], "k": HAIR[2]}
    for a in (5, 18, 31):
        cv.rect(a, 27, 11, 12, INK).rect(a, 27, 11, 1, FOXF[1]).rect(a, 38, 11, 1, TEAL[1]).rect(a, 27, 1, 12, TEAL[2]).rect(a + 10, 27, 1, 12, TEAL[1])
    cv.grid(6, 28, ["...cd....", "..cwwd.p.", "...dp.pqp", "a......p.", ".a...a...", "..a.a..cd", "...aa.cwd", "...a...p.", "..aa.....", "..a......"], pearl)
    # 날아오르는 학
    cv.grid(19, 28, ["......dd.", ".r..ddwc.", "wwdwwwc..", "...dwwwd.", "....cwwwd", ".....dcwp", "......p.a", ".bb....a.", "bccb.bb..", ".....ccb."], pearl)
    cv.grid(32, 28, [".p....cd.", "pqp..cwwd", ".p.a..dp.", "...a.a...", "cd..aa...", "wwc.a....", "dp.aa..p.", "...a..pqp", "...a...p.", "...aa...."], pearl)
    # 놋 장식
    for a in (16, 29):
        cv.rect(a, 31, 2, 4, BRASS[2]).px(a, 31, BRASS[3]).px(a + 1, 34, BRASS[0])
    for a, b in ((1, 24), (42, 24), (3, 37), (40, 37)):
        cv.rect(a, b, 3, 3, BRASS[1]).rect(a, b, 3, 1, BRASS[3])
    return ink(cv)


def yakgwa(cv: Cv, x: int, y: int) -> None:
    """꽃 모양 약과. 꿀이 번들거린다"""
    one = Cv(cv.w, cv.h)
    one.grid(x, y, ["..hh.hh...", ".hyyhyyoo.", "hyyodoyyoo", "hyodhdoyos", ".yyodoyos.", ".syyoyoss.", "..ssSss..."],
             {"h": FOX[3], "y": FOX[2], "o": FOX[1], "d": FOX[0], "s": FOX[0], "S": LACQ[1]})
    over(cv, one)


def tray() -> Cv:
    """소반에 쌓은 약과와 식혜 한 사발"""
    w, h = 40, 32
    cv = Cv(w, h)
    # 호랑이 다리와 가로대
    for a, s in ((9, -1), (30, 1)):
        one = Cv(w, h)
        one.line([(a, 20), (a + s * 2, 25), (a, 29)], WOOD[3], 3).line([(a - 1, 20), (a - 1 + s * 2, 25), (a - 1, 29)], WOOD[5]).rect(a - 2 + s, 29, 5, 2, WOOD[2])
        over(cv, one)
    one = Cv(w, h)
    one.poly([(11, 20), (28, 20), (26, 23), (13, 23)], WOOD[2]).line([(13, 23), (26, 23)], WOOD[4])
    over(cv, one)
    # 열두모판. 전이 도톰하다
    one = Cv(w, h)
    one.poly([(1, 15), (6, 11), (33, 11), (38, 15), (38, 17), (33, 21), (6, 21), (1, 17)], WOOD[2])
    one.poly([(1, 15), (6, 11), (33, 11), (38, 15), (33, 19), (6, 19)], WOOD[5]).poly([(4, 15), (8, 12), (31, 12), (35, 15), (31, 18), (8, 18)], WOOD[4])
    one.line([(6, 20), (33, 20)], WOOD[3]).line([(10, 17), (18, 17)], WOOD[5])
    over(cv, one)
    # 접시에 쌓은 약과
    one = Cv(w, h)
    one.oval(4, 12, 17, 6, IVORY[2]).oval(4, 12, 16, 5, WHITE).rect(8, 17, 9, 1, IVORY[1])
    over(cv, one)
    yakgwa(cv, 3, 8)
    yakgwa(cv, 12, 8)
    yakgwa(cv, 7, 2)
    # 식혜. 밥알과 잣이 떴다
    one = Cv(w, h)
    turned(one, 28.5, [(8, 8), (10, 7.6), (13, 6), (15, 4), (17, 4)], [IVORY[1], IVORY[2], IVORY[3], WHITE], 14340, 0.6, 0.1)
    one.oval(20, 5, 17, 7, IVORY[2]).oval(20, 5, 16, 6, WHITE).oval(22, 6, 13, 5, PAPER[2]).oval(23, 6, 10, 3, PAPER[3])
    one.dots([(25, 7), (26, 7), (29, 8), (30, 8), (32, 7), (27, 9)], WHITE).rect(28, 6, 2, 1, FOX[1]).px(31, 9, FOX[1]).dots([(23, 13), (25, 14), (27, 14), (29, 14), (31, 14), (33, 13)], BLUE[3])
    over(cv, one)
    return ink(cv)


def pad(cv: Cv, x0: int, y0: int, w: int, h: int, silk: str, seed: int, motif: int = 0) -> None:
    """옆에서 본 비단 방석 한 장. 솜이 볼록하고 가운데가 눌렸으며 테두리에 금실을 둘렀다"""
    c = SILKS[silk]
    x, y = mesh(cv.w, cv.h)
    u = (x - x0) / (w - 1)
    q = np.abs(2 * u - 1)
    dip = np.sin(np.clip(u, 0, 1) * math.pi) * 1.0
    v = (y - y0 - dip) / (h - 1 - dip)
    m = (u >= 0) & (u <= 1) & (np.abs(2 * v - 1) <= 1.05 * np.sqrt(np.clip(1 - q**7, 0, 1)))
    one = Cv(cv.w, cv.h)
    lay(one, np.clip(np.floor(4.2 - v * 3.7 - u * 0.8 + np.sin(x / 2.7 + seed) * 0.35), 0, 3), [c[3], c[2], c[1], c[0]], m)
    gold = m & (np.abs(y - round(y0 + h * 0.56)) < 0.6)
    lay(one, (u > 0.65) + 0.0, [BRASS[3], BRASS[2]] if silk != "gold" else [RED[2], RED[1]], gold)
    # 앞면의 무늬 하나
    mx, my = round(x0 + w * 0.5) - 2, y0 + 1
    if motif:
        one.grid(mx, my, [".w.w.", "wwyww", ".w.w."], {"w": IVORY[3], "y": BRASS[3]})
    over(cv, cut(one, ~m))


def cushions() -> Cv:
    """쌓아 둔 비단 방석. 빛깔이 저마다 달라 삐뚤빼뚤하고 맨 위의 것은 귀에 술이 달렸다"""
    w, h = 36, 40
    cv = Cv(w, h)
    for k, (dx, y0, silk, m) in enumerate(((1, 31, "blue", 0), (3, 25, "rose", 1), (1, 19, "teal", 0), (4, 13, "gold", 0))):
        pad(cv, dx, y0, 30, 8, silk, k, m)
    # 맨 위 방석은 윗면이 보인다
    one = Cv(w, h)
    one.poly([(2, 10), (7, 2), (29, 2), (33, 10), (30, 14), (5, 14)], PURPLE[1])
    one.poly([(3, 10), (7, 2), (29, 2), (32, 10), (29, 12), (6, 12)], PURPLE[2]).poly([(5, 10), (9, 3), (27, 3), (30, 10)], PURPLE[3]).line([(7, 2), (28, 2)], PURPLE[4]).line([(3, 9), (7, 2)], PURPLE[4])
    one.line([(4, 12), (30, 12)], BRASS[2]).line([(4, 12), (16, 12)], BRASS[3])
    one.grid(13, 4, ["...ww....", ".wwyyww..", "wwyrryww.", ".wwyyww..", "...ww...."], {"w": WHITE, "y": BRASS[3], "r": RED[2]})
    over(cv, one)
    for a, b in ((2, 9), (33, 9)):
        one = Cv(w, h)
        one.rect(a - 1, b, 3, 2, BRASS[3]).rect(a - 1, b + 2, 3, 5, RED[2]).rect(a - 1, b + 2, 1, 5, RED[3]).px(a, b + 7, RED[1])
        over(cv, one)
    return ink(cv)


def bolt(cv: Cv, x0: int, y0: int, ln: int, r: int, silk: str, pat: int) -> None:
    """말아 놓은 비단 한 필. 왼쪽 마구리에 감긴 결이 보인다"""
    c = SILKS[silk]
    x, y = mesh(cv.w, cv.h)
    cy = y0 + r - 0.5
    s = (y - cy) / r
    one = Cv(cv.w, cv.h)
    body = (x >= x0 + r * 0.6) & (x < x0 + ln) & (np.abs(s) < 1)
    lay(one, np.clip(np.floor(2.4 - s * 1.9), 0, 3), [c[3], c[2], c[1], c[0]], body)
    if pat == 1:
        for i in range(x0 + r + 5, x0 + ln - 3, 7):
            one.grid(i, y0 + 2, [".y.", "yry", ".y."], {"y": BRASS[3], "r": RED[2]})
    elif pat == 2:
        lay(one, x * 0, [BRASS[3]], body & ((x - x0).astype(int) % 6 == 3) & (np.abs(s) < 0.8))
    elif pat == 3:
        for i in range(x0 + r + 4, x0 + ln - 4, 8):
            one.dots([(i, y0 + 4), (i + 1, y0 + 3), (i + 2, y0 + 3), (i + 3, y0 + 4), (i + 4, y0 + 4)], WHITE)
    d = np.hypot((x - x0 - r * 0.6) / (r * 0.75), s)
    lay(one, x * 0, [c[2]], d < 1)
    lay(one, x * 0, [IVORY[3]], (d < 0.78))
    lay(one, x * 0, [c[2]], (d < 0.5))
    lay(one, x * 0, [IVORY[2]], (d < 0.27))
    over(cv, one)


def loom() -> Cv:
    """반짇고리와 비단 두루마리. 실패와 가위, 바늘을 꽂은 골무 방석이 보인다"""
    w, h = 44, 38
    cv = Cv(w, h)
    bolt(cv, 10, 20, 32, 6, "purple", 1)
    bolt(cv, 6, 10, 32, 6, "teal", 3)
    bolt(cv, 12, 1, 28, 5, "rose", 2)
    # 풀려 내려온 자락
    one = Cv(w, h)
    one.poly([(33, 24), (42, 24), (41, 30), (43, 36), (31, 36), (33, 30)], PURPLE[3]).line([(33, 24), (33, 30), (31, 35)], PURPLE[4]).line([(37, 25), (37, 31), (36, 35)], PURPLE[2]).line([(41, 25), (40, 30), (42, 35)], PURPLE[1]).rect(31, 35, 13, 1, BRASS[3])
    over(cv, one)
    # 색종이를 바른 여덟모 고리짝
    for a, b, c in ((5, 18, "rose"), (11, 16, "gold"), (17, 17, "blue")):
        one = Cv(w, h)
        q = SILKS[c]
        one.rect(a, b, 6, 8, q[2]).rect(a, b, 2, 8, q[0]).rect(a + 2, b, 2, 8, q[1]).rect(a - 1, b - 1, 8, 2, WOOD[5]).rect(a - 1, b, 8, 1, WOOD[4])
        over(cv, one)
    one = Cv(w, h)
    one.oval(22, 17, 6, 6, BLUE[2]).line([(24, 18), (22, 11)], STEEL[3]).line([(26, 18), (28, 12)], STEEL[4]).oval(20, 8, 4, 5, RED[2]).oval(27, 9, 4, 4, RED[2]).px(21, 10, INK).px(28, 10, INK)
    over(cv, one)
    one = Cv(w, h)
    one.poly([(1, 24), (29, 24), (27, 35), (3, 35)], RED[2]).rect(1, 24, 29, 1, BRASS[3]).rect(2, 25, 27, 1, BRASS[1])
    for i, c in enumerate((TEAL[2], BRASS[2], BLUE[3], RED[2], PURPLE[3])):
        a = 2 + i * 5.5
        one.poly([(round(a), 26), (round(a + 4), 26), (round(a + 4 - (a - 13) * 0.06), 34), (round(a - (a - 15) * 0.06), 34)], c)
    for i in (7, 12, 18, 23):
        one.line([(i, 26), (i, 34)], IVORY[3])
    one.rect(3, 34, 25, 2, WOOD[3]).rect(3, 34, 25, 1, BRASS[2])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """놋 등잔대. 작은 뱀이 기둥을 감고 올라 기름 종지를 이고, 뒤의 둥근 갓이 불빛을 받는다"""
    w, h = 22, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = Cv(w, h)
    one.oval(2, 38, 18, 7, BRASS[1]).oval(2, 37, 18, 6, BRASS[2]).oval(3, 37, 14, 4, BRASS[3]).oval(6, 38, 9, 3, BRASS[2])
    over(cv, one)
    one = Cv(w, h)
    one.rect(10, 18, 3, 22, BRASS[2]).rect(10, 18, 1, 22, BRASS[3]).rect(12, 18, 1, 22, BRASS[0])
    over(cv, one)
    # 반사판. 불에 가까운 쪽이 희다
    one = Cv(w, h)
    d = np.hypot((x - 10.5) / 9, (y - 10) / 8.5)
    q = np.hypot(x - 10.5, y - 11) / (7.5 if k == 0 else 8.6)
    lay(one, np.clip(np.floor(3.9 - q * 2.9), 0, 3), [FIRE[2], FIRE[3], FIRE[4], WHITE], d < 0.82)
    lay(one, (x + y > 21) + 0.0, [BRASS[3], BRASS[1]], (d < 1) & (d >= 0.82))
    over(cv, one)
    # 감아 오른 뱀
    skin = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
    one = Cv(w, h)
    tube(one, [(17, 40, 1), (13, 41, 1.6), (7, 39, 2.2)], skin, 14360, 0.1)
    over(cv, one)
    # 고리 사이로 기둥이 보여야 용수철이 아니라 기둥을 감은 뱀이다
    for b in (36, 28):
        one = Cv(w, h)
        tube(one, smooth([(6, b, 1.6), (9, b + 1, 2.3), (13, b - 1, 2.3), (16, b - 4, 1.8)]), skin, 14361, 0.1)
        one.dots([(9, b), (12, b - 1)], WHITE)
        over(cv, one)
    one = Cv(w, h)
    one.poly([(2, 22), (3, 19), (6, 17), (11, 17), (14, 20), (13, 23), (8, 24), (3, 24)], PURPLE[3]).line([(3, 19), (6, 17), (11, 17)], PURPLE[4]).line([(3, 24), (8, 24), (12, 23)], IVORY[3])
    one.rect(5, 19, 2, 2, INK).px(5, 19, WHITE).rect(1, 23, 2, 1, RED[2])
    over(cv, one)
    # 기름 종지와 불꽃
    one = Cv(w, h)
    one.poly([(5, 14), (16, 14), (13, 17), (8, 17)], BRASS[2]).rect(5, 14, 12, 1, FIRE[4]).rect(9, 17, 4, 1, BRASS[0])
    over(cv, one)
    rows = [["..r..", "..o..", ".oyo.", ".oyo.", "oywyo", "oywyo", ".owo."], ["...r.", "..oo.", ".ooo.", ".oyyo", "oywyo", "oywwo", ".owo."]][k]
    cv.grid(8, 14 - len(rows), rows, {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": WHITE})
    return ink(cv)


def slough(cv: Cv, pts: list[tuple[float, float, float]], seed: int, bias: float = 0.0) -> np.ndarray:
    """벗어 놓은 허물 한 가닥. 길을 따라 비늘이 마름모로 엇갈리고 한쪽 배에는 가로줄이 진다"""
    x, y = mesh(cv.w, cv.h)
    best, side, along = np.full(x.shape, 9.0), np.zeros(x.shape), np.zeros(x.shape)
    run = 0.0
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        ln = max(math.hypot(vx, vy), 1e-3)
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / ln**2, 0, 1)
        ex, ey = x - x0 - vx * t, y - y0 - vy * t
        d = np.hypot(ex, ey) / (r0 + (r1 - r0) * t)
        near = d < best
        best = np.where(near, d, best)
        side = np.where(near, (ex * vy - ey * vx) / ln, side)
        along = np.where(near, run + t * ln, along)
        run += ln
    m = best < 1
    rad = np.where(m, np.abs(side) / np.maximum(best, 0.05), 1)
    s = side / np.maximum(rad, 0.5)
    # 등에는 속이 빈 마름모가 한 줄로 늘어서고 배는 흰 가로 마디. 그물 비늘을 이 크기로 그으면 금 간 종이로 보인다
    lev = np.where(np.abs(s) > 0.82, 2.0, 3.0) + bias + (fbm(x, y, 16, 16, seed, 1) > 0.56) * 1.0
    p = float(rad[m].max()) if m.any() else 1.0
    belly = s > 0.35
    lay(cv, np.clip(np.floor(lev), 1, 5), [PURPLE[2], PURPLE[3], PURPLE[4], PURPLE[4], IVORY[3], WHITE], m)
    gap = p * 1.7
    dia = np.abs((along % gap) - gap / 2) / (gap * 0.44) + np.abs(s + 0.28) / 0.60
    lay(cv, x * 0, [PURPLE[3]], m & ~belly & (dia < 1))
    lay(cv, x * 0, [IVORY[3]], m & ~belly & (dia < 0.46))
    lay(cv, (along % 4 < 1.1) + 0.0, [IVORY[3], IVORY[2]], m & belly)
    return m


SEAT = (160, 142)


def panel_art(cv: Cv, k: int, x: int, y: int) -> None:
    """병풍의 그림(20x68). 폭마다 할머니의 수수께끼가 하나씩이다: 해, 매화, 구름, 산, 대나무, 달의 토끼"""
    one = Cv(20, 68)
    if k == 0:
        # 바깥쪽은 걸어 둔 허물이 가리므로 안쪽으로 붙인다
        one.oval(9, 16, 11, 11, RED[2]).oval(10, 16, 8, 7, RED[3])
        for j, c in ((50, BLUE[4]), (55, BLUE[3]), (60, BLUE[2])):
            for i in range(-4, 20, 8):
                one.oval(i + (j // 5 % 2) * 4, j, 9, 14, c).oval(i + 2 + (j // 5 % 2) * 4, j + 2, 5, 8, STEEL[4])
        one.line([(7, 33), (12, 31), (17, 33)], ROSE[1]).line([(10, 37), (16, 36)], ROSE[2])
    elif k == 1:
        one.line([(4, 67), (7, 52), (12, 42), (9, 28), (14, 14), (13, 5)], SKIN[0], 2).line([(12, 42), (17, 34)], SKIN[0]).line([(9, 28), (3, 20)], SKIN[0])
        for a, b in ((3, 19), (13, 5), (16, 15), (17, 33), (8, 27), (6, 38), (14, 24), (11, 48), (4, 10)):
            one.dots([(a, b - 1), (a - 1, b), (a + 1, b), (a, b + 1)], RED[2]).px(a, b, BRASS[3])
    elif k == 4:
        for a, b in ((5, 4), (12, 12)):
            one.rect(a, b, 2, 64, TEAL[1])
            for j in range(b + 9, 66, 12):
                one.rect(a, j, 2, 1, IVORY[3])
        for a, b, s in ((7, 14, 1), (12, 22, -1), (14, 30, 1), (5, 36, -1), (7, 46, 1), (14, 50, 1)):
            for q in (-2, 1, 4):
                one.line([(a, b), (a + s * 5, b + q)], TEAL[2 if q > 0 else 1])
    elif k == 5:
        one.oval(0, 14, 16, 16, BRASS[2]).oval(0, 14, 15, 15, FIRE[4])
        one.grid(3, 17, [".w.w....", ".w.w....", ".www....", "wwkw....", ".wwww..k", ".wwwwkkk", "..www.k.", ".ww.w.k."], {"w": PURPLE[2], "k": PURPLE[1]})
        for j, c in ((44, TEAL[3]), (50, TEAL[2]), (57, TEAL[1])):
            one.poly([(-1, 68), (-1, j + 6), (5, j), (11, j + 5), (16, j + 1), (21, j + 5), (21, 68)], c)
        one.line([(1, 34), (9, 34)], PURPLE[4]).line([(5, 37), (13, 37)], PURPLE[4])
    else:
        for j, c in ((26, TEAL[3]), (38, TEAL[2]), (52, TEAL[1])):
            one.poly([(-1, 68), (-1, j + 10), (6 + k, j), (14, j + 9), (21, j + 4), (21, 68)], c)
        one.oval(3, 8, 8, 4, PURPLE[4]).oval(8, 6, 9, 5, PURPLE[4])
    cv.paste(one, x, y)


def screen(cv: Cv, x0: int, y0: int, pw: int, ph: int, n: int, art: bool = True) -> None:
    """지그재그로 선 병풍. 한 폭씩 번갈아 볕과 그늘을 받는다"""
    for k in range(n):
        one = Cv(pw, ph + 6)
        lit = k % 2 == 0
        a, b, c = (PURPLE[2], PURPLE[3], IVORY[3]) if lit else (PURPLE[1], PURPLE[2], IVORY[2])
        one.rect(0, 0, pw, ph, a).rect(0, 0, pw, 2, b).rect(1, 0, 1, ph, b).rect(pw - 1, 0, 1, ph, PURPLE[0]).rect(0, 0, 1, ph, INK)
        one.rect(2, 5, pw - 4, ph - 16, BRASS[2 if lit else 1]).rect(3, 6, pw - 6, ph - 18, c)
        if art:
            panel_art(one, k, (pw - 20) // 2, 7)
        for i in range(4, pw - 4, 5):
            one.px(i, ph - 6, BRASS[3 if lit else 2]).px(i + 1, ph - 7, BRASS[2])
        # 접힌 폭은 끝으로 갈수록 뒤로 물러난다
        for i in range(pw):
            d = round((i if lit else pw - 1 - i) / pw * 4)
            cv.paste(one.im.crop((i, 0, i + 1, ph)), x0 + k * pw + i, y0 + d)


def scroll(cv: Cv, x: int, y: int, ln: int, r: int, seed: int) -> None:
    """허물을 말아 자줏빛 끈으로 묶은 두루마리"""
    one = Cv(cv.w, cv.h)
    slough(one, [(x + r, y + r, r), (x + ln, y + r, r)], seed, -0.2)
    one.oval(x, y, r * 2 - 1, r * 2, IVORY[2]).oval(x + 1, y + 1, r * 2 - 3, r * 2 - 2, WHITE).oval(x + 2, y + 2, r * 2 - 5, r * 2 - 4, PURPLE[3]).px(x + r - 1, y + r, WHITE)
    a = x + round(ln * 0.6)
    one.rect(a, y, 3, r * 2, RED[2]).rect(a, y, 1, r * 2, RED[3]).rect(a - 2, y + r - 1, 3, 2, RED[3]).rect(a + 2, y + r - 1, 3, 2, RED[2])
    over(cv, one)


def riddles() -> Cv:
    """배경 앞쪽에 쌓아 둔 허물 두루마리 셋과 상으로 줄 호두"""
    cv = Cv(52, 30)
    scroll(cv, 1, 16, 20, 6, 14460)
    scroll(cv, 21, 17, 23, 6, 14461)
    scroll(cv, 9, 5, 26, 6, 14462)
    for a, b in ((1, 24), (43, 13)):
        one = Cv(52, 30)
        one.grid(a, b, [".hhs.", "hhshS", "hshsS", ".sSS."], {"h": SKIN[2], "s": SKIN[1], "S": SKIN[0]})
        over(cv, one)
    return ink(cv)


def bolster(cv: Cv, x: int, y: int, w: int, h: int, seed: int) -> None:
    """팔을 괴는 네모 베개. 마구리에 수를 놓았다"""
    one = Cv(cv.w, cv.h)
    one.poly([(x, y + 6), (x + 5, y), (x + w - 3, y), (x + w, y + 5), (x + w - 5, y + 9)], ROSE[2]).poly([(x, y + 6), (x + w - 5, y + 7), (x + w - 5, y + h), (x, y + h)], ROSE[1])
    one.poly([(x + w - 5, y + 7), (x + w, y + 4), (x + w, y + h - 4), (x + w - 5, y + h)], ROSE[0]).line([(x, y + 6), (x + w - 5, y + 6)], GLOW).line([(x + 5, y), (x + w - 3, y)], GLOW)
    q = x + (w - 5) // 2
    one.rect(x + 3, y + 9, w - 11, h - 11, TEAL[1]).rect(x + 4, y + 10, w - 13, h - 13, IVORY[3])
    one.oval(q - 4, y + h // 2 - 1, 8, 8, RED[2]).oval(q - 2, y + h // 2 + 1, 4, 4, BRASS[3])
    over(cv, one)


def seat() -> Cv:
    """할머니의 아랫목. 여섯 폭 병풍에 벗어 놓은 허물을 휘장처럼 걸었고, 보료와 안석 둘레에 등잔과 답을 적은 허물 두루마리가 있다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = Cv(w, h)
    screen(one, 5, 10, 25, 98, 6)
    over(cv, one)
    # 병풍 위로 늘어뜨린 긴 허물
    left = smooth([(80, 14, 7), (62, 25, 7), (42, 26, 7), (24, 14, 7), (13, 9, 7), (8, 20, 6.5), (9, 44, 6), (13, 66, 5), (9, 84, 3.6), (12, 98, 1.6)])
    right = smooth([(80, 14, 7), (98, 25, 7), (118, 26, 7), (136, 14, 7), (147, 9, 7), (152, 20, 6.8), (151, 42, 6.5), (147, 60, 6.5), (149, 74, 7)])
    for k, p in enumerate((left, right)):
        one = Cv(w, h)
        slough(one, p, 14400 + k, 0.1)
        over(cv, one, PURPLE[1])
    # 오른쪽 끝은 속이 빈 머리. 눈구멍으로 뒤가 비친다
    one = Cv(w, h)
    one.poly([(144, 72), (154, 72), (157, 78), (156, 86), (152, 95), (149, 98), (146, 95), (142, 86), (141, 78)], PURPLE[4]).poly([(147, 73), (151, 73), (152, 84), (149, 95), (146, 84)], IVORY[3])
    for a, s in ((142, 1), (155, -1)):
        one.line([(a, 82), (a + s * 2, 86)], PURPLE[1], 2).px(a + s, 81, WHITE)
    one.line([(149, 75), (146, 79), (149, 83), (152, 79), (149, 75)], PURPLE[3]).dots([(148, 93), (151, 93), (144, 77), (154, 77), (149, 87)], PURPLE[3])
    over(cv, one, PURPLE[1])
    # 허물을 묶은 붉은 매듭과 술
    for a, b in ((14, 6), (80, 11), (146, 6)):
        one = Cv(w, h)
        one.oval(a - 8, b - 3, 8, 7, RED[2]).oval(a + 1, b - 3, 8, 7, RED[2]).oval(a - 6, b - 1, 4, 3, RED[0]).oval(a + 3, b - 1, 4, 3, RED[0]).line([(a - 7, b - 2), (a - 3, b - 3)], RED[3]).line([(a + 2, b - 3), (a + 6, b - 3)], RED[3])
        one.rect(a - 2, b - 2, 5, 5, BRASS[2]).rect(a - 2, b - 2, 4, 2, BRASS[3])
        for s in (-3, 2):
            one.rect(a + s, b + 3, 2, 10, RED[2]).rect(a + s, b + 3, 1, 10, RED[3]).rect(a + s - 1, b + 12, 4, 2, BRASS[3]).rect(a + s - 1, b + 14, 4, 5, RED[1]).rect(a + s, b + 14, 1, 5, RED[3])
        over(cv, one)
    # 보료. 자줏빛 비단에 금빛 띠
    one = Cv(w, h)
    top = [(20, 98), (139, 98), (153, 124), (6, 124)]
    one.poly([*top[:2], (153, 125), (152, 134), (7, 134), (6, 125)], PURPLE[0])
    m = Cv(w, h)
    m.poly(top, INK)
    on = alpha(m)
    n = fbm(x, y, 14, 5, 14420, 2) - 0.5
    t = (y - 98) / 26
    half = 59.5 + t * 14
    r_ = np.maximum(np.abs(x - 79.5) - half, (np.abs(y - 111) - 13) * 2.2)
    # 왕의 비늘이 보랏빛이라 깔개는 붉은 자줏빛으로 갈라 놓는다
    lay(one, clean(np.clip(np.floor(2.35 + n * 0.5 - (x - 80) / 150), 1, 2)), [RED[0], RED[0], ROSE[0], ROSE[1]], on)
    lay(one, x * 0, [BRASS[3]], on & (r_ > -9) & (r_ < -7.4))
    lay(one, (x > 90) + 0.0, [PURPLE[4], PURPLE[3]], on & (r_ >= -7.4))
    lay(one, x * 0, [BRASS[2]], on & (r_ > -2.2) & (r_ < -1))
    one.rect(7, 125, 146, 9, PURPLE[1]).rect(7, 125, 146, 1, PURPLE[4]).rect(7, 126, 146, 2, PURPLE[2]).rect(7, 132, 146, 2, PURPLE[0])
    for i in range(14, 148, 12):
        one.grid(i, 127, ["..y..", ".yry.", "yrwry", ".yry.", "..y.."], {"y": BRASS[3], "r": RED[2], "w": WHITE})
    # 앉던 자리의 눌린 고리. 똬리를 튼 흔적
    d = np.hypot((x - 80) / 44, (y - 111) / 8.5)
    lay(one, x * 0, [RED[0]], on & (np.abs(d - 0.95) < 0.05))
    lay(one, x * 0, [RED[0]], on & (np.abs(d - 0.5) < 0.06))
    over(cv, one)
    # 안석
    one = Cv(w, h)
    u, v = (x - 80) / 34, (y - 82) / 23
    m2 = (np.abs(u) ** 4 + np.abs(v) ** 4 < 1) & (y < 103)
    lay(one, clean(np.clip(np.floor(2.7 - u * 0.8 - v * 1.1 + (fbm(x, y, 9, 7, 14430, 2) - 0.5) * 0.4), 0, 3)), [RED[0], ROSE[0], ROSE[1], ROSE[2]], m2)
    rim_ = m2 & (np.abs(u) ** 4 + np.abs(v) ** 4 > 0.62)
    lay(one, (u + v > 0) + 0.0, [BRASS[3], BRASS[2]], rim_)
    # 둥근 수. 똬리를 튼 뱀 무늬
    d = np.hypot(x - 80, (y - 81))
    lay(one, x * 0, [PURPLE[1]], d < 14)
    lay(one, x * 0, [BRASS[3]], (d < 14) & (d > 12.5))
    a = np.arctan2(y - 81, x - 80)
    spiral = ((d / 4.2 - a / (2 * math.pi)) % 1 < 0.55) & (d < 11)
    lay(one, x * 0, [PURPLE[4]], spiral)
    over(cv, one)
    bolster(cv, 23, 84, 25, 24, 14440)
    one = Cv(w, h)
    bolster(one, 0, 84, 25, 24, 14441)
    over(cv, cut(one, alpha(one) & (x < 0)).flip().shift(-23, 0))
    # 화로는 왕의 그림에 있어 여기서는 등잔을 세운다. 둘 다 화로면 겹쳐 보인다
    over(cv, Cv(w, h).paste(lamp(1), 3, 93))
    # 끝의 둥근 마구리까지 캔버스 안에 들어와야 한다
    scroll(cv, 122, 126, 30, 6, 14450)
    scroll(cv, 127, 116, 26, 5, 14451)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"brazier0": brazier(0), "brazier1": brazier(1), "chest": chest(), "tray": tray(), "cushions": cushions(), "loom": loom(), "lamp0": lamp(0),
           "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 마루의 밝기. 그늘은 붉은 자줏빛으로 내려가고 볕은 꿀빛으로 올라간다
HONEY = [PURPLE[1], LACQ[1], SKIN[0], DIRT[2], DIRT[3], SKIN[1], DIRT[4], FOX[3], GLOW]
PILLAR = [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2], FOX[3]]
VX, VY = 240, 52
# 겹겹이 열린 문의 크기. 첫째가 가장 앞이다
DEPTH = [1.0, 0.80, 0.635, 0.50, 0.39, 0.30]
HALF, UP, DOWN = 90, 34, 52


def box(s: float) -> tuple[int, int, int, int]:
    return round(VX - HALF * s), round(VY - UP * s), round(VX + HALF * s), round(VY + DOWN * s)


def leaf(w: int, h: int, lit: np.ndarray | float, seed: int, shade: np.ndarray | None = None, core: np.ndarray | None = None) -> Cv:
    """띠살문 한 짝. shade는 종이에 비친 그림자, core는 그 가운데의 짙은 자리(2는 가장 짙다)"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    foot = round(h * 0.2)
    paper = (x >= 2) & (x < w - 2) & (y >= 2) & (y < h - 2 - foot)
    n = fbm(x, y, 11, 9, seed, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(2.25 + lit + n * 0.7), 1, 3)), MILK, paper)
    if shade is not None:
        lay(cv, x * 0, [PURPLE[3]], paper & shade)
        lay(cv, core - 1.0, [PURPLE[2], PURPLE[1]], paper & (core > 0))
    rib = [SKIN[1], SKIN[0]]
    gap = 6
    first = 2 + (w - 4) % gap // 2 + 2
    ribs = paper & ((x.astype(int) - first) % gap == 0)
    bars = np.zeros((h, w), bool)
    ih = h - 4 - foot
    for q in ((3, 6, ih // 2 - 2, ih // 2 + 1, ih - 7, ih - 4) if ih > 30 else (2, ih // 2, ih - 3)):
        bars |= y.astype(int) == 2 + q
    lay(cv, (x > w * 0.5) + 0.0, [rib[0], rib[0]], (ribs | bars) & paper)
    cv.rect(0, 0, w, 2, PILLAR[3]).rect(0, 0, 2, h, PILLAR[3]).rect(w - 2, 0, 2, h, PILLAR[2]).rect(0, 0, w, 1, PILLAR[4]).rect(0, 0, 1, h, PILLAR[4]).rect(w - 1, 0, 1, h, PILLAR[0])
    cv.rect(0, h - 2 - foot, w, foot + 2, PILLAR[2]).rect(0, h - 2 - foot, w, 1, PILLAR[4])
    if foot > 5:
        cv.rect(4, h - foot, w - 8, foot - 2, PILLAR[1]).rect(5, h - foot + 1, w - 10, foot - 4, PILLAR[3]).rect(5, h - foot + 1, w - 10, 1, PILLAR[2])
    cv.rect(0, h - 1, w, 1, PILLAR[0])
    return cv


def courtyard(cv: Cv) -> None:
    """마루 끝의 눈부신 마당. 담장 위로 매화 한 가지"""
    x0, y0, x1, y1 = box(DEPTH[-1])
    w = x1 - x0
    # 기와를 얹은 흙돌담이 또렷해야 바닷가로 보이지 않는다
    cv.rect(x0, y0, w, 11, BLUE[4]).rect(x0, y0 + 6, w, 5, STEEL[4])
    cv.rect(x0, y0 + 11, w, 1, STEEL[2]).rect(x0, y0 + 12, w, 2, STEEL[0]).rect(x0, y0 + 14, w, 5, PAPER[3]).rect(x0, y0 + 14, w, 1, PAPER[1]).rect(x0, y1 - 7, w, 7, FOX[3]).rect(x0, y1 - 7, w, 1, DIRT[4])
    for i in range(x0, x1, 3):
        cv.px(i, y0 + 12, STEEL[2]).px(i, y0 + 13, STEEL[3])
    for i in range(x0 + 1, x1, 5):
        cv.rect(i, y0 + 15, 3, 1, IVORY[1]).rect(i + 2, y0 + 17, 3, 1, IVORY[1])
    cv.line([(x0, y1 - 6), (x0 + 8, y1 - 15), (x0 + 18, y0 + 8), (x0 + 31, y0 + 6), (x0 + 42, y0 + 9)], SKIN[0], 2).line([(x0 + 18, y0 + 8), (x0 + 23, y0 + 2)], SKIN[0]).line([(x0 + 28, y0 + 6), (x0 + 34, y0 + 14)], SKIN[0])
    for a, b in ((10, 10), (17, 5), (23, 3), (22, 10), (28, 4), (31, 9), (35, 14), (37, 5), (42, 9), (14, 13), (28, 13)):
        cv.dots([(x0 + a, y0 + b - 1), (x0 + a - 1, y0 + b), (x0 + a + 1, y0 + b), (x0 + a, y0 + b + 1)], RED[2] if (a + b) % 3 else ROSE[1]).px(x0 + a, y0 + b, FIRE[4])


def bay(cv: Cv, k: int) -> None:
    """k번째 문과 그다음 문 사이의 마루방 한 칸. 왼쪽 문으로 든 볕이 바닥을 비스듬히 가로지른다"""
    x, y = mesh(BW, BH)
    a, b = DEPTH[k], DEPTH[k + 1]
    s = np.maximum(np.abs(x + 0.5 - VX) / HALF, np.where(y < VY, (VY - y) / UP, (y - VY) / DOWN))
    m = (s < a) & (s >= b)
    fl = m & (y > VY) & ((y - VY) / DOWN >= s - 1e-6)
    ce = m & (y < VY) & ((VY - y) / UP >= s - 1e-6)
    wall = m & ~fl & ~ce
    z = (1 / np.maximum(s, 0.05) - 1 / a) / (1 / b - 1 / a)
    u = (x - VX) / (HALF * np.maximum(s, 0.05))
    n = fbm(x, y, 9, 4, 14500 + k, 2) - 0.5
    haze = k * 0.35
    lay(cv, clean(np.clip(np.floor(1.0 + haze + n * 1.2 + (np.floor(u * 5) % 2) * 0.6), 0, 3)), [LACQ[1], SKIN[0], SKIN[1], DIRT[4]], ce)
    sun = np.abs(z + u * 0.42 - 0.42) < 0.30
    lay(cv, clean(np.clip(np.floor(4.4 + haze + n * 1.1 + sun * 2.6), 3, 8)), HONEY, fl)
    # 옆벽의 문짝들. 왼쪽은 그늘, 오른쪽은 볕을 받아 희다
    pane = (np.floor(z * 9) % 3 != 0) & ((y - VY) / np.maximum(s, 0.05) < 20)
    left = x < VX
    lay(cv, np.where(left, 1, 2) + pane * 0.0, [ROCK[5], IVORY[2], IVORY[3], WHITE], wall & pane)
    lay(cv, left + 0.0, [SKIN[2], SKIN[1]], wall & ~pane)


def body(cv: Cv) -> None:
    """마루를 굽이굽이 건너오는 할머니의 긴 몸. 끝은 마당 쪽에 있어 보이지 않고, 앞은 오른쪽 문 뒤로 돌아간다"""
    x, y = mesh(BW, BH)
    # 눈높이가 낮아 원근을 그대로 셈하면 납작한 관이 된다. 굽이가 보이게 자리를 손으로 잡는다
    pts = smooth([(214.5, 62.5, 1.2), (236, 62.5, 1.6), (254, 64, 2.1), (263, 67.5, 2.7), (250, 71, 3.2), (224, 74, 3.8), (203, 80, 4.6), (212, 88, 5.4), (240, 88, 6.0),
                  (268, 82, 6.4), (296, 84, 7.0), (320, 92, 7.4), (346, 95, 7.8)], 22)
    who, side, along, rad = (np.full(x.shape, f) for f in (-1.0, 0.0, 0.0, 1.0))
    run = 0.0
    for k, ((ax, ay, r), (bx, by, _)) in enumerate(zip(pts, pts[1:])):
        # 가까운 고리가 먼 고리를 덮는다
        ln = max(math.hypot(bx - ax, by - ay), 1e-3)
        m = np.hypot(x - ax, y - ay) < r
        who, rad = np.where(m, k, who), np.where(m, r, rad)
        side = np.where(m, y - ay, side)
        along = np.where(m, run + ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ln / r, along)
        run += ln / r
    m = who >= 0
    v = side / rad
    one = Cv(BW, BH)
    lay(one, np.clip(np.floor(2.9 - v * 1.7), 1, 4), PURPLE, m)
    # 배는 흰 마디, 등에는 왕과 같은 은빛 테의 붉은 마름모. 길이를 굵기로 재어 가까울수록 커진다
    lay(one, (along % 0.7 < 0.2) + 0.0, [IVORY[3], IVORY[2]], m & (v > 0.52))
    dia = np.abs(along % 2.3 - 1.15) / 1.05 + np.abs(v + 0.2) * 1.45
    lay(one, (v > 0) + 0.0, [STEEL[3], STEEL[2]], m & (dia < 1) & (rad > 3.4))
    lay(one, (v > 0) + 0.0, [ROSE[1], ROSE[0]], m & (dia < 0.58) & (rad > 3.4))
    edge = np.zeros_like(m)
    for ax in (0, 1):
        for d in (1, -1):
            edge |= m & (np.roll(who, d, ax) - who > 14)
    lay(one, x * 0, [PURPLE[0]], edge)
    over(cv, one, PURPLE[0])


def opening(cv: Cv, k: int) -> None:
    """k번째 문틀과 양옆으로 밀어 둔 문짝"""
    s = DEPTH[k]
    x0, y0, x1, y1 = box(s)
    t = max(2, round(6 * s))
    lw = round(19 * s)
    if k:
        for a, f in ((x0, False), (x1 - lw, True)):
            d = leaf(lw, y1 - y0 - t, 0.2 + k * 0.2 - 0.5 * f, 14520 + k)
            cv.paste(d, a, y0 + t)
            cv.rect(a - 1 if f else a + lw, y0 + t, 1, y1 - y0 - t, LACQ[0])
        cv.rect(x0, y0, x1 - x0, t, PILLAR[2]).rect(x0, y0, x1 - x0, 1, PILLAR[4]).rect(x0, y0 + t - 1, x1 - x0, 1, PILLAR[0])
        cv.rect(x0, y1 - 1, x1 - x0, 1, PILLAR[2])


def snake_shadow() -> tuple[np.ndarray, np.ndarray]:
    """문 뒤에 비친 할머니. 오른쪽에 안경 쓰고 쪽 찐 머리, 왼쪽에 똬리와 치켜든 꼬리. (그림자, 짙은 속: 안경테는 2)"""
    x, y = mesh(BW, BH)

    def limb(pts: list[tuple[float, float, float]], shrink: float = 0) -> np.ndarray:
        out = np.zeros((BH, BW), bool)
        for a, b, r in smooth(pts, 12):
            out |= np.hypot(x - a, y - b) < r - shrink
        return out

    def oval(a: float, b: float, rx: float, ry: float) -> np.ndarray:
        return np.hypot((x - a) / rx, (y - b) / ry) < 1
    # 머리는 왼쪽을 본다. 마루를 건너온 몸이 문턱을 따라 들어와 오른쪽 끝에서 솟아 되돌아본다
    # 쪽이 정수리에 있으면 귀로 보여 쥐가 된다. 뒤통수 아래에 달고 비녀를 비스듬히 꽂는다
    neck = [(326, 85, 7), (356, 82, 7.5), (392, 84, 8), (426, 82, 8), (448, 73, 7.5), (447, 60, 7), (432, 52, 7.5), (414, 48, 9)]
    head = oval(388, 48, 30, 13.5) | oval(400, 43, 20, 14.5) | oval(370, 52, 15, 9.5)
    bun = oval(425, 38, 9.5, 8.5)
    pin = (np.abs((y - 38) - (x - 426) * -0.38) < 1.3) & (x > 412) & (x < 443)
    # 비녀 머리의 매화
    knob = np.zeros((BH, BW), bool)
    for q in range(5):
        knob |= oval(445 + math.cos(q * 1.257 - 1.57) * 3, 31 + math.sin(q * 1.257 - 1.57) * 3, 2.4, 2.4)
    knob &= ~oval(445, 31, 1.5, 1.5)
    tongue = (np.abs(y - 57) < 0.9) & (x > 345) & (x < 358)
    fork = ((np.abs(y - 57 + (346 - x) * 0.7) < 0.9) | (np.abs(y - 57 - (346 - x) * 0.7) < 0.9)) & (x > 339) & (x <= 346)
    mouth = (np.abs(y - 53.5 - np.sin((x - 356) / 50 * math.pi) * 3.2) < 0.8) & (x > 356) & (x < 406)
    # 쪽과 머리 사이의 틈
    part = (np.abs(np.hypot((x - 425) / 9.5, (y - 38) / 8.5) - 1.08) < 0.09) & (x < 425) & (y < 47)
    shade = (limb(neck) | head | bun | pin | knob | tongue | fork) & ~mouth & ~part
    core = (limb(neck, 1.6) | oval(388, 48, 28, 11.5) | oval(400, 43, 18, 12.5) | oval(370, 52, 13, 7.5) | oval(425, 38, 7.5, 6.5) | knob) & ~mouth & ~part
    ring_ = [np.hypot(x - a, y - 45) for a in (374, 391)]
    glass = (np.minimum(*ring_) < 7.4) | ((np.abs(y - 43) < 0.8) & (x > 397) & (x < 414))
    lens = np.minimum(*ring_) < 5.4
    # 똬리 세 겹
    for cx, cy, rx, ry, lean in ((70, 80, 60, 13, 0.07), (72, 62, 46, 11, -0.10), (74, 47, 31, 8, 0.10)):
        def ring(grow: float) -> np.ndarray:
            return np.hypot((x - cx) / (rx + grow), (y - cy - (x - cx) * lean) / (ry + grow * 0.7)) < 1
        shade &= ~ring(2.4)
        core &= ~ring(2.4)
        shade |= ring(0)
        core |= ring(-2)
    tail = [(98, 50, 7), (112, 48, 6.5), (122, 38, 5.5), (120, 29, 4.4), (112, 28, 3.2), (109, 33, 2)]
    shade |= limb(tail)
    core |= limb(tail, 1.5)
    core &= ~lens
    return (shade | glass) & ~lens, np.where(glass, 2, core) * ~lens


def front(cv: Cv) -> None:
    """맨 앞의 문벽. 양옆으로 세 짝씩 닫힌 문에 할머니의 그림자가 어린다"""
    shade, core = snake_shadow()
    x, y = mesh(BW, BH)
    x0, _, x1, _ = box(1.0)
    top, h = 22, HORIZON - 22
    cols = [(6, 47), (54, 47), (101, 47)]
    cols += [(BW - a - w, w) for a, w in cols]
    cv.rect(0, 12, x0, HORIZON - 12, PILLAR[1]).rect(x1, 12, BW - x1, HORIZON - 12, PILLAR[1])
    for k, (a, w) in enumerate(sorted(cols)):
        gx, gy = mesh(w, h)
        lit = 0.9 - np.hypot((gx + a - 240) / 330, (gy - 24) / 90) * 0.9
        cv.paste(leaf(w, h, lit, 14540 + k, shade[top:top + h, a:a + w], core[top:top + h, a:a + w]), a, top)
    for a in (x0 - 7, x1 + 6):
        cv.rect(a, 62, 2, 5, BRASS[2]).px(a, 62, BRASS[3])
    # 문지방
    for a, b in ((0, x0), (x1, BW)):
        cv.rect(a, HORIZON - 3, b - a, 5, PILLAR[2]).rect(a, HORIZON - 3, b - a, 1, PILLAR[5]).rect(a, HORIZON + 1, b - a, 1, PILLAR[0])
    cv.rect(x0, HORIZON - 1, x1 - x0, 2, PILLAR[4]).rect(x0, HORIZON + 1, x1 - x0, 1, PILLAR[2])


def frame(cv: Cv) -> None:
    """앞 기둥 넷과 굵은 들보"""
    x0, _, x1, _ = box(1.0)
    for a, half, s in ((x0 - 1, 6.5, 1), (x1, 6.5, 2), (1, 7, 3), (BW - 2, 7, 4)):
        one = Cv(BW, BH)
        ball(one, a, HORIZON + 5, half + 5, 5, [STEEL[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]], 0.0, 0.7)
        over(cv, one)
        one = Cv(BW, BH)
        timber(one, (a, HORIZON + 3), (a, 8), half, PILLAR, 14560 + s, -0.2, grain=0.6)
        over(cv, one)
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 2.4, 14570, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(3.4 - (y - 4) / 5.5 + n * 1.8), 0, 4)), PILLAR, (y >= 3) & (y < 19))
    cv.rect(0, 3, BW, 1, PILLAR[4]).rect(0, 18, BW, 1, INK).rect(0, 0, BW, 3, LACQ[0])
    # 들보에 물린 놋 띠
    for a in (x0 - 1, x1):
        cv.rect(a - 9, 4, 18, 14, INK).rect(a - 8, 4, 16, 13, BRASS[1]).rect(a - 8, 4, 16, 2, BRASS[3]).rect(a - 6, 7, 12, 8, BRASS[2]).grid(a - 4, 7, ["...rr...", "..rwwr..", ".rwyywr.", ".rwyywr.", "..rwwr..", "...rr..."], {"r": RED[1], "w": BRASS[3], "y": RED[2]})


def drapes(cv: Cv) -> None:
    """문 위에 휘장처럼 걸어 둔 허물"""
    x0, _, x1, _ = box(1.0)
    for s in (-1, 1):
        f = lambda a: 240 + s * a
        pts = smooth([(f(0), 20, 5), (f(18), 29, 5.5), (f(40), 31, 5.5), (f(62), 24, 5.5), (f(77), 19, 5.5), (f(80), 32, 5.2), (f(78), 50, 4.6), (f(81), 64, 3.4), (f(78), 74, 1.6)])
        one = Cv(BW, BH)
        slough(one, pts, 14580 + s, 0.0)
        over(cv, one, PURPLE[1])
    for a in (240, 240 - 76, 240 + 76):
        one = Cv(BW, BH)
        one.oval(a - 6, 17, 6, 6, RED[2]).oval(a + 1, 17, 6, 6, RED[2]).rect(a - 1, 18, 3, 4, BRASS[3]).rect(a - 2, 23, 2, 8, RED[2]).rect(a + 1, 23, 2, 8, RED[1]).rect(a - 2, 30, 2, 3, BRASS[3]).rect(a + 1, 30, 2, 3, BRASS[2])
        over(cv, one)


def ground(cv: Cv) -> None:
    """반질반질한 우물마루. 문마다 든 볕이 비스듬히 누웠다. 싸우는 가운데는 널의 차이를 줄인다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    on = y >= HORIZON + 2
    bay_, pl = 82.0, 9.0
    bu = u + bay_ / 2
    b = np.floor(bu / bay_).astype(int)
    fu = bu - b * bay_
    joist = fu < 11
    row = np.floor((v + rng(14600).random(64)[b % 64] * pl) / pl).astype(int)
    fv = (v + rng(14600).random(64)[b % 64] * pl) - row * pl
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    tone = rng(14601).random((64, 64))[row % 64, b % 64] - 0.5
    calm = np.clip(1.35 - ((x - 240) / 200) ** 2 - ((y - 176) / 78) ** 2, 0, 1)
    n = fbm(u, v, 34, 2.2, 14602, 3) - 0.5
    away = np.clip(np.hypot((x - 240) / 262, (y - 168) / 100) - 0.70, 0, 1)
    lev = 4.9 + tone * (1.3 - calm * 0.7) + n * (1.7 - calm * 0.7) - away * 3.6
    lev = np.where(joist, 4.7 + n * 1.3 - away * 3.6, lev)
    # 볕. 문짝 너비의 빛이 오른쪽으로 비스듬히 뻗는다
    deep = 173 - v
    su = u - deep * 0.62
    sx = 240 + su * 0.52
    ed = (fbm(x, y, 6, 3, 14605, 2) - 0.5) * 2.4
    lit = np.zeros((BH, BW), bool)
    for a, w in ((6, 47), (54, 47), (101, 47), (332, 47), (379, 47), (426, 47)):
        lit |= (sx > a + 3 + ed * 0.3) & (sx < a + w - 3 + ed * 0.3)
    hall = (sx > 158) & (sx < 322)
    bar = (np.abs((sx - 6) % 47 - 23) < 1.6) | (np.abs(deep - 38) < 2.4) | (np.abs(deep - 70) < 1.6)
    lit = (lit & ~bar & (deep < 92 + ed * 4)) | (hall & (deep < 64 + ed * 8))
    lit &= deep > 3
    # 볕의 끝은 두 번에 나누어 어두워진다. 한 번에 끊으면 찢긴 종이처럼 보인다
    lev = lev + lit * np.where(hall, np.clip(3.2 - deep / 36, 0.9, 2.9), np.clip(3.1 - deep / 60, 1.3, 2.9))
    lev = np.where(y < HORIZON + 5, lev - 1.0, lev)
    lev = clean(np.clip(np.floor(lev), 1, 8), 2)
    # 타일과 같은 꿀빛이 나게 누런 널에 붉은 결을, 붉은 널에 누런 결을 가늘게 섞는다
    streak = fbm(x, y, 13, 0.9, 14609, 1) > 0.60
    lev = np.where(streak & ((lev == 4) | (lev == 5)), 9 - lev, lev)
    thin = np.maximum(1.0, np.abs(x - 240) / np.maximum(y - 52, 1))
    gap = ((fv * per_v < 1.0) & ~joist & (per_v > 0.42)) | ((np.abs(x - 240) < (y - 84) * 3.4) & ((fu * per_u < thin) | (np.abs((fu - 11) * per_u) < thin / 2)))
    worn = fbm(x, y, 11, 3, 14607, 2) > 0.44
    lev = np.where(gap & worn, np.maximum(lev - 1, 0), lev)
    lay(cv, lev, HONEY, on)


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, LACQ[0])
    courtyard(cv)
    for k in range(len(DEPTH) - 2, -1, -1):
        bay(cv, k)
        opening(cv, k)
    body(cv)
    front(cv)
    ground(cv)
    frame(cv)
    drapes(cv)
    cv.rect(0, 0, BW, 2, LACQ[0])

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, ROSE[0])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_chest"], 14, 78)
    near(ps[f"{ID}_brazier0"], 50, 116)
    # 넓은 화면에서 뒤집어 이으므로 끝에 걸치면 둘이 한 덩어리로 붙는다
    near(ps[f"{ID}_cushions"], 3, 146)
    near(ps[f"{ID}_tray"], 4, 206)
    near(ps[f"{ID}_lamp0"], 408, 104)
    near(ps[f"{ID}_loom"], 433, 134)
    near(riddles(), 424, 205)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_testroom.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in range(6)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    name = "boss_riddlesnake" if (OUT / "boss_riddlesnake.png").exists() and (SHEETS / "boss_riddlesnake.json").exists() else "boss_housesnake"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(14900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box_ in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box_[0], j * T + box_[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 5), ("cushions", 4, 3), ("chest", 8, 3), ("tray", 5, 5), ("brazier0", 2, 6), ("lamp0", 9, 3), ("lamp1", 17, 7), ("loom", 16, 9),
        ("cushions", 14, 10), ("tray", 12, 9), ("chest", 3, 9), ("lamp0", 6, 9), ("loom", 8, 9), ("brazier1", 11, 8))]
    put += [(gate().im, 6, 2, None), (coffer(False).im, 1, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (8, 8)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (6, 4), (7, 5), (12, 10), (15, 8), (13, 8)))]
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
    cv, r = Cv(20 * T, 8 * T), rng(14950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


SIZES = {"brazier0": (34, 38), "brazier1": (34, 38), "chest": (46, 44), "tray": (40, 32), "cushions": (36, 40), "loom": (44, 38), "lamp0": (22, 46),
         "lamp1": (22, 46), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 5, bg=ROCK[3])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "spread", "wide"])
        print("바닥 밝기의 표준편차", [round(float(np.array(ts[f"{ID}_floor{i}"].im.convert("L")).std()), 1) for i in range(6)])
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
