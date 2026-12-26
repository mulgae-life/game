"""영지 영감의 대화창 얼굴.

실행: python3 tools/art/face_reishi.py [--preview 폴더]
결과: public/assets/face_reishi.png(72x72, 두 표정), sheets/faces_mushroom.json(표정 순서)
색과 장식은 den_mushroom.py의 몸 그림과 같다.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BR, DI, FF, IV, PA, RED, ROSE, SK, WA, WHITE, XX, YY, Bust, Mask, area, curve, oval, put, tidy
from pix import INK, PAL

Pt = tuple[float, float]

GLOW = PAL["glow"][0]
SHELF = [PAL["lacquer"][0], RED[0], RED[1], RED[2], RED[3], PAL["fox"][3]]
FLESH = [SK[1], SK[2], SK[3], GLOW]
SNOW = [IV[1], IV[2], IV[3], WHITE]
SPORE = [BR[1], BR[2], BR[3], PAL["fire"][4]]
MOODS = ("normal", "cough")


def shelf(b: Bust, x: float, y: float, rx: float, ry: float, rot: float = 0, thick: int = 3, seed: float = 0,
          root: float = 0, gloss: tuple[float, float, float] = (0.68, 196, 256)) -> Mask:
    """옻칠한 듯 윤이 나는 영지 한 층. root는 나이테의 뿌리가 옆으로 치우친 정도, gloss는 윤기의 (반지름, 시작 각도, 끝 각도)"""
    t = math.radians(rot)
    dx, dy = XX - x, YY - y
    u = (dx * math.cos(t) + dy * math.sin(t)) / rx
    v = (-dx * math.sin(t) + dy * math.cos(t)) / ry
    th = np.arctan2(v, u)
    wave = 1 + 0.03 * np.sin(th * 7 + seed) + 0.02 * np.sin(th * 4 + seed * 2)
    k = np.hypot(u, v) / wave
    top = k <= 1
    whole = top.copy()
    for i in range(1, thick + 1):
        whole[i:] |= top[:-i]
    b.sep(whole, INK)
    # 크림빛 테와 그 밑의 주름살
    low = whole & ~top
    for m, c in ((u < 0, PA[3]), ((u >= 0) & (u < 0.6), PA[2]), (u >= 0.6, PA[0])):
        b.fill(low & m, c)
    lip = np.zeros_like(top)
    lip[1:] = top[:-1]
    gill = low & ~lip
    b.fill(gill, DI[1])
    b.fill(gill & (XX % 3 == 0), DI[3])
    # 나이테. 뿌리에서 테두리로 밝아지고 빛을 등진 쪽은 한 단계 어둡다
    fan = np.hypot((u - root) * 0.9, v + 0.5) / (1.32 + abs(root) * 0.5)
    q = 0.4 * k + 0.6 * fan
    idx = np.array([0, 1, 2, 1, 3, 2, 4])[np.digitize(q, [0.2, 0.36, 0.52, 0.575, 0.72, 0.765])]
    idx = np.where((k > 0.9) & (v > -0.4), 5, idx)
    shade = u * 0.7 + v * 0.35
    idx = np.where(shade > 0.42, idx - 1, idx)
    idx = np.where((shade > 0.72) & (idx > 1), idx - 1, idx)
    idx = tidy(top, np.clip(idx, 0, 5))
    for i, c in enumerate(SHELF):
        b.fill(top & (idx == i), c)
    # 옻칠의 윤기
    for r0, a0, a1, c, w in ((*gloss, WHITE, 0.9), (0.68, 270, 282, GLOW, 0.6)):
        pts = []
        for d in np.linspace(a0, a1, 7):
            cu, cv = math.cos(math.radians(d)) * r0 * rx, math.sin(math.radians(d)) * r0 * ry
            pts.append((x + cu * math.cos(t) - cv * math.sin(t), y + cu * math.sin(t) + cv * math.cos(t)))
        b.fill(b.strand(pts, [0.5, w, w, 0.5]), c, top)
    return whole


def lock(b: Bust, pts: Sequence[Pt], r: Sequence[float], edge: str = INK, bias: float = 0.1, seam: bool = True) -> Mask:
    """흰 털 한 가닥. 가운데에 결을 한 줄 넣는다"""
    m = b.form(b.strand(pts, r), SNOW, max(2, max(r)), bias, edge, soft=1)
    if seam:
        s = curve(pts)
        b.line([(px + 0.4, py + 0.9) for px, py in s[len(s) // 5: -len(s) // 6: 6]], IV[1], m)
    return m


def spores(b: Bust, items: Sequence[tuple[float, float, float]]) -> None:
    """입에서 터져 나온 포자 구름. 송이끼리는 옅은 선으로만 나눈다"""
    whole = np.any([oval(*q[:2], q[2], q[2]) for q in items], axis=0)
    b.sep(whole, INK)
    for x, y, r in items:
        b.form(oval(x, y, r, r), SPORE, max(1.6, r), 0.1, BR[1], whole, soft=1)


def sprout(b: Bust, x: float, y: float) -> None:
    """어깨의 영지에 포자가 앉아 돋은 작은 버섯"""
    b.form(b.strand([(x, y), (x + 0.4, y - 7)], [2.8, 2.2]), [IV[1], IV[2], IV[3]], 3, 0.08, INK, soft=1)
    cap = area((x - 5.6, y - 5.4, 1), (x - 4.4, y - 10), (x + 0.6, y - 12.6), (x + 5.4, y - 10), (x + 6.4, y - 5.4, 1), (x + 0.4, y - 4.4))
    b.form(cap, PAL["purple"][1:], 5, 0.06, INK, soft=2)
    b.px(WHITE, (round(x) - 3, round(y) - 9), (round(x) - 2, round(y) - 9), (round(x) + 1, round(y) - 11), (round(x) + 3, round(y) - 8), (round(x) + 4, round(y) - 8))
    b.px(INK, (round(x) - 1, round(y) - 2), (round(x) + 1, round(y) - 2))
    b.px(RED[2], (round(x), round(y)))


def hat(b: Bust, tiers: Sequence[tuple[float, float, float]]) -> None:
    """층층이 얹힌 갓. tiers는 층마다 (가운데 x, y, 기운 각도)"""
    # 위층에 가리는 두 층은 드러난 왼쪽 끝에 윤기를 준다
    for (x, y, rot), (rx, ry, sd, gloss) in zip(tiers, ((33, 8, 0.4, (0.8, 186, 204)), (23.4, 6.6, 2.2, (0.78, 190, 216)), (14, 5, 4.1, (0.68, 196, 256))), strict=True):
        shelf(b, x, y, rx, ry, rot, 3, sd, 0, gloss)
    x, y, rot = tiers[2]
    # 꼭대기에 새로 돋은 어린 영지
    b.form(oval(x + rot * 0.1, y - 3, 4.4, 3), [*RED, PAL["fox"][3]], 3, 0.08, INK, soft=1)


def face(mood: str) -> Bust:
    b = Bust()
    cough = mood == "cough"
    # 옥색 도포
    body = area((4, 74, 1), (6, 62), (16, 54), (34, 50), (54, 52), (65, 60), (68, 74, 1))
    b.form(body, WA, 11, -0.02)
    for p in ([(51, 60), (53, 66), (52, 73)], [(58, 64), (61, 73)], [(12, 64), (10, 73)]):
        b.line(p, WA[0], body)
    # 수염 뒤로 여민 흰 동정
    b.form(b.strand([(53, 50), (47, 61), (38, 74)], [2.2] * 3), IV[1:], 3, 0.05, INK, body, soft=1)
    # 어깨에 층층이 돋은 영지
    shelf(b, 12, 66, 9.6, 4, -8, 2, 1.3, 0.6)
    shelf(b, 12.6, 59, 11, 5, -6, 2, 3.3, 0.5)
    shelf(b, 60, 66, 9.4, 4, 9, 2, 5.2, -0.6)
    shelf(b, 56.6, 58, 13.4, 6, 7, 2, 0.9, -0.5)

    # 얼굴
    head = area((11, 34), (14, 24), (30, 18), (46, 22), (53, 33), (51, 45), (42, 54), (26, 56), (14, 50), (10.6, 42))
    b.form(head, FLESH, 14, 0.12, INK)
    for x, y, rx, ry in ((12.6, 43, 2.4, 2), (38, 44, 4.4, 2.2)):
        b.fill(oval(x, y, rx, ry), ROSE[2], head)
    # 귀와 귀밑머리
    lock(b, [(47.6, 40), (47.6, 49), (42, 60)], [2.4, 3, 0.6], IV[0], 0.02)
    b.form(oval(49, 39.6, 4.2, 5.6, -8), FLESH, 4, 0.02, SK[0], soft=1)
    b.line([(47, 37), (49.6, 36), (51, 39), (49, 42)], SK[1])

    # 수염
    for dx, end, w in ((-13, 60, 3), (16, 62, 3.4), (-9, 68, 3.6), (11, 70, 4), (-5, 76, 4), (7, 78, 4.4), (1, 80, 4.8)):
        if cough and dx < -9:
            continue  # 벌린 입 왼쪽으로 끝만 비어져 나온다
        x = 27 + dx
        lock(b, [(x, 52), (x + dx * 0.05, (52 + end) / 2), (28 + dx * 0.55, end)], [w, w * 1.05, 0.6], IV[0], 0.06)

    leg = {"K": INK, "w": WHITE, "v": IV[2], "s": SK[2], "S": SK[3], "d": SK[1], "D": SK[0], "b": DI[2], "t": FF[2], "T": FF[3], "u": FF[1]}
    if cough:
        # 앞으로 내지르는 입
        m = area((12, 51, 1), (22, 50), (33, 51, 1), (32, 58), (25, 63), (15, 61))
        b.sep(m, INK)
        b.fill(m, RED[0])
        b.form(oval(24, 62.4, 6.4, 4), [ROSE[1], ROSE[2]], 3, 0.1, clip=m)
        lock(b, [(17, 50), (10, 47), (3, 40)], [2.6, 3, 0.5])
        lock(b, [(22, 50), (34, 48), (46, 46)], [2.8, 4, 0.5])
    else:
        lock(b, [(17, 50), (11, 51.6), (5.6, 57)], [2.6, 3, 0.5])
        lock(b, [(22, 50), (34, 51), (45, 59)], [2.8, 4.4, 0.5])
    # 코
    b.form(oval(19.4, 43.6, 6.6, 5.8), [*ROSE, GLOW], 6, 0.06, SK[0])
    b.px(WHITE, (16, 41), (17, 40), (17, 41))
    # 눈
    if cough:
        b.grid(29, 32, ["........KKKK", ".....KKKKKK.", "..KKKKK.....", "KKKKK.......", "..KKKKK.....", ".....KKKKKK.", "........KKKK"], leg)
        b.grid(11, 32, ["KK.....", "KKKK...", "..KKKK.", "....KKK", "..KKKK.", "KKKK...", "KK....."], leg)
        # 찔끔 난 눈물
        b.grid(41, 36, ["..u..", ".uTu.", "uTttu", "uTttu", "utttu", ".uuu."], leg)
    else:
        b.grid(28, 31, ["....ddddddd...", "..ddsssssssdd.", ".dssSSSSssssssd", "KKKKKKKKKKKKKK.", ".KwKKKKKwwwwKKK", "..wKwKKKwwwvK..", "..wKKKbbwwvd...", "...wKbbwwvd....", "....ddddddd...."], leg)
        b.grid(10, 32, ["..dddd..", ".dsSssd.", "KKKKKKKK", "KwKKKwwK", ".wwKKwvK", ".wKKbwv.", "..dddd.."], leg)
        # 눈가의 주름
        b.line([(44, 34), (46, 33)], SK[1], head)
        b.line([(44, 37), (46, 38)], SK[1], head)
    # 갓
    if cough:
        hat(b, ((36, 19.6, 3), (35, 11.8, -6), (42, 6.8, 11)))
    else:
        hat(b, ((36, 18.6, 0), (36.6, 11.8, 0), (37, 6.4, 0)))
    # 뺨을 지나 어깨까지 흐르는 흰 눈썹
    if cough:
        lock(b, [(21, 28), (14, 24), (7, 22), (3, 28), (2.6, 36)], [1.4, 2.4, 2.6, 2, 0.5])
        lock(b, [(30, 28), (39, 23), (52, 22), (61, 28), (64, 40)], [1.4, 2.8, 3.2, 2.6, 0.5])
        sprout(b, 59, 57)
        spores(b, [(15, 59, 2.8), (13, 66, 3.6), (7, 62, 4.8)])
        spores(b, [(4, 53, 2.3)])
    else:
        lock(b, [(21, 28), (14, 25), (8, 28), (5.4, 39), (6, 54)], [1.4, 2.4, 2.6, 2.2, 0.5])
        lock(b, [(29, 28), (39, 24.4), (51, 27), (56, 39), (55, 57)], [1.4, 2.8, 3.2, 2.8, 0.5])
    return b


def main() -> None:
    put("reishi", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_mushroom")


if __name__ == "__main__":
    main()
