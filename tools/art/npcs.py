"""마을 지도에 선 여섯 사람. npcs.png/json, 48x48, 서기·숨쉬기·손짓

- 정면을 본다. 몸 중심 x=24, 신발 외곽선 y=44
- 부위마다 외곽선을 두른 뒤 뒤에서 앞으로 겹친다. 대화창 얼굴은 faces_folk.py가 맡는다
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image

from faces_folk import BULL, LIGHT, check
from heroes_field import BASE, T_BODY_F, T_SLEEVE_L, part, stack
from pix import INK, PAL, Cv, save, sheet

N = 48
REST, INHALE, WAVE = 0, 1, 2
LEG = {
    **BASE, "W": "#ffffff", **dict(zip("5678", PAL["ivory"])), **dict(zip("asdfg", PAL["steel"])), **dict(zip("wxyz", PAL["brass"])),
    **dict(zip("hijU", PAL["red"])), **dict(zip("tTcC", PAL["dirt"][:4])), **dict(zip("bnmB9", PAL["blue"])), **dict(zip("!@#$", PAL["paper"])),
    **dict(zip("lLoO", PAL["lacquer"])), **dict(zip("VRS", PAL["rose"])), "D": PAL["rock"][4], **dict(zip("><)(", [PAL["lacquer"][2], *PAL["fox"][1:]])),
}
# 글자 1~4로 적은 살갗에 입힐 털과 깃. 어두운 색에서 밝은 색 순서
GOOSE = [*PAL["ivory"][1:], "#ffffff"]
PIG = [*PAL["rose"], PAL["skin"][3]]
OX = BULL[1:]
GOAT = PAL["ivory"]
OWL = PAL["dirt"][1:5]
TURTLE = PAL["leaf"][1:]


def p(rows: Sequence[str], x: int, y: int, fur: Sequence[str], tones: str = "", line: str | None = INK) -> Cv:
    """부위 하나. tones를 주면 A B C(소매 밝음·중간·어두움) E(소맷부리)를 그 글자로 바꾼다"""
    w = max(len(r) for r in rows)
    table = str.maketrans(dict(zip("ABCE", tones)))
    return part([r.ljust(w, ".").translate(table) for r in rows], x, y, {**LEG, **dict(zip("1234", fur))}, line)


ARM_DOWN = ["ABB.", "ABBC", "ABBC", "ABBC", "BBCC", "EEEE", "3443", "2332"]
ARM_OUT = ["...AAB", "..AABB", ".AABBC", "EEBBC.", "344C..", "443...", "332..."]
ARM_UP = ["....344", "....443", "....332", "....EEE", "...ABC.", "..ABBC.", ".ABBC..", "ABBC...", "BBC...."]


def turn(rows: Sequence[str]) -> list[str]:
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".")[::-1] for r in rows]


def legs(cloth: tuple[str, str], boot: tuple[str, str, str], wrap: str | None = None) -> list[Cv]:
    """정면으로 나란히 선 두 다리"""
    out = []
    top = 35
    for x, toe in ((18, -1), (25, 1)):
        c = Cv(N, N).rect(x, top, 5, 6, LEG[cloth[0]]).rect(x + 3, top, 2, 6, LEG[cloth[1]])
        if wrap:
            for y in range(top + 2, 41):
                c.rect(x, y, 5, 1, LEG[wrap[(y - top) % 2]])
        c.rect(x, 40, 5, 4, LEG[boot[1]]).rect(x, 40, 4, 1, LEG[boot[0]]).rect(x + 4, 40, 1, 4, LEG[boot[2]]).rect(x, 43, 5, 1, LEG[boot[2]])
        c.rect(x + (5 if toe > 0 else -1), 42, 1, 2, LEG[boot[2] if toe > 0 else boot[1]])
        out.append(c.outline())
    return out


def toes(a: str, b: str, xs: tuple[int, int] = (18, 25)) -> list[Cv]:
    """치마나 도포 밑으로 나온 신발 코"""
    return [Cv(N, N).rect(x, 42, 5, 2, LEG[a]).rect(x, 43, 5, 1, LEG[b]).outline() for x in xs]


# ---------------------------------------------------------------- 문지기 거위

G_HAT = [
    "........jUUj...........",
    ".......jjqqijQ.........",
    "......jieeqqqqQ........",
    "......jerreqqqqQ.......",
    ".....qereqqzzqqQQ......",
    ".....qeeqqqyxqqQQ......",
    ".....zzzyyyyyyyxx......",
    "..reeeezzyyyyxxqqqqQ...",
    "reeeeeqqqqqqqqqqqqqQQQQ",
    ".QqqqqqqqqqqqQQQQQQQQQ.",
]
G_FACE = [
    ".22222222222211",
    ".3K344444443K2.",
    ".34KK44444KK32.",
    ".34KWK(((WKK32.",
    ".344KK(()KK332.",
    ".344((()))<332.",
    ".3(((()))))<<2.",
    ".3<KKKKKKKKK>2.",
    "...3<<<<<<>2...",
    "...y33333322x..",
    "....zyxyzyx....",
    "....3444321....",
    "....3444321....",
    "....3444321....",
]
G_GLAD = [
    ".344((()))<332.",
    ".3(((()))))<<2.",
    ".3<KhhhhhhhK>2.",
    "..3<hhSSShh>2..",
    "...3<<<<<<>2x..",
]
G_VEST = [
    "...mm84448nn...",
    "..mBmm848nnnb..",
    ".mBmmm87nnnnnb.",
    ".mBmmmn8nnnnbb.",
    ".mBmmmnnnnnnbb.",
    ".mmmmmnnnnnnbb.",
    ".xyyyyzzzyyxxw.",
    ".wxxxxyyyxxwww.",
    ".mBmmmbnnnnnbb.",
    "mBmmmnbnnnnnnbb",
    "mBmmmn.bnnnnnbb",
    "mmmmnn.bnnnnnbb",
    ".nnnnb..bnnbbb.",
]
SPEAR = ["..g..", ".gfd.", ".gfd.", "ggfds", "ggfds", "ggfds", ".gfd.", "xyzyw", ".jij.", "jjiih", ".jiih", "..ih."]


def spear(x: int, y: int) -> Cv:
    c = Cv(N, N).rect(x + 1, y + 7, 1, 44 - y - 7, LEG["C"]).rect(x + 2, y + 7, 1, 44 - y - 7, LEG["T"]).outline()
    c.paste(p(SPEAR, x, y, GOOSE), 0, 0)
    return c


def npc_guard(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    red = "jiiq"
    free = p(ARM_UP, 29, 19, GOOSE, red) if f == WAVE else p(turn(ARM_DOWN), 30, 27 + d, GOOSE, "hiiq")
    head = G_FACE[:5] + G_GLAD + G_FACE[10:] if f == WAVE else G_FACE
    return stack(*legs(("7", "6"), ("(", ")", "<")), p(G_VEST, 17, 26 + d, GOOSE), free, spear(9, 3 + d), p(ARM_OUT, 10, 27 + d, GOOSE, red),
                 p(head, 17, 13 + d, GOOSE), p(G_HAT, 13, 3 + d, GOOSE))


# ---------------------------------------------------------------- 주모 돼지

J_HEAD = [
    "....8888777....",
    "..88888877766..",
    ".8878888877766.",
    ".8788888777766.",
    "888788877777665",
    "88mmmmmmmmnnn65",
    ".3443333333322.",
    ".34KK33333KK32.",
    ".33WK33333WK32.",
    ".33KK22222KK32.",
    ".3323322222232.",
    ".33232K2K22232.",
    ".3322222221232.",
    ".3K332222133K2.",
    "..3KKhhhhhKK2..",
    "...33KhShK32...",
    "....2333322....",
]
J_GLAD = [
    ".33KKK333KKK32.",
    ".3K333K3K333K2.",
    ".3333222223332.",
    ".3323322222232.",
    ".33232K2K22232.",
    ".3322222221232.",
    ".3KK3222213KK2.",
    "..KWWWWWWWWK2..",
    "..3KhhSSShK32..",
    "...33KKKKK22...",
]
J_EAR = ["..333.", ".34433", "344333", "343332", "333322", "33322.", "3322..", "322...", "22...."]
J_BODY = [
    ".....zh8338hy.....",
    "....zzyh88hyyx....",
    "...zzyyyhhyyyxx...",
    "...zzyyyhjyyyxx...",
    "...zyyyyhjhyyxx...",
    "...777777jh7766...",
    "...VV888h7hh6hh...",
    "..VRV888h7h76hhh..",
    "..VRV8888hh766hhh.",
    ".VRVV88887h766hhh.",
    ".VRVV888877766hhh.",
    ".VRVVV88877766hhhh",
    "VRRVVV88777766hhhh",
    "VRVVVV88777766hhhh",
    "VRVVVVV877766hhhhh",
    "VRVVVVhVVhhhhhhhhh",
    "VVVVhVVVhhhhhhhhhh",
    ".hhhhhhhhhhhhhhhh.",
]
LADLE = ["..$$$#..", ".$tttt#.", "$tttTTt@", "$#tttt@!", ".##@@@!.", "..@@!!..", "...cT...", "...cT...", "...cT...", "...cT...", "...cT...", "...cT...", "...Tt..."]


def npc_jumo(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    sleeve = "zyxi"
    if f == WAVE:
        head = J_HEAD[:7] + J_GLAD
        near = [p(LADLE, 33, 5, PIG), p(ARM_UP, 31, 16, PIG, sleeve)]
    else:
        head = J_HEAD
        near = [p(LADLE, 32, 19 + d, PIG), p(turn(ARM_OUT), 31, 26 + d, PIG, "yyxi")]
    knot = p(["..78.", ".7887", "887..", ".7..."], 11, 19 + d, PIG)
    return stack(*toes("8", "6"), knot, p(J_BODY, 15, 24, PIG), *near, p(ARM_DOWN, 14, 25 + d, PIG, sleeve),
                 p(head, 17, 8 + d, PIG), p(J_EAR, 12, 9 + d, PIG), p(turn(J_EAR), 31, 9 + d, [PIG[0], PIG[1], PIG[2], PIG[2]]))


# ---------------------------------------------------------------- 대장장이 황소

S_HEAD = [
    ".....ooLol.....",
    "...oOooLooLl...",
    "..oOooLLoLLll..",
    ".UUjjooLjiiihh.",
    "Ujjjjjojiiiihhh",
    ".3qqq44433qqq2.",
    ".34KKq444qKK32.",
    ".34WK34443WK32.",
    ".3344444444332.",
    ".2$$qqqqqqq#@2.",
    ".$$$KKqqqKK##@.",
    ".$$$#y#q#y##@@.",
    ".$$##yyyyy##@@.",
    "..$KKKKKKKKK@..",
    "...##@@@@@!!...",
]
S_GLAD = [
    ".3qqq44433qqq2.",
    ".34KKK444KKK32.",
    ".3K444K4K444K2.",
]
S_GRIN = ["..KWWWWWWWWWK..", "...KKKKKKKKK..."]
S_HORN = ["8.....", "88....", "887...", ".887..", ".88777", "..7766"]
S_EAR = [".333..", "3R4433", ".RR332", "..22.."]
S_BODY = [
    "..3CT34443cTt2..",
    ".34cT78877cTt32.",
    ".34CTT777TTTt32.",
    ".34CccTTTTTTt32.",
    "..CCcccTTTTtt2..",
    "..CcccTTTTTtt...",
    "..oooLLLLLlll...",
    "..CCcccTTTTtt...",
    "..CcccTTTTTtt...",
    "..CcczxTTTTtt...",
    "..CccccTTTTtt...",
    "..CcccTTTTTtt...",
    "..ccccTTTTttt...",
    "..tttttttttt....",
]
# 손끝은 굽이다
S_ARM = ["3443.", "34433", "34432", "34432", "23321", "qeqqQ", "3443.", "qqQQ."]
S_ARM_OUT = ["...3443", "..34433", ".344332", "qe4332.", "3442...", "443....", "qqQ...."]
S_ARM_UP = ["....qqQ.", "....443.", "....332.", "....qeqQ", "...3443.", "..34432.", ".34432..", "34432...", "3432...."]
HAMMER = ["dfggfffds", "dffffffds", "sddddddsa", "assssssaa", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...Tt...."]


def npc_smith(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    if f == WAVE:
        head = S_HEAD[:5] + S_GLAD + S_HEAD[8:13] + S_GRIN
        near = [p(HAMMER, 32, 4, OX), p(S_ARM_UP, 30, 16, OX)]
    else:
        head = S_HEAD
        near = [p(HAMMER, 31, 18 + d, OX), p(turn(S_ARM_OUT), 30, 24 + d, OX)]
    return stack(*legs(("e", "q"), ("e", "q", "Q")), p(S_BODY, 16, 23 + d, OX), p(turn(S_HORN), 31, 6 + d, OX), p(turn(S_EAR), 31, 14 + d, [OX[0], *OX[:3]]),
                 *near, p(S_ARM, 14, 24 + d, OX), p(S_HORN, 12, 6 + d, OX), p(S_EAR, 12, 14 + d, OX), p(head, 17, 9 + d, OX))


# ---------------------------------------------------------------- 훈장 염소

T_HAT = [
    "..........q..........",
    "......q..qeq..Q......",
    "......qeeeqqqQQ......",
    "......qeeqKqqQQ......",
    ".q....qeKKrKKQQ....Q.",
    ".eq..KKKqrqqKKKK..QQ.",
    "..eeeeeqrqqqqqqqQQQ..",
    "..qeKeKeqqKqKqQKQQQ..",
    "...eeKeKqKqKqQKQQQ...",
    "...rrrreeeeeeeqqqq...",
    "...QQQQQQQQQQQQQQQ...",
]
T_FACE = [
    ".3344444444322.",
    ".3111144411112.",
    ".3441144411432.",
    ".34KKK444KKK32.",
    ".34yKK444yKK32.",
    ".34zyy444zyy32.",
    "...344SSS4332..",
    "...3444R44332..",
    "...34KKKKK32...",
    "...8878887776..",
    "...7887888776..",
    "....88788776...",
    "....78788766...",
    ".....8878766...",
    ".....788776....",
    "......8876.....",
    "......776......",
]
T_GLAD = [
    ".3111344431112.",
    ".34KKK444KKK32.",
    ".3K444K4K444K2.",
    ".3444444444332.",
    ".3SS4444444SS2.",
]
T_EAR = ["..3333.", ".34S443", "34SR32.", "3SR2...", "332...."]
ROBE = str.maketrans({"8": "g", "7": "9", "6": "B", "5": "m", "j": "q", "h": "Q", "g": "Q"})
CLASP = [
    "..gg9....9BB..",
    ".ggg99..99BBB.",
    "gg999999999BBm",
    "gg9999Qq999BBm",
    "g99999Qq9999Bm",
    "qqqqqqQqqqqqqQ",
    "..222....111..",
]
FINGER = ["......4..", "......4..", ".....344.", ".....443.", "....qqqqQ", "...g999Bm", "..gg99BBm", ".gg99BBm.", "gg99BBm..", "g99BBm...", "9BB......"]
BOOK = ["mmmmmmm", "mB888mn", "mB8Q8mn", "mB8Q8mn", "mB888mn", "mBmmmnn", "nnnnnnn", "8787878"]


def npc_teacher(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    body = p([r.translate(ROBE) for r in T_BODY_F[0]], 15, 24, GOAT)
    ears = [p(T_EAR, 11, 16 + d, GOAT), p(turn(T_EAR), 31, 16 + d, [GOAT[0], GOAT[0], *GOAT[1:3]])]
    if f == WAVE:
        arms = [*ears, p(FINGER, 30, 17, GOAT), p([r.translate(ROBE) for r in T_SLEEVE_L], 14, 25, GOAT), p(BOOK, 12, 30, GOAT), p(["34", "44", "33"], 18, 33, GOAT)]
        head = T_FACE[:1] + T_GLAD + T_FACE[6:]
    else:
        arms = [p(CLASP, 17, 28 + d, GOAT), *ears]
        head = T_FACE
    return stack(*toes("q", "Q"), body, *arms, p(head, 17, 15 + d, GOAT), p(T_HAT, 14, 4 + d, GOAT))


# ---------------------------------------------------------------- 운영자 부엉이

O_HEAD = [
    "..C...C...c...T..",
    ".CC..CCc.cc..cTT.",
    "CCc.CCCcccc..cTt.",
    "cCCcCCCCcccccTTt.",
    ".cCCC4CCCCccTTt..",
    ".CCCTCCCTCCccTTt.",
    ".C$$$$CCC####cTt.",
    "C$qqqq$C#qqqq@Tt.",
    "C$KKKK$$#KKKK@Tt.",
    "C$zWKz$($zWKz@Tt.",
    "C$yKKy$)$yKKy@Tt.",
    "C$!DD!()<!DD!@Tt.",
    "c$$$$$$<@$##@@Tt.",
    ".c$$#####@@@@Tt..",
    "..cT@@@@@@@@Tt...",
    "...tTTTTTTTtt....",
]
O_GLAD = [
    "C$$qq$$C##qq#@Tt.",
    "C$$KK$$$##KK#@Tt.",
    "C$K$$K$($K##K@Tt.",
    "C$$$$$())$##@@Tt.",
    "C$SDDS<<<SDDS@Tt.",
    "c$$$$$hSh$##@@Tt.",
    ".c$$###<<@@@@Tt..",
]
# 삐친 귀깃. 한쪽이 더 헝클어졌다
O_TUFT_L = ["C......", "CCC....", "C4CC...", ".C4CCc.", ".CCCCcc", ".CCCccc", "..CCccc"]
O_TUFT_R = [".....T.", "..cTT..", ".ccTTt.", "cccTTtt", "ccTTtt.", "ccTTt.."]
O_TAG = [
    "nnnnnnnnnnnnnn",
    "nnWWWnnnWnnnWn",
    "nWnnnWnWnWnWWn",
    "nnWWWnnWnWnnWn",
    "nnnnnnnnWnnWWn",
    "nWWWWWnnnnnnWn",
    "nnnWnnnnnWWnnn",
    "nWnnnnnnWnnWnn",
    "nWWWWWnnnWWnnn",
    "nnnnnnnnnnnnnn",
]
O_CUP = ["mmn", "mBnb", "mnnb", "mnbb", ".bb."]
O_SLEEVE_L = ["..887", ".8887", ".8877", ".8877", ".8876", "88876", "88776", "87766", ".344.", ".2.3."]
O_SLEEVE_R = ["776..", "7776.", "6776.", "6776.", "6776.", "67766", "67766", "66665", ".344.", ".2.3."]
# 깃 끝이 벌어진 날개
O_HELLO = ["...4..4.4", "...44.4.4", "....44444", "....34443", ".....332.", "...887777", "..8877766", ".88777766", "88777766.", "8777666..", "77766....", "666......"]


def npc_gm(f: int) -> Cv:
    """소매를 몸에 붙이고 뻣뻣하게 선다. 발끝은 안으로 모인다"""
    d = 1 if f == INHALE else 0
    body = [r.replace("j", "6").replace("h", "5") for r in T_BODY_F[0]]
    right = p(O_HELLO, 29, 14, OWL) if f == WAVE else p(O_SLEEVE_R, 30, 25 + d, OWL)
    head = O_HEAD[:7] + O_GLAD + O_HEAD[14:] if f == WAVE else O_HEAD
    return stack(*toes("q", "Q", (19, 24)), p(body, 15, 24, OWL), right, p(O_SLEEVE_L, 13, 25 + d, OWL),
                 p(O_CUP, 16, 22 + d, OWL), p(turn(O_CUP), 28, 22 + d, OWL),
                 Cv(N, N).line([(20, 25 + d), (24, 29 + d), (28, 25 + d)], LEG["n"]),
                 p(O_TAG, 17, 28 + d, OWL, line=None), p(O_TUFT_L, 14, 5 + d, OWL), p(O_TUFT_R, 27, 5 + d, OWL), p(head, 16, 8 + d, OWL))


# ---------------------------------------------------------------- 떠돌이 장수 거북

P_HAT = [
    "......#$$##@.....",
    ".....#$$###@@....",
    "....#$$####@@!...",
    "....$$#####@@!...",
    "....jjiiiiiihh...",
    "..#$$$#####@@@!..",
    "#$$$$####@@@@@@!!",
    ".@!!!!!!!!!!!!!!.",
]
P_FACE = [
    ".3334444433322.",
    ".3444444444332.",
    ".3444444444332.",
    ".34KKK444KKK32.",
    ".3K444K4K444K2.",
    ".34444K4K44432.",
    ".2K444444444K2.",
    "..2KKKKKKKKK2..",
    "..22333333221..",
    "...222222211...",
]
P_GLAD = [
    ".2KKKKKKKKKKK2.",
    "..2KhhhhhhhK2..",
    "..22KhSSShK1...",
    "...22KKKKK1....",
]
P_BODY = [
    "...#$8444877!..",
    "..#$oL848Loo@..",
    ".#$$#oL8Lo#@@!.",
    ".#$##$oLo##@@!.",
    ".#$###Loo##@@!.",
    ".###$oL@oo#@@!.",
    ".mmmmmBmmnnnnb.",
    ".nnnnnmnnnbbbb.",
    ".#$###@###@@!!.",
    ".#$###@####@@!.",
    "#$####@####@@!!",
    "##@@@@!@@@@@!!!",
]
GOURD = ["..t..", "..T..", ".oLl.", ".oLl.", "..l..", ".oLl.", "oOLLl", "oOLLl", ".lll."]
POUCH = ["..T..", "..T..", ".zyx.", "..i..", ".jii.", "jjiih", "jiihh", ".hhh."]
# 파는 물건: 푸른 무늬 백자 병
BOTTLE = ["..iih.", "..87..", "..87..", ".8877.", "888776", "8mB8m6", "8BmmB6", "888776", ".7766."]


def shell(d: int) -> Cv:
    """봇짐을 겸하는 등딱지. 돗자리와 호리병, 주머니를 매달았다"""
    c = Cv(N, N)
    cx, cy, rx, ry = 24, 19, 17.8, 15.8
    ramp = PAL["dirt"][:5]
    # 판의 가운데. 가장 가까운 두 판에서 비슷하게 먼 자리가 판 사이의 금이다
    plates = [(24, 6), (15, 9), (33, 9), (11, 18), (37, 18), (12, 27), (36, 27)]
    for y in range(N):
        for x in range(N):
            nx, ny = (x - cx) / rx, (y - cy - d) / ry
            r = nx * nx + ny * ny
            if r > 1:
                continue
            lam = float(nx * LIGHT[0] + ny * LIGHT[1] + math.sqrt(1 - r) * LIGHT[2])
            tone = 1 + sum(lam > k for k in (0.05, 0.55))
            near = sorted((math.hypot(x - a, y - d - b), a, b) for a, b in plates)
            (first, a, b), second = near[0], near[1][0]
            rim = r > 0.77
            if second - first < 1.1 or 0.7 < r <= 0.77:
                tone = 0
            elif rim or (x - a) + (y - d - b) < -1:
                tone += 1
            c.px(x, y, ramp[tone])
    c.outline()
    roll = Cv(N, N).rect(5, 31 + d, 38, 5, LEG["#"]).rect(5, 31 + d, 38, 1, LEG["$"]).rect(5, 34 + d, 38, 2, LEG["!"])
    for x in (8, 38):
        roll.rect(x, 31 + d, 2, 5, LEG["i"])
    c.paste(roll.outline(), 0, 0)
    c.paste(p(GOURD, 38, 21 + d, TURTLE), 0, 0)
    c.paste(p(POUCH, 4, 21 + d, TURTLE), 0, 0)
    return c


def npc_peddler(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    cloth = "$#@8"
    if f == WAVE:
        head = P_FACE[:6] + P_GLAD
        right = [p(ARM_UP, 29, 17, TURTLE, cloth)]
    else:
        head = P_FACE
        right = [p(turn(ARM_DOWN), 31, 25 + d, TURTLE, "@##8")]
    stick = Cv(N, N).rect(11, 16 + d, 1, 28 - d, LEG["C"]).rect(12, 16 + d, 1, 28 - d, LEG["T"]).outline()
    ball = p([".88.", "8877", "8776", ".66."], 16, 9 + d, TURTLE)
    ball2 = p([".87.", "8776", "7766", ".65."], 29, 9 + d, TURTLE)
    goods = [p(BOTTLE, 32, 8, TURTLE)] if f == WAVE else []
    return stack(shell(d), *legs(("7", "6"), ("$", "#", "!"), wrap="76"), *right, p(P_BODY, 17, 24 + d, TURTLE), stick,
                 p(ARM_OUT, 10, 25 + d, TURTLE, cloth), p(head, 17, 14 + d, TURTLE), p(P_HAT, 16, 7 + d, TURTLE), ball, ball2, *goods)


# ---------------------------------------------------------------- 실행

NPCS: list[tuple[str, Callable[[int], Cv]]] = [
    ("guard", npc_guard), ("jumo", npc_jumo), ("smith", npc_smith),
    ("teacher", npc_teacher), ("gm", npc_gm), ("peddler", npc_peddler),
]


def npc_sheet() -> Image.Image:
    return sheet([[draw(f) for f in (REST, INHALE, WAVE)] for _, draw in NPCS], N, N)


def check_npcs(im: Image.Image) -> None:
    """발바닥 높이와 가장자리 잘림"""
    a = np.asarray(im)[:, :, 3] > 0
    for j, (who, _) in enumerate(NPCS):
        for i in range(3):
            c = a[j * N:(j + 1) * N, i * N:(i + 1) * N]
            ys, xs = np.nonzero(c)
            assert ys.max() == 44, f"npcs {who} {i}: 발바닥 y={ys.max()}"
            assert ys.min() > 0 and xs.min() > 0 and xs.max() < N - 1, f"npcs {who} {i}: 가장자리에 닿음"


def main() -> None:
    im = npc_sheet()
    check(im, (N * 3, N * len(NPCS)), "npcs")
    check_npcs(im)
    save(im, "npcs.png", {who: i for i, (who, _) in enumerate(NPCS)})


if __name__ == "__main__":
    main()
