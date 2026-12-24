"""gate: 하늘문이 열림(6초). 큰북과 돌 갈리는 소리 → 범종 → 주제 B의 첫 세 음(5 6 1')이 솟고 2'에서 열린 채로 멎는다."""
import sys

import numpy as np

from kit import SR, Song, beomjong, bp, fade, noise, rng_of

s = Song('gate', bpm=80, meter='12/8', key='D', mode='장', loop=None, lufs=-17, reverb='temple', seed=77, warm=.35, glue=.7, air=5)
E = .25  # 8분음표 길이(초)

s.track('큰북', vol=-5, rev=.35).beat(1, '둥.두두두두둥!', vel=.8)
s.track('징', vol=0, pan=-.15, rev=.5, tune=38).beat(1, '........징', vel=.7)
s.track('범종', vol=-2, rev=.45).add(1, beomjong('종', .85, tune=38, sec=5), pos=8)

# 돌문이 갈리며 열린다: 낮은 잡음이 덜컥거리며 커지다가 문이 다 열리는 순간 멎는다
n = int(2.05 * SR)
u = np.linspace(0, 1, n)
r = rng_of('돌문')
jerk = .55 + .45 * np.abs(np.sin(2 * np.pi * (5 * u + 4 * u ** 2))) ** 3
stone = (bp(r.standard_normal(n), 90, 420, 1) * 1.0 + bp(r.standard_normal(n), 500, 1500, 1) * .35 * jerk) * jerk * u ** 1.3
s.track('북', vol=3, rev=.4, name='돌문').add(1, fade(stone, .05, .08) * .30)
# 틈으로 새어 나오는 바람과 빛
m = int(4.6 * SR)
v = np.linspace(0, 1, m)
gust = bp(noise(m / SR + .01, rng_of('빛'))[:m], 700, 3200, 1) * np.sin(np.pi * v ** .55) ** 2
s.track('대금', vol=-6, pan=.3, rev=.6, name='빛').add(1, fade(gust, .1, .5) * .16, pos=4)

s.track('패드', vol=-3, rev=.55).play(1, "쉼(2) 6,,+3,+6,(6) 4,,+1,+5,(4) | 1,+5,+2+5(8)", vel=(.5, .85))
s.track('아쟁', vol=-3, pan=-.3, rev=.35).play(1, "6,,/(8) 4,,(4) | 1,(8)", vel=(.45, .75))
s.track('양금', vol=-3, pan=.35, rev=.55, echo=.15, ring=2.5).play(1, "쉼(8) 5,(.5) 1(.5) 2(.5) 3(.5) 5(.5) 6(.5) 1'(.5) 2'(.5) | [f] 2'+5'(2) 5(1) 1'(1) 2'(1) 5'(3)", vel=(.5, .7))
s.track('태평소', vol=1, pan=.08, rev=.6).play(1, "쉼(8) 5(1) 6(1) 1'(2) | 2'~(8)", vel=(.6, .72))
s.track('대금', vol=1, pan=-.12, rev=.6).play(1, "쉼(8) 5,(1) 6,(1) 1(2) | 5~(8)", vel=(.6, .75))

s.tail = 6.0 - max(e.at + len(e.x) for t in s.tracks for e in t.events) / SR  # 여운을 6초에서 거둔다

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else None  # 폴더를 주면 거기에 시험으로 쓴다
    s.lint()
    s.export(out)
    if out:
        s.draw(f'{out}/gate.png')
