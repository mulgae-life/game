"""join: 동료 합류. 주제 A의 첫머리(5 1 2 3)가 뛰어올라 5음에서 활짝 열린다. 한 번만 돈다."""
import sys

from kit import SR, Song

s = Song('join', bpm=118, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='field', seed=3, warm=.35, glue=.5, air=6)

piri = s.track('피리', vol=0, pan=.12, rev=.3)
piri.play(1, "5,(2) 1.(1) 2(2) 3.(1) {3}5*~(5) 쉼(1)", vel=(.62, .72))
hae = s.track('해금', vol=-2, pan=-.25, rev=.32)
hae.play(1, "쉼(3) 6,(2) 1.(1) 3*~(5) 쉼(1)", vel=.62)

yang = s.track('양금', vol=0, pan=.35, rev=.4, ring=1.0)
yang.play(1, "쉼(6) 1(1) 3(1) 5(1) 1'(2) 5'(1)", oct=0, vel=(.5, .45))
gaya = s.track('가야금', vol=-3, pan=-.35, rev=.24, ring=1.2)
gaya.play(1, "1,+5,(3) 5,,+2,(3) 1,+5,+1+3(6)", vel=.6, strum=.02)
bass = s.track('베이스', vol=-5, rev=.05)
bass.play(1, "1,,(2) 1,,.(1) 5,,,(2) 6,,,.(1) 1,,(4) 쉼(2)", vel=.62)

jang = s.track('장구', vol=-6, rev=.2)
jang.beat(1, '덩.덕쿵.덕덩!.....', vel=.66)
bell = s.track('방울', vol=-9, pan=.2, rev=.4)
bell.beat(1, '......랑', vel=.6)

# 여운까지 딱 3.0초
s.tail = 3.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/join.png')
