"""황소개구리의 대화창 얼굴.

실행: python3 tools/art/face_bullfrog.py [--preview 폴더]
결과: public/assets/face_bullfrog.png(72x72, 두 표정), sheets/faces_frogpond.json(표정 순서)
색과 장식은 den_frogpond.py의 몸 그림과 같다.
"""
from __future__ import annotations

import numpy as np

from faces_boss import BR, DI, IV, LE, PA, RED, WHITE, XX, YY, Bust, Mask, area, curve, grow, oval, put
from pix import INK, PAL

HIDE = LE
PAUNCH = PA
SAC = [BR[1], BR[2], BR[3], PAL["fire"][4]]
HORN = [DI[1], DI[3], PA[2], PA[3]]
ROSE = PAL["rose"]
MOODS = ("normal", "burp")


def horn(b: Bust, pts: list[tuple[float, float]], r: list[float]) -> None:
    """소뿔. 뿌리 쪽에 나이테가 있다"""
    m = b.strand(pts, r)
    b.form(m, HORN, 4, 0.06, INK, soft=1)
    s = curve(pts)
    near = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]).argmin(-1) / len(s)
    for t in (0.2, 0.34, 0.48):
        b.fill(m & (abs(near - t) < 0.03), HORN[0])


def mottle(b: Bust, m: Mask, spots: list[tuple[float, float, float]]) -> None:
    """짙은 얼룩. 명암 위에 한 단계만 누른다"""
    for x, y, r in spots:
        b.step(m & oval(x, y, r, r * 0.72), HIDE, -1)


def warts(b: Bust, m: Mask, spots: list[tuple[float, float, float]]) -> None:
    for x, y, r in spots:
        b.form(oval(x, y, r, r * 0.9), HIDE[2:], 2, 0.1, HIDE[0], clip=m, soft=1)


def bell(b: Bust, x: float, y: float) -> None:
    """목에 건 워낭"""
    b.form(oval(x, y + 8.6, 2.2, 1.8), BR[:2], 2, 0, INK, soft=1)
    m = area((x - 3.6, y - 5, 1), (x, y - 6), (x + 3.6, y - 5, 1), (x + 4.6, y + 2), (x + 6.8, y + 6.6, 1), (x, y + 7.4), (x - 6.8, y + 6.6, 1), (x - 4.6, y + 2))
    b.form(m, BR, 5, 0.06, INK, soft=2)
    b.line([(x - 5, y + 3), (x, y + 3.8), (x + 5, y + 3)], BR[0], m)


def hand(b: Bust) -> None:
    """입가를 가리는 가까운 손"""
    arm = b.strand([(63, 76), (56, 69), (47, 61)], [7, 6.4, 5])
    b.form(arm, HIDE, 7, 0.02, INK)
    mottle(b, arm, [(61, 70, 3)])
    b.form(oval(42.6, 57, 6.4, 6), HIDE, 5, 0.1, INK)
    for p in ([(43, 60), (38, 61), (34, 58.6)], [(42, 57), (36, 56.4), (32, 54)], [(42, 54), (37, 51.6), (33.6, 49)], [(44, 53), (41, 48.4), (38.6, 45)]):
        b.form(b.strand(p, [2, 1.7, 1.9]), HIDE[1:], 2, 0.16, INK, soft=1)
        x, y = p[-1]
        b.px(HIDE[4], (int(x), int(y) - 1), (int(x) - 1, int(y)))
    b.form(oval(44, 57.4, 4.6, 4.4), HIDE[1:], 5, 0.1)


def face(mood: str) -> Bust:
    b = Bust()
    burp = mood == "burp"
    # 어깨와 크림빛 가슴
    body = area((2, 74, 1), (3, 62), (12, 53), (34, 48), (58, 51), (67.6, 61), (69.4, 74, 1))
    b.form(body, HIDE, 11, -0.04)
    mottle(b, body, [(63, 63, 4), (67, 71, 3), (5, 66, 3)])
    chest = area((13, 52, 1), (34, 40), (56, 51, 1), (57, 63), (53, 76, 1), (5, 80, 1), (9.4, 62))
    b.form(chest, PAUNCH, 18, 0.04, HIDE[0], clip=body)
    # 뿔
    horn(b, [(11, 21), (5, 17), (3.6, 10), (8, 3)], [4.4, 3.9, 2.8, 0.7])
    horn(b, [(58, 22), (65, 17), (67, 10), (61.6, 2.6)], [5.4, 4.6, 3.2, 0.7])
    # 붉은 꼰 줄과 워낭
    drop = 2.4 if burp else 0  # 부푼 턱이 줄을 밀어 내린다
    rope = b.strand([(9, 49 + drop), (18, 54.4 + drop), (32, 56.4 + drop), (48, 54.4 + drop), (60, 48 + drop)], [2.3] * 5)
    b.form(rope, RED[:3], 3, 0.06, INK, soft=1)
    b.fill(rope & (XX < 22) & (YY < 51.5 + drop), RED[3])
    b.fill(rope & ((XX + YY * 0.8) % 5 < 1.2), RED[0])
    bell(b, 25, 61.6 + drop * 0.8)
    # 노란 아래턱
    if burp:
        jaw = area((6, 34), (8, 46), (15, 54.6), (27, 58), (43, 56.6), (56, 50), (64, 36), (50, 30), (14, 30))
    else:
        jaw = area((3.6, 34), (6, 42.4), (15, 49.6), (29, 52.6), (46, 51), (60, 43.4), (67, 32), (62, 28), (34, 30), (8, 29))
    b.form(jaw, SAC, 12, -0.02, INK)
    # 두툼한 위턱. 입꼬리가 볼까지 말려 올라간다
    if burp:
        lip = [(5, 36), (12, 39), (24, 39.4), (40, 39.4), (56, 37), (66, 33)]
    else:
        lip = [(2.6, 31), (6, 36.6), (15, 41.6), (28, 43.6), (45, 41.4), (59, 35), (66, 26)]
    head = area(*lip, (66.6, 27), (59, 21.6), (46, 18), (32, 20), (20, 19), (9, 23), (3.4, 28))
    b.form(head, HIDE, 14, 0.04, INK)
    # 눈두덩
    ex = ((18, 19, 9.4, 9.2), (46, 18.6, 11.6, 10.4))
    for x, y, rx, ry in ex:
        b.form(oval(x, y, rx, ry), HIDE, 8, 0.08, INK, clip=~(head & (YY > y + 4)))
        b.form(oval(x, y, rx, ry), HIDE, 8, 0.08)
    mottle(b, head, [(60, 29, 3.6), (51, 35, 3.4), (8, 31, 3), (32, 24, 3.4)])
    warts(b, head, [(33, 27, 2), (54, 32, 1.7), (8, 32, 1.7)])
    if burp:
        # 트림을 머금어 터질 듯한 두 볼
        for m, k in ((oval(57.6, 41, 11, 11.4), 11), (oval(9.5, 42.5, 7.2, 9.2), 8)):
            b.form(m, SAC, k, 0.02, INK)
            b.fill(grow(m) & ~m & jaw & ~head, BR[0])
        for x, y in ((51, 36), (52, 35), (51, 37), (5, 38), (6, 37)):
            b.px(WHITE, (x, y))
        # 오므린 입
        m = oval(24, 50, 7, 4.4)
        b.sep(grow(m), INK)
        b.fill(grow(m), SAC[0])
        b.fill(m, RED[0])
        b.form(oval(25, 53, 5, 2.4), [ROSE[1], ROSE[2]], 2, 0.1, clip=m, soft=1)
    else:
        b.line([(x, y + 1) for x, y in lip], INK)
        b.line(lip, INK)
        b.line([(x, y - 1) for x, y in lip[1:-1]], HIDE[4], head)
        # 입꼬리에 눌린 볼
        b.a[head & (XX > 66) & (YY < 28)] = 0  # 입꼬리 밖으로 삐져나온 살
        b.line([(61, 24), (65, 24.4), (66, 26)], INK, head)
        b.line([(56, 30), (60, 27.6), (61, 25)], HIDE[1], head)
    # 콧구멍과 코뚜레
    b.fill(oval(18.4, 29.6, 2, 1.5), INK)
    b.fill(oval(29.2, 29.6, 2.2, 1.5), INK)
    if burp:
        q = [(18.6, 32), (15, 35), (14.6, 39.4), (18.6, 42.4), (24, 41.6), (28, 38), (29, 32)]
    else:
        q = [(18.6, 32), (16, 37), (18.6, 42), (24, 44), (29.4, 42), (32, 37), (29, 32)]
    b.form(b.strand(q, [1.7] * 7), BR[1:], 2, 0.1, INK, soft=1)
    # 눈
    leg = {"K": INK, "y": BR[3], "o": BR[2], "w": WHITE, "d": HIDE[0], "h": HIDE[4]}
    if burp:
        b.grid(38, 18, ["KK...........KK", "KKKKK.....KKKKK", ".dKKKKKKKKKKKd.", "..yyyKKKKyyyo..", "...ddddddddd..."], leg)
        b.grid(11, 18, ["KK........KK", "KKKK....KKKK", ".dKKKKKKKKd.", "..yyKKKyyo..", "...dddddd..."], leg)
        brows = (([(37, 10), (44, 7), (51, 8.6), (57, 14)], [1, 2.4, 2.6, 0.8]), ([(26, 10), (21, 8), (14, 9.6), (9, 14)], [1, 2.2, 2.3, 0.7]))
    else:
        b.grid(38, 18, ["KKKKKKKKKKKKKKK", "KyyKKKKKyyyyyoK", ".KywKKKKyyyyoK.", ".doyKKKyyyyod..", "..dooyyyyyod...", "...dddddddd...."], leg)
        b.grid(11, 18, ["KKKKKKKKKKKK", "KyKKKKyyyyoK", "KywKKKyyyyoK", ".doKKyyyyod.", "..doyyyood..", "...dddddd..."], leg)
        brows = (([(37, 12), (43, 7.6), (51, 7.4), (58, 13)], [1.2, 2.6, 2.6, 0.8]), ([(26, 12), (21, 8.6), (14, 8.6), (9, 13)], [1.2, 2.3, 2.3, 0.7]))
    # 흰 눈썹
    for p, r in brows:
        b.form(b.strand(p, r), IV[1:], 3, 0.08, INK, soft=1)
    if burp:
        hand(b)
        # 새어 나온 트림. 어깨와 섞이지 않게 민트색으로 칠한다
        for x, y, r in ((12, 54, 2.8), (4.6, 55, 3.8)):
            b.form(oval(x, y, r, r * 0.86), [PAL["teal"][3], PAL["heal"][3], WHITE], 3, 0, INK, soft=1)
    return b


def main() -> None:
    put("bullfrog", [(m, lambda m=m: face(m)) for m in MOODS], book="faces_frogpond")


if __name__ == "__main__":
    main()
