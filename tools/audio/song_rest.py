"""rest: 주막에서 쉼. 주제 A의 끝 두 마디를 자장가처럼. 한 번만 돈다."""
import sys

from kit import SR, Song

s = Song('rest', bpm=78, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='hall', seed=9, warm=.4, glue=.4, air=9)

dae = s.track('대금', vol=0, pan=.1, rev=.42)
dae.play(1, "3/(2) 2(1) 1(2) 6,(1) 1~(5) 쉼(1)", vel=(.6, .5))

gaya = s.track('가야금', vol=-2, pan=-.2, rev=.36, ring=1.5)
gaya.play(1, "6,,(1) 3,(1) 6,(1) 5,,(1) 2,(1) 5,(1) 1,+5,+1+3(6)", vel=(.55, .5), strum=.05)

yang = s.track('양금', vol=-1, pan=.35, rev=.6, ring=1.0)
yang.play(1, "쉼(7) 5(1) 1'(1) 3'(3)", vel=(.45, .32))

pad = s.track('패드', vol=-14, rev=.5)
pad.play(1, "3,+6,(3) 2,+5,(3) 1,+3,+5,(5) 쉼(1)", vel=.5)

# 여운까지 딱 4.0초
s.tail = 4.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/rest.png')
