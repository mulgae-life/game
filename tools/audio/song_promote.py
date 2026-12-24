"""promote: 승급(5초). 태평소와 피리가 5 6 1' → 5 6 2' → 3' 2' 1'로 한 계단씩 올라가 으뜸음에 선다. 장구가 굴려 열고 징이 받는다."""
import sys

from kit import SR, Song

s = Song('promote', bpm=119, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='hall', seed=52, glue=1.0)

s.track('태평소', vol=-1, pan=.08, rev=.35).play(1, "5*(2) 6(1) 1'(2.6) 쉼(.4) 5*(2) 6(1) 2'(2.6) 쉼(.4) | 3'*(2) 2'(1) 1'~(8) 쉼(1) |", vel=(.68, .85))
s.track('피리', vol=-5, pan=-.25, rev=.32).play(1, "3*(2) 3(1) 5(2.6) 쉼(.4) 2*(2) 3(1) 5(2.6) 쉼(.4) | 6*(2) 5(1) 5~(8) 쉼(1) |", vel=(.6, .8))
s.track('해금', vol=-4, pan=.35, rev=.35).play(1, "1*(2) 1(1) 3(2.6) 쉼(.4) 5,*(2) 6,(1) 2(2.6) 쉼(.4) | 6,*(2) 6,(1) 3~(8) 쉼(1) |", vel=(.6, .75))
s.track('쇠거문고', vol=-11, pan=-.4, rev=.15).play(1, "1,+5,+1(3) 1,+5,.(2) 1,+5,.(1) 5,,+2,+5,(3) 5,,+2,.(2) 5,,+2,.(1) | 6,,+3,+6,(3) 1,+5,+1(8)", vel=.7)
s.track('베이스', vol=-5, rev=.04).play(1, "1(3) 1.(2) 1(1) 5,(3) 5,.(2) 5,(1) | 6,(3) 1(8)", oct=-1, vel=.72)
s.track('패드', vol=-9, rev=.4).play(1, "1,+5,+1(6) 5,,+2,+5,(6) | 6,,+3,+6,(3) 1,+5,+1(8)", vel=.8)
s.track('양금', vol=-5, pan=.45, rev=.45, echo=.12, ring=2.0).play(2, "쉼(3) 1(.5) 3(.5) 5(.5) 6(.5) 1'(.5) 3'(.5) 5'(3)", vel=(.55, .8))

s.track('장구', vol=-4, pan=-.1, rev=.18).beat(1, '덩.더쿵.덕덩.더쿵덕덕 덩!.덕덩!', vel=.72)
s.track('큰북', vol=-6, rev=.25).beat(1, '둥.....둥..... 둥.두둥!', vel=.75)
s.track('꽹과리', vol=-5, pan=.3, rev=.25).beat(1, '갱.지갱.지갱.지갱지지 갱.지갱!', vel=.6)
s.track('징', vol=-3, pan=-.2, rev=.4, tune=50).beat(2, '...징', vel=.75)
s.track('방울', vol=-10, pan=.4, rev=.4).beat(2, '...랑', vel=.7)

s.tail = 5.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR  # 여운을 5초에서 거둔다

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/promote.png')
