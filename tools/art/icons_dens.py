"""곁 사냥터 왕의 노리개와 띠의 신이 주는 기운, 새 몹이 거는 상태의 아이콘(icons3.png).

실행: python3 tools/art/icons_dens.py [--preview 폴더]
- 노리개는 사냥터마다의 den_*.py에 있는 charm()을 모은다. 새 사냥터가 생기면 CHARMS의 맨 뒤에 붙인다
"""
from __future__ import annotations

import sys
from pathlib import Path

import den_anthill
import den_badgerden
import den_ballalley
import den_bamboo
import den_beehill
import den_bellhill
import den_belltower
import den_blankfield
import den_burntpass
import den_cabbage
import den_carpfalls
import den_centden
import den_chestnut
import den_cicadavale
import den_cliffnest
import den_cloudsea
import den_crocriver
import den_dashlane
import den_deerwood
import den_dinovale
import den_dunes
import den_flowerbed
import den_foldroom
import den_fortuneyard
import den_frogpond
import den_ginsengvale
import den_granary
import den_graveyard
import den_kitehill
import den_lanternyard
import den_longporch
import den_molehill
import den_moonmill
import den_mosquito
import den_mudflat
import den_mushroom
import den_oldhouse
import den_oldwell
import den_owlwood
import den_pinepass
import den_reedbed
import den_ricefield
import den_ricepass
import den_roostyard
import den_shrine
import den_silkhouse
import den_snakepit
import den_snowfield
import den_spiderwood
import den_testroom
import den_tigeryard
import den_trickfair
import den_watermill
import den_wolfden
import den_yarnyard
import den_yutfield
import tiger_clocktiger
from icons_new import ramp_legend, small
from pix import INK, PAL, Cv, atlas, off_palette, preview, save

P = PAL
CHARMS = {
    "honeypot": den_beehill.charm, "croaksac": den_frogpond.charm, "feeler": den_anthill.charm,
    "snailhouse": den_cabbage.charm, "storkclog": den_ricefield.charm, "stonebuddha": den_molehill.charm,
    "moltskin": den_snakepit.charm, "strawshoes": den_centden.charm, "sporebag": den_mushroom.charm,
    "wellpail": den_oldwell.charm, "roachhorn": den_granary.charm,
    "wolfcollar": den_wolfden.charm, "blossom": den_deerwood.charm, "spool": den_spiderwood.charm, "burrthorn": den_chestnut.charm,
    "pollen": den_flowerbed.charm, "eaglefeather": den_cliffnest.charm, "oldroot": den_ginsengvale.charm,
    "owleye": den_owlwood.charm, "debtpaper": den_badgerden.charm, "mantisscythe": den_bamboo.charm, "beetlehorn": den_pinepass.charm,
    "drumstick": den_cicadavale.charm, "tigerember": den_burntpass.charm,
    "hyenafang": den_graveyard.charm, "toadbelly": den_oldhouse.charm, "redstring": den_silkhouse.charm, "twofacefan": den_belltower.charm,
    "beads": den_lanternyard.charm, "torntalisman": den_shrine.charm,
    "strawtube": den_mosquito.charm, "croctear": den_crocriver.charm, "inkstone": den_mudflat.charm, "dragonscale": den_carpfalls.charm,
    "cranesleeve": den_reedbed.charm, "millwheel": den_watermill.charm,
    "lagtusk": den_blankfield.charm, "mainspring": tiger_clocktiger.charm, "tagflag": den_dinovale.charm, "snowscarf": den_snowfield.charm,
    "drycanteen": den_dunes.charm, "starchart": den_cloudsea.charm, "patchnote": den_testroom.charm,
    "pupbell": den_foldroom.charm, "tigerclaw": den_tigeryard.charm,
}
SPIRITS = {"gustcall": den_kitehill.charm, "snakebite": den_longporch.charm, "gallop": den_yutfield.charm, "fleece": den_yarnyard.charm,
           "mimicry": den_trickfair.charm, "daybreak": den_roostyard.charm, "loyal": den_ballalley.charm, "bighand": den_fortuneyard.charm,
           "skipthree": den_dashlane.charm, "cudchew": den_bellhill.charm, "longeye": den_ricepass.charm, "offbeat": den_moonmill.charm}
STATUS = {
    # 이마에 선 힘줄과 뜨거운 김
    "s_rage": ([
        "f...ff...f",
        ".f.f..f.f.",
        "..333322..",
        ".33333322.",
        "3##3322##2",
        "33w#33#w22",
        "3333333222",
        "33#w#w#w22",
        ".3#w#w#w2.",
        "..333222..",
    ], ramp_legend(P["red"], f=P["fire"][3], w="#ffffff")),
    # 벌린 입 속으로 들어가는 두 손
    "s_gulped": ([
        ".44444433.",
        "4444444433",
        "4#w#w#w#w3",
        "4########3",
        "4#h#gg#h#3",
        "4#hhgghh#3",
        "4##hhhh##3",
        "4w#whhw#w3",
        ".33333332.",
        "..333322..",
    ], {**ramp_legend(P["leaf"]), "h": P["skin"][3], "g": P["skin"][1], "w": "#ffffff", "#": INK}),
    # 실에 둘둘 감겨 눈만 보인다
    "s_wrapped": ([
        "...3333...",
        "..wwwww3..",
        ".33222233.",
        ".wwwwwwww.",
        "3########2",
        "3#y##y###2",
        "wwwwwwwww3",
        ".33222233.",
        ".wwwwwww3.",
        "..r2222...",
    ], {**ramp_legend(P["ivory"], w="#ffffff", y=P["brass"][3], r=P["red"][2]), "2": P["ivory"][1]}),
    # 과녁의 두 고리와 한가운데
    "s_marked": ([
        "...3333...",
        ".33wwww32.",
        ".3w3333w2.",
        "3w33ww33w2",
        "3w3wrrw3w2",
        "3w3wrrw2w2",
        "3w33ww22w2",
        ".3w3322w2.",
        ".32wwww22.",
        "...2222...",
    ], ramp_legend(P["red"], w="#ffffff", r=P["red"][1])),
    # 초승달과 별
    "s_moonlit": ([
        "..3333....",
        ".3332.....",
        "3332...w..",
        "332...www.",
        "332....w..",
        "332.......",
        "3332....3.",
        ".33322333.",
        "..333333..",
        "....33....",
    ], ramp_legend(P["brass"], w="#ffffff")),
    # 한가운데가 갈라진 방패
    "s_cracked": ([
        "3333#33222",
        "3333#33222",
        "33333#3222",
        "3333#33221",
        "333#333221",
        "3333##3221",
        ".3333#221.",
        ".3333#221.",
        "..333#21..",
        "...33#1...",
    ], ramp_legend(P["steel"])),
    # 눈을 질끈 감은 잿더미와 불티
    "s_sooty": ([
        "...1122...",
        ".11222221.",
        "1122222222",
        "2#22222#22",
        "22#222#222",
        "2#22222#21",
        "1222222221",
        ".12222211.",
        "f..122..f.",
        ".f..f.f...",
    ], ramp_legend(P["ivory"], f=P["fire"][2])),
    # 검은 테를 두르고 붉게 봉한 봉투
    "s_doomed": ([
        "##########",
        "#13333331#",
        "#21333312#",
        "#32133123#",
        "#331rr133#",
        "#333rr333#",
        "#33133133#",
        "#31333313#",
        "#13333332#",
        "##########",
    ], ramp_legend(P["ivory"], r=P["red"][2])),
    # 다리 여섯에 배가 둥근 빈대
    "s_mites": ([
        "..1....1..",
        "...1331...",
        "1..3##3..1",
        ".12333321.",
        "..344443..",
        "1133333311",
        "..344443..",
        "1133333311",
        "..122221..",
        ".1......1.",
    ], ramp_legend(P["lacquer"])),
    # 붉은 획을 그은 누런 부적
    "s_sealed": ([
        ".33333333.",
        ".3rrrrrr2.",
        ".333rr332.",
        ".3rrrrrr2.",
        ".3r3rr3r2.",
        ".3rrrrrr2.",
        ".333rr332.",
        ".3rr33rr2.",
        ".33333332.",
        ".22.222.2.",
    ], ramp_legend(P["brass"], r=P["red"][2])),
    # 양옆으로 고를 낸 붉은 매듭
    "s_tied": ([
        "33......33",
        "3233..3323",
        "3.32333.23",
        "3..3rr3..3",
        "3..3rr3..3",
        "3.332233.3",
        "3233..3323",
        "33.3..3.33",
        "..33..33..",
        ".33....33.",
    ], {"3": P["red"][3], "2": P["red"][2], "r": P["red"][1]}),
    # 털실 한 가닥으로 엮인 두 사람
    "s_snagged": ([
        ".ww....ww.",
        "wwww..wwww",
        "w##w..w##w",
        ".ww....ww.",
        "bbbb..yyyy",
        "b33b22y33y",
        ".bb2..2yy.",
        "..2.22.2..",
        ".2.2..2.2.",
        "2.2....2.2",
    ], {"w": P["ivory"][3], "#": INK, "b": P["blue"][3], "3": P["ivory"][1], "y": P["brass"][3], "2": P["red"][3]}),
    # 활짝 핀 다섯 꽃잎과 금빛 꽃술
    "s_blessed": ([
        "...3333...",
        "..333322..",
        "333r33r333",
        "3333yy3332",
        "333yyyy332",
        ".33yyyy32.",
        "..33yy32..",
        ".33332333.",
        "3333223333",
        ".322..223.",
    ], {"3": P["red"][3], "2": P["red"][2], "r": P["red"][1], "y": P["brass"][3]}),
    # 고개를 떨군 막대와 내리는 잿빛 줄
    "s_jinxed": ([
        "3.3.33.3.3",
        "3.3.33.3.3",
        "..2.33.2..",
        "2.........",
        "..333333.2",
        ".33333322.",
        ".3##33##2.",
        ".33333322.",
        ".33####22.",
        "..322222..",
    ], {"3": P["purple"][3], "2": P["purple"][1], "#": INK}),
    # 검은 기운 속에서 뜬 외눈
    "s_hexed": ([
        "...3....3.",
        ".3.33..33.",
        ".3323.332.",
        "3322333223",
        "3221111223",
        "31yy##yy13",
        "31yy##yy13",
        "3221111223",
        ".32222223.",
        "..333333..",
    ], ramp_legend(P["purple"], y=P["fire"][3])),
    # 줄을 그은 장부 위의 붉은 방울
    "s_owing": ([
        "333333333.",
        "3######32.",
        "333333332.",
        "3####3r32.",
        "33333rr32.",
        "3##3rrrr2.",
        "333rrwrrr.",
        "323rwrrrr.",
        "222rrrrrr.",
        "....rrrr..",
    ], ramp_legend(P["ivory"], r=P["red"][2], w="#ffffff")),
    # 눈물을 뚝뚝 흘리는 눈
    "s_beckoned": ([
        "..22222...",
        ".2222222..",
        "2wwwwwww2.",
        "wwb##bwww2",
        "wwb##bwww2",
        ".wwbbwwb..",
        "...www.bb.",
        "......bwbb",
        "......bbb3",
        ".......33.",
    ], {"2": P["steel"][2], "3": P["blue"][2], "b": P["blue"][3], "w": "#ffffff", "#": INK}),
    # 물 위로 내민 손
    "s_pinned": ([
        "...h.h....",
        ".h.h.h.h..",
        ".h.h.h.h..",
        ".hhhhhhh..",
        ".ghhhhhg..",
        "..ghhhg...",
        "bb.ghg.bbb",
        "3bbbbbbb33",
        "2333bb3332",
        ".22333322.",
    ], {"h": P["skin"][3], "g": P["skin"][1], "b": P["water"][4], "3": P["water"][3], "2": P["water"][2]}),
    # 맞물린 이빨에 물린 것
    "s_bitten": ([
        "3333333333",
        "3w33w33w33",
        "2ww2ww2ww2",
        ".wwrwwrww.",
        "..rrrrrr..",
        "..rrrrrr..",
        ".wwrwwrww.",
        "2ww2ww2ww2",
        "3w33w33w33",
        "3333333333",
    ], ramp_legend(P["teal"], w="#ffffff", r=P["red"][2])),
    # 크고 작은 콧소리
    "s_drowsy": ([
        "4444444...",
        "....44....",
        "...44.....",
        "..44......",
        ".44.......",
        "4444444...",
        "......3333",
        "........3.",
        ".......3..",
        "......3333",
    ], ramp_legend(P["blue"])),
    # 뱅뱅 도는 소용돌이
    "s_dizzy": ([
        "..333333..",
        ".33222233.",
        "332....233",
        "32.3333.23",
        "32.32.3323",
        "32.322..23",
        "332.33333.",
        ".332......",
        "..3333333.",
        "....2222..",
    ], ramp_legend(P["fire"])),
    # 여섯 갈래로 뻗은 눈꽃
    "s_chilled": ([
        "....ww....",
        ".b.wwww.b.",
        "..w.ww.w..",
        ".w.wbbw.w.",
        "wwwb33bwww",
        "wwwb33bwww",
        ".w.wbbw.w.",
        "..w.ww.w..",
        ".b.wwww.b.",
        "....ww....",
    ], {"w": "#ffffff", "b": P["water"][4], "3": P["water"][3]}),
    # 크고 작은 물방울
    "s_wet": ([
        "...b......",
        "...bb.....",
        "..bbbb....",
        ".bbwbbb...",
        ".bwbbbb.b.",
        ".bbbbb3.bb",
        "..b333.bbb",
        "......bwbb",
        "......bbb3",
        ".......33.",
    ], {"w": "#ffffff", "b": P["blue"][3], "3": P["blue"][2]}),
    # 바닥이 드러난 빈 밥그릇에서 나는 꼬르륵 소리
    "s_starved": ([
        "..r...r...",
        ".r...r....",
        "..r...r...",
        ".r...r....",
        "..........",
        "wwwwwwwwww",
        "w########3",
        "3wwwwwww33",
        ".33333333.",
        "...3333...",
    ], {"w": P["ivory"][3], "3": P["ivory"][1], "r": P["fire"][3], "#": INK}),
    # 끊어진 끈 사이로 떨어지는 구슬
    "s_unstrung": ([
        "r........r",
        "rr......rr",
        ".rr....rr.",
        "..rr..rr..",
        "...r..r...",
        "..........",
        "...333....",
        "..3w332...",
        "..33322...",
        "...222....",
    ], {"r": P["red"][3], "w": "#ffffff", "3": P["teal"][3], "2": P["teal"][2]}),
}


def check(name: str, c: Cv, size: int) -> None:
    assert (c.w, c.h) == (size, size), f"{name}: 크기 {c.w}x{c.h}"
    assert not (bad := off_palette(c.im)), f"{name}: 공용 색이 아니다 {bad}"
    assert {a for _, a in c.im.getchannel("A").getcolors()} <= {0, 255}, f"{name}: 반투명 픽셀"


def main() -> None:
    items = {f"ch_{n}": draw() for n, draw in CHARMS.items()} | {f"spirit_{n}": draw() for n, draw in SPIRITS.items()}
    tiny = {n: small(rows, lg) for n, (rows, lg) in STATUS.items()}
    for n, c in items.items():
        check(n, c, 24)
    for n, c in tiny.items():
        check(n, c, 12)
    im, pos = atlas({**items, **tiny}, 256)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        for bg in ("#4c5c2c", "#2c2420", "#d8c090"):
            preview(im, out / f"icons3_{bg[1:]}.png", 8, bg)
    save(im, "icons3.png", pos)


if __name__ == "__main__":
    main()
