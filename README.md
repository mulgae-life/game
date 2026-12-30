# 금수강산

괴물이 새해 첫 해를 삼켜 섣달그믐이 백 일째 끝나지 않는다. 그 괴물에게 이름을 지어 준 네 이웃이 하늘문으로 간다.
설치 없이 브라우저에서 바로 하는 무료 도트 턴제 RPG. 휴대폰과 PC에서 모두 된다.

**[지금 하기](https://mulgae-life.github.io/game/)**

![금수강산](public/assets/og.png)

![마을, 사냥터, 주인과의 싸움, 합격기](.github/screens.png)

## 하는 법

| | 휴대폰 | PC |
|---|---|---|
| 걷기 | 지도를 누르거나 끌기 | 방향키, WASD, 마우스 |
| 들르기 | 화면에 뜨는 단추 | Enter, Z, Space |
| 창 | 아래 단추 | I 인물, K 기술, J 일지, M 지도, H 설명서, Esc 설정 |
| 전투 | 적을 누르면 공격 | 1~5 명령, Q~T 자세, 방향키 대상, Enter 실행, B 가방, Z 쉬기, X 도망, C 합격기, V 지휘, G 맡기기, A 자동, F 배속, H 정보, Esc 무르기 |

- 적의 머리 위에 이번 턴에 할 일이 뜬다. 그것을 보고 자세를 고른다
- 규칙, 기술, 물건, 사냥터, 몹은 설정의 '설명서'에 모아 두었다. 기술 짜임은 서당의 연습장에서 잃는 것 없이 시험한다
- 저절로 저장된다. 첫 화면에서 로그인하면 서버에도 남아 다른 기기에서 이어 한다. 이메일은 받지 않는다
- 로그인하지 않아도 끝까지 할 수 있다. 그때는 저장이 그 브라우저에만 남고, 옮기려면 첫 화면의 캐릭터 창에서 '옮긴다'를 누른다
- 브라우저 메뉴의 '홈 화면에 추가'로 앱처럼 쓴다. 아이폰은 그렇게 해야 오래 쉬어도 저장이 지워지지 않는다

## 개발

Node 26에서 만들었다.

```bash
npm ci
npm run dev      # 개발 서버
npm test         # 규칙·자료·대본 검사
npm run build    # 타입 검사와 배포본
npm run sim      # 자동 전투로 난이도 재기. 예: VITE_SIM_N=60 VITE_SIM_DIFFICULTY=spicy npm run sim
```

`main`에 올리면 검사를 거쳐 GitHub Pages에 배포된다.

| 폴더 | 하는 일 |
|---|---|
| `src/core` | 규칙. 화면을 모른다 |
| `src/data` | 수치, 이름, 대본 |
| `src/view` | 지도와 전투 화면(Phaser) |
| `src/ui` | 창과 단추(DOM) |
| `src/audio` | 음악과 효과음 |
| `src/app` | 흐름과 저장 |
| `server` | 계정과 저장을 맡는 서버(Node, SQLite) |
| `tools/art`, `tools/audio` | 그림과 소리를 만드는 스크립트 |
| `tools/font` | 글꼴에서 자주 쓰는 글자만 추리는 스크립트 |

의존은 `app → ui, view, audio → core → data` 한 방향이다. `data`는 `core/types.ts`의 타입만 가져다 쓴다.

### 그림과 소리

모두 코드로 그리고 합성했다. Python 3.12와 numpy, scipy, Pillow, ffmpeg가 필요하다.

```bash
python3 tools/art/<이름>.py      # 그림을 다시 그린다
python3 tools/art/pack.py        # 좌표를 src/atlas.json으로 묶는다
python3 tools/art/squeeze.py     # PNG 용량을 줄인다. 픽셀은 바뀌지 않는다
python3 tools/audio/build.py     # 곡과 효과음을 다시 만든다
python3 tools/font/subset.py     # 글꼴에서 자주 쓰는 글자만 추린다. fonttools와 brotli가 더 필요하다
```

## 쓴 것

- [Phaser](https://phaser.io) (MIT)
- [갈무리 글꼴](https://github.com/quiple/galmuri) (SIL OFL 1.1). 자주 쓰는 글자만 추린 것을 함께 쓴다

원문은 [`public/licenses.txt`](public/licenses.txt)에 있다.
