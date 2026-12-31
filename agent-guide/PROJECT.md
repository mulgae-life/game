---
name: project
description: 금수강산 프로젝트 핵심 요약. 프로젝트 구조와 기술 스택 파악용.
last-updated: 2026-12-30
---

# 프로젝트 개요

> 브라우저에서 바로 하는 도트 턴제 RPG. 섣달그믐이 백 일째 끝나지 않는 동물들의 나라에서, 해를 삼킨 괴물에게 이름을 지어 준 네 이웃이 그 이름을 부르러 간다.

---

## TL;DR

| 항목 | 내용 |
|------|------|
| **프로젝트** | 금수강산 (레포 `game`). 첫 이야기의 제목은 섣달그믐 |
| **목적** | 2000년 앞뒤 한국 온라인 게임의 정서와 옆 시점 턴제 전투를 휴대폰과 PC 브라우저에서 즐기게 한다 |
| **기술 스택** | TypeScript, Phaser 4, Vite, Vitest, GitHub Pages. 계정과 저장을 보관하는 서버는 Node와 SQLite |
| **MVP 기능** | 네 직업과 동료, 턴제 전투와 합격기와 연계, 두 갈래 승급, 이야기의 사냥터 7곳과 둘레의 작은 사냥터, 결말 뒤에 열리는 열두 띠와 끝없이 내려가는 호랑이굴, 장비, 연습장, 설명서, 이야기와 결말, 저장, 로그인하면 다른 기기에서 이어 하는 계정 (모두 구현) |
| **공개 범위** | 정식 공개 전. 주소는 열려 있고 검색은 막아 두었다. 광고와 결제 없음. 붙이려면 게임물 등급분류 대상인지 먼저 확인 |
| **작업 관리** | [SESSION.md](SESSION.md)의 "다음 작업" 표 |

---

## 프로젝트 구조

```
game/
├── index.html          # 머리글과 소개, 게임을 열지 못했을 때의 안내
├── vite.config.ts      # 묶는 법, 엔진에서 빼는 코드
├── vite.server.config.ts # 서버를 한 파일로 묶는 법
├── src/
│   ├── main.ts         # 진입점
│   ├── *.ts            # 여러 층이 함께 쓰는 것. 도트 배율, 그림 좌표, 글꼴, 저장소, 설정, 서버와의 규격
│   ├── app/            # 흐름과 저장본
│   ├── core/           # 규칙. 화면을 모른다
│   │   ├── battle/     # 턴 진행, 피해, 기술, 합격기, 연계, 주인과 왕의 규칙(bosses/)
│   │   └── ai/         # 동료와 자동 전투의 판단
│   ├── data/           # 수치, 이름, 대본(story/), 곁 사냥터(dens/)
│   ├── view/           # 지도와 전투 화면(Phaser)
│   ├── ui/             # 창과 단추(DOM), 설명서의 쪽(guide/), 모양(style/)
│   ├── audio/          # 음악과 효과음
│   └── fonts/          # 자주 쓰는 글자만 추린 글꼴
├── server/             # 계정과 저장을 보관하는 서버, 켜고 놓는 스크립트
├── public/             # 그림, 소리, 라이선스 원문, 웹 앱 매니페스트, 결말 뒤부터 해 보는 판(try/)
├── tests/              # 규칙·자료·대본 검사, 난이도 측정, 옛 저장본(saves/), 서버와 맞추기(server/)
├── tools/              # 그림(art), 소리(audio), 글꼴(font)을 만드는 Python 스크립트
└── .github/            # 검사 → 빌드 → GitHub Pages 배포, README의 화면 사진
```

---

## 기술 스택

| 영역 | 기술 |
|------|------|
| 언어 | TypeScript 7 (strict) |
| 지도와 전투 화면 | Phaser 4 |
| 창과 단추 | 프레임워크 없이 DOM과 CSS |
| 빌드 | Vite 8. 지원 브라우저는 Safari 16, Chrome 111, Firefox 115부터 |
| 시험 | Vitest 5 |
| 저장 | 브라우저 localStorage. 로그인하면 서버에도 보관 |
| 서버 | Node 26의 `node:http`와 `node:sqlite`. 실행에 쓰는 바깥 꾸러미 없음 |
| 글꼴 | 갈무리 (SIL OFL 1.1) |
| 그림과 소리 제작 | Python 3.12, numpy, scipy, Pillow, ffmpeg |
| 배포 | GitHub Actions, GitHub Pages |

---

## 코드 지도

> `/start`가 세션 시작 시 읽는 파일 목록. 골격은 항상, 영역은 다음 작업과 관련될 때만 읽는다.

- `main.ts`가 글꼴과 배율을 맞추고 `Game`을 연다
- `Game`은 첫 화면에서 판(`Run`)을 고르고 저장과 입력을 맡는다
- 판 안에서는 `Walk`가 걷기를, `Fight`가 싸움을, `Story`가 장면을, `Ending`이 결말을 이끈다. 이들은 `core`의 함수로 `Run`과 `Battle`을 바꾼다
- 싸움은 `resolveRound`가 한 턴의 사건(`BattleEvent[]`)을 돌려주면 `view/battle/Replay.ts`가 화면으로 옮긴다
- 창은 `ui`의 함수가 띄우고 고른 값을 Promise로 돌려준다
- 기술, 상태, 연계, 물건, 갈래의 수치는 `data`의 표에 한 번만 적는다. 규칙, 예상 피해(`forecast`), 동료의 판단, 설명 글, 설명서가 모두 그 표를 읽는다. `tests/texts.test.ts`와 `tests/forecast.test.ts`가 어긋남을 잡는다
- 곁 사냥터는 `data/dens/`에 땅마다 한 파일로 적는다. 굴에만 있는 것은 `deep.ts`, 열두 띠는 네 마당씩 `zodiac.ts`, `zodiac2.ts`, `zodiac3.ts`에 있다. 몹과 그 기술, 왕, 노리개, 장면, 지형과 소품, 게시판의 부탁까지 한곳에 있고, 몹·층·장비·도감·부탁의 표가 거기서 읽어 간다
- 나중에 생기는 곁 사냥터에는 처음 생기는 바퀴를 `since`로 적는다. 그 바퀴부터 늘 열려 있고, 몹의 레벨과 장비의 단계도 그 바퀴부터 셈한다. 지금 생겨 있는 사냥터는 `core/run.ts`의 `madeRegions`와 `densAt`으로 묻는다
- 큰 사냥터와 층은 첫 바퀴에만 차례로 열리고, 결말 뒤에는 모두 열려 있다. 들어갈 수 있는지는 `core/run.ts`의 `unlocked`, `openRegions`, `openDens`로 묻는다. 결말 뒤에 다음 갈 곳은 `core/story.ts`의 `nextStop` 하나가 고르고, 할 일 단추와 지도가 함께 읽는다
- 결말 뒤에 주인과 왕에게 붙는 배수는 `data/mobs.ts`의 `loopLord`가 셈한다. 왕마다의 몫은 `SHARES`에 적고, 해가 가도 쌓이지 않는다. 호랑이굴에는 붙지 않는다
- 어느 땅에도 딸리지 않은 묶음(열두 띠)은 자료에 `ring`을 적고, 앞의 왕을 이겨야 열리는 곳에는 `after`를 적는다. 층은 `void` 땅에 두지만 `densIn`에는 들지 않고 `ringDens`와 `core/run.ts`의 `ringAt`으로 읽는다
- 몹의 성질과 왕의 규칙은 종류마다 코드가 하나씩 있고, 수치는 `data/traits.ts`와 `data/kings.ts`의 표에서 읽는다
- 턴 끝에 왕이 사람을 때리거나 붙드는 일은 `BossRule.dusk`에 적는다. 걸린 상태가 줄기 전이라 마비와 무적이 그대로 듣는다. 이번 턴에 누가 누구를 때렸는지는 `Battle.landed`에, 우리가 실제로 나선 차례와 한 일은 `Battle.went`에 차례대로 남는다
- 귀띔과 동료의 판단과 왕의 규칙은 같은 함수로 앞일을 셈한다. 정해 둔 명령의 차례는 `core/battle/turn.ts`의 `marchOf`, 지휘를 껐을 때 동료가 스스로 할 일은 `core/ai/index.ts`의 `followOrders`, 자동 전투의 명령은 같은 파일의 `autoOrders`(화면, `npm run sim`, 시험이 함께 쓴다), 직접 치러 나선 사람과 턴 끝에 왕이 굳는지는 `core/battle/deeds.ts`, 지휘를 꺼 두어도 물어볼 사람은 `core/battle/asked.ts`에 있다
- 띠의 신이 주는 기운은 `run.flags`의 `spirit:<기운>`에, 직업마다 고른 하나는 `heed:<기운>`에 적는다. 싸움을 열 때 고른 것만 승급의 재주와 함께 `Unit.arts`에 들어가고, 수치는 `data/classes.ts`의 `SPIRITS`에 있다
- 주인공이 결말 뒤에 하는 승급은 `data/classes.ts`의 `rise`(직업마다의 이름과 기술)와 `RISE`(느는 능력치와 자리)에 적는다. `Hero.rank`는 늘지 않고, `core/party.ts`의 `risen`이 새 기술의 숙련이 있는지로 가린다. 배운 기술은 `skillsOf`, 자리의 수는 `slotsOf`, 옷은 `dressOf`로 묻는다. 새 기술과 옷의 그림은 결말 뒤에만 받는다(`assets.ts`의 `RISE_SHEETS`)
- 재료로 만드는 장비는 `data/craft.ts`의 표에 버릇마다 몹, 사냥터, 드는 재료, 세기를 적는다. 판에는 `run.tally`의 `mat:<몹>`(재료), `made:<버릇>`(만든 날과 세기), `pin`(찜), `odd`(흰 몹)과, 넣어 둔 장비의 깃발 `kept:<글>`만 남고, 장비는 그때마다 `core/loot.ts`의 `crafted`가 셈한다. 장비 번호는 -1000 아래다. 싸움에서는 입은 버릇의 세기가 `Unit.habits`로 들어가고, 규칙과 예상과 동료의 판단이 `habitOf`로 함께 읽는다
- 그림을 새로 만들면 `python3 tools/art/pack.py`로 좌표를 `src/atlas.json`에 묶고, `python3 tools/art/squeeze.py`로 용량을 줄인다. 빠뜨리면 파일이 두 배쯤 커진다
- 곁 사냥터의 그림은 들어설 때 받는다. `Game.settleIn`이 다 받을 때까지 기다린다. 마을의 방석에 앉기만 하는 몹(`sittersHere`)은 몸 그림 한 장만 받는다
- 호랑이굴의 층은 `run.depth`가 아니라 `run.tally`의 `cave`에 적는다. `run.depth`는 그 층이 빌린 사냥터이고, 바닥과 배경과 음악과 소품이 거기서 나온다. 적의 레벨과 세기는 층이 정해 `Battle.deep`으로 넘긴다
- 굴에만 있는 사냥터는 자료에 `deep`(나오기 시작하는 층)을 적는다. 지도와 게시판에는 나오지 않는다
- 둔갑하는 왕은 싸우는 동안 `Unit.mob`이 바뀐다. 싸움을 연 왕은 `Battle.self`에 그대로 있다
- 굴에서 더 단 노리개는 `run.flags`의 `cave:wear:<사람>:<노리개>`에 적고 `Unit.strung`으로 넘긴다. 효과를 묻는 `wears`와 `charmOf`가 함께 읽는다
- 곁 이야기는 `data/tales/`에 편마다 여는 때, 단계마다의 자리와 대본, 답에 따른 보상을 적는다. 지난 단계와 고른 답은 `run.flags`에 남기고, 지금 할 수 있는 단계는 `core/tales.ts`의 `leadsOf`가 그때그때 셈한다. 지도에는 `field.spots`에 `tale` 표시가 서고, 길을 막지 않는 칸만 쓴다
- 장면은 시작할 때 조건을 한 번에 추린다. 같은 장면에서 방금 고른 답으로는 줄을 가를 수 없으므로 고른 답의 `then`에 적는다
- 동료는 같은 턴에 앞사람이 할 일을 미리 그려 보고 고른다. 규칙과 같은 함수를 부르고, `tests/foresee.test.ts`가 실제 결과와 견준다
- 첫 바퀴의 성 밖 풀밭에서는 `Fight`가 동료의 명령을 `soften`에 한 번 거른다. 처음 하는 사람이 해 볼 일을 동료가 다 해 버리지 않게 한다. 싸움의 규칙과 `npm run sim`은 이것을 모른다
- 저장은 언제나 기기가 먼저다. `cloud.ts`가 뒤따라 서버에 보내고, 서버에 닿지 않아도 게임은 그대로 이어진다. 화면은 GitHub Pages에, 계정과 저장은 서버에 있다
- `src/server.json`의 주소가 비어 있으면 계정에 관한 것이 화면에 하나도 나오지 않는다. 만들 때는 `VITE_SERVER`로 바꾼다
- 서버는 저장본의 뜻을 읽지 않고 옮기기 글을 그대로 보관한다. 저장마다 보낸 기기가 이름표를 붙이고, 서버는 보낸 쪽이 아는 이름표 다음의 것만 받는다. 견주어 정하는 규칙은 `meet.ts`의 `judge` 하나다. 두 기기에서 따로 했으면 고르게 하고, 고르지 않은 것도 서버의 지난 저장에 서른 날(많아야 스무 벌) 남긴다. 저마다 새로 만든 다른 캐릭터면 빈 칸으로 비켜 둘 다 남긴다
- 서버에 묻는 사이에 이 기기나 다른 창에서 더 했을 수 있다. 칸에 쓰기 직전에 지금 있는 것과 로그인을 다시 본다
- 창을 닫으며 보낸 저장은 답을 들을 화면이 없다. 서버가 기기마다 마지막으로 받은 저장의 이름표를 함께 알려 주고, 그 뒤로 더 한 것이 없는 기기는 묻지 않고 다른 기기의 것을 받는다
- 빈 칸에 캐릭터를 새로 놓는 길은 `Cloud.place` 하나다. 그 칸에서 앞서 보낸 것에 표시를 남겨, 같은 글을 다시 놓아도 옛 삭제나 늦은 답이 새로 놓은 것에 미치지 않는다. 새로 놓은 것은 서버가 받을 때까지 `fresh`로 남고, 서버의 것과 글이 같아도 보낸다
- 맞추기를 고치면 `tests/server/cloud.test.ts`의 섞기 시험이 지킨다. 두 기기의 세 창에서 지우고 다시 놓는 일과 늦거나 사라진 답을 섞어, 묻지 않고 사라진 캐릭터를 찾는다
- 칸은 계정마다 따로 둔다(`storage.ts`의 `lookAt`). 로그인하지 않고 하던 캐릭터는 물은 뒤에만 계정으로 옮긴다
- 크기는 기기마다 나누지 않는다. `scale.ts`의 표가 폭, 높이, 화소 밀도에서 도트와 글자의 크기를 정하고, `ui/dress.ts`가 CSS 변수로 넣고, 스타일은 그 변수와 grid로 자리를 잡는다

| 영역 | 파일 | 역할 | 등급 |
|------|------|------|------|
| 진입 | `src/main.ts` | 글꼴과 배율, 게임 열기, 멈췄을 때의 안내 | 골격 |
| 흐름 | `src/app/Game.ts` | 판 고르기, 저장, 입력 나누기, 설정 | 골격 |
| 흐름 | `src/app/host.ts` | 흐름 파일들이 함께 쓰는 것의 모양 | 골격 |
| 흐름 | `src/app/Fight.ts` | 싸움 한 번의 시작부터 보상까지 | 골격 |
| 흐름 | `src/app/{back,awake}.ts` | 휴대폰의 뒤로 가기, 하는 동안 화면 켜 두기 | 영역 |
| 상태 | `src/core/types.ts` | 규칙과 자료가 함께 쓰는 타입. 직업, 기술, 인물, 싸움, 명령, 사건 | 골격 |
| 상태 | `src/core/run.ts` | 한 판의 상태 `Run`, 층 들어가기, 보상, 쓰러짐, 다음 바퀴 | 골격 |
| 상태 | `src/core/battle/round.ts` | 싸움 시작과 한 턴 진행 | 골격 |
| 전투 규칙 | `src/core/battle/{state,turn,damage,skills,heroes,foes,combos,links}.ts` | 상태와 대상, 움직이는 차례, 피해, 기술 위력과 예상치, 아군 행동, 적의 예고와 행동, 합격기, 연계 | 영역 |
| 전투 규칙 | `src/core/battle/bosses/` | 주인마다 다른 규칙과, 왕들이 자료를 넣어 쓰는 규칙(`brood`, `swallow`, `plates`, `sky`, `suitors`, `molt`, `segments`, `regrow`, `dark`, `crowd`, `pack`, `web`, `trio`, `shuffle`, `moon`, `robber`, `duel`, `shove`, `song`, `blaze`, `feast`, `hoard`, `tie`, `turncoat`, `queue`, `hex`, `loan`, `lure`, `lesson`, `climb`, `bout`, `wheel`, `lag`, `program`, `redlight`, `avalanche`, `thirst`, `stars`, `patch`, `boast`, `guises`, `kite`, `riddle`, `yut`, `yarn`, `hands`, `tilt`, `fetch`, `oracle`, `race`, `deaf`, `toll`, `beat`). 규칙의 모양은 `rule.ts`에 있고 `round.ts`가 때마다 부른다 | 영역 |
| 전투 규칙 | `src/core/battle/quirks.ts`, `src/core/ai/tricks.ts` | 맞거나 움직인 뒤에 몹이 부리는 버릇과, 동료가 그 버릇과 기운을 헤아리는 값어치 | 영역 |
| 전투 규칙 | `src/core/ai/{foresee,view,kings,ideas,index}.ts` | 동료와 자동 전투의 판단. 앞사람이 할 일을 그려 보기, 이번 턴의 전망, 왕의 규칙에 맞서기, 할 만한 일과 그 값어치, 일행이 서로 맞추어 고르기 | 영역 |
| 전투 규칙 | `src/core/yard.ts`, `src/data/yard.ts`, `src/ui/yardWindow.ts` | 연습장. 기술과 갈래를 잃는 것 없이 시험하기 | 영역 |
| 지도 | `src/core/{field,town}.ts` | 지도 만들기, 길 찾기, 몹의 움직임, 마을 사람 | 영역 |
| 지도 | `src/app/Walk.ts`, `src/view/FieldScene.ts` | 부딪히거나 누른 것마다 할 일, 지도 그리기 | 영역 |
| 호랑이굴 | `src/core/{cave,room}.ts`, `src/data/cave.ts`, `src/data/story/cave.ts`, `src/ui/caveWindow.ts` | 내려가기와 다시 시작하는 층, 노리개 여러 개 달기, 길 셋이 갈라지는 방, 층마다의 세기와 길 끝의 것, 장면, 채비 창 | 영역 |
| 길동무 | `src/core/battle/buddy.ts`, `src/data/{buddies,helps}.ts`, `src/ui/buddyWindow.ts` | 떡을 건네 사귀기와 따라올 확률, 뛰어들어 거드는 일, 몹마다의 버릇, 정의 단계, 고르는 창 | 영역 |
| 성장 | `src/core/{party,loot,market,deeds}.ts` | 능력치와 승급, 장비, 가게, 의뢰와 기록 | 영역 |
| 재료와 장비 | `src/core/craft.ts`, `src/data/craft.ts`, `src/ui/wallWindow.ts` | 결말 뒤에 몹의 재료를 모으고, 버릇이 깃든 장비를 만들고 키우기, 벗은 장비를 넣어 두기, 대장간의 벽과 갈아입는 창 | 영역 |
| 이야기 | `src/core/story.ts`, `src/data/story/` | 언제 어떤 장면을 틀지, 그믐이 며칠째인지, 옛 이야기로 하던 판에 앞일을 알려 주기, 대본. `road.ts`가 길의 장면, `mates.ts`가 동료, `summit.ts`가 하늘문과 결말, `village.ts`가 마을, `zodiac.ts`가 열두 띠의 마을 장면 | 영역 |
| 곁 이야기 | `src/core/tales.ts`, `src/data/tales/`, `src/ui/taleWindow.ts` | 여는 때와 단계, 표시를 세울 칸, 보상, 대본 열두 편, 노리개와 하나뿐인 장비, 새 이웃, 가게와 이야기 가운데 고르는 창 | 영역 |
| 이야기 | `src/app/{Story,Ending,countdown}.ts`, `src/ui/{Talk,creditsScreen}.ts` | 장면과 결말의 연출 | 영역 |
| 화면 바탕 | `src/view/{Stage,BootScene,Captions}.ts` | 캔버스 하나와 장면 바꾸기, 그림 불러오기와 등록, 지도 위의 이름과 말 | 영역 |
| 화면 바탕 | `src/ui/{dress,Stick,fingers}.ts` | 화면과 설정에 맞춰 도트와 글자 크기를 CSS 변수로 넣기, 방향 스틱, 스틱을 잡은 채 다른 손가락으로 단추 누르기 | 영역 |
| 첫 화면 | `src/ui/{titleScreen,TitleArt}.ts` | 첫 화면의 단추와 배경 그림 | 영역 |
| 전투 화면 | `src/view/BattleScene.ts`, `src/view/battle/` | 사건 재생(`Replay`), 인물(`Fighter`), 효과(`Effects`), 화면의 크기에서 정하는 설 자리(`stand`), 머리 위 예고를 겹치지 않게 놓는 자리(`tags`) | 영역 |
| 전투 화면 | `src/ui/{BattlePanel,advice,Momentum,BossBar,PartyBar}.ts` | 명령판, 귀띔, 기세, 체력 표시 | 영역 |
| 창 | `src/ui/{Shell,window,dom}.ts`, `src/ui/*Window*.ts`, `src/ui/style/` | 화면 뼈대, 창과 단추의 공통 동작, 창마다의 내용 | 영역 |
| 설명서 | `src/ui/guideWindow.ts`, `src/ui/guide/` | 설명서의 장과 쪽. 수치와 이름은 자료에서 읽어 그린다 | 영역 |
| 설명서 | `src/ui/{infoWindow,skillText,worldMap}.ts` | 싸우는 동안의 정보 창, 기술 설명, 사냥터 지도 그림 | 영역 |
| 저장 | `src/app/{storage,transfer}.ts`, `src/{store,settings}.ts` | 저장본 검사, 글로 옮기기, 브라우저 저장소, 설정 | 영역 |
| 계정과 보관 | `src/net.ts`, `src/home.ts`, `src/server.json` | 화면과 서버가 함께 읽는 규격, 서버의 주소 | 영역 |
| 계정과 보관 | `src/app/{cloud,meet,AccountDesk}.ts`, `src/ui/accountWindows.ts` | 서버와 말하고 맞추기, 견주는 규칙, 계정 창의 차례와 내용 | 영역 |
| 서버 | `server/{main,http,accounts,saves,db,keep,tool}.ts` | 켜기, 길과 횟수 제한, 계정과 세션, 저장과 지난 저장, 표, 백업과 되돌리기, 손으로 돌보는 일 | 영역 |
| 소리 | `src/audio/Sound.ts` | 곡과 효과음 | 영역 |
| 자료 | `src/data/*.ts` | 직업과 갈래와 짜임, 기술, 상태, 연계, 몹, 층, 장비, 물건, 의뢰의 이름과 수치. `curve.ts`는 레벨에 따른 몹의 힘, `fill.ts`는 설명 글에 수치 채우기 | 영역 |
| 자료 | `src/data/honors.ts` | 열두 띠를 마친 뒤 마을의 방석에 앉는 이웃의 차례와 말 | 영역 |
| 자료 | `src/data/dens/`, `src/data/{traits,kings}.ts` | 곁 사냥터. `def.ts`가 자료의 모양, `index.ts`가 모으기, 나머지는 땅과 묶음마다 나눈 파일. 성질과 왕의 규칙의 수치 | 영역 |
| 바탕 | `src/{scale,assets,fonts}.ts`, `src/atlas.json` | 도트와 글자의 크기, 그림 좌표, 글꼴 | 영역 |

---

## 빠른 시작

```bash
# 의존성 설치 (Node 26)
npm ci
# 개발 서버
npm run dev
# 규칙·자료·대본 검사
npm test
# 타입 검사와 배포본
npm run build
# 서버를 묶어 레포 밖에 놓고, 켜져 있으면 새것으로 다시 켜기
npm run server
# 자동 전투로 난이도 재기
VITE_SIM_N=60 VITE_SIM_DIFFICULTY=spicy npm run sim
```

- 난이도를 재는 조건은 환경 변수로 바꾼다. 이름과 뜻은 `tests/balance.sim.ts`의 맨 위에 있다
- `main`에 푸시하면 검사를 거쳐 https://mulgae-life.github.io/game/ 에 배포된다
- 서버는 `~/.local/share/geumsu/`에 놓고 `app/run.sh game`으로 켠다. 끄는 법은 Ctrl-C다. 설정은 환경 변수로 넣고 이름은 `server/config.ts`에 있다
- 바깥 통로(Tailscale Funnel)는 `app/run.sh net`으로 켠다. 새 기계이거나 `net/` 폴더를 잃었으면 `bin/tailscale --socket=net/sock`에 `up`을 붙여 로그인하고 `funnel --bg 5400`을 붙여 한 번 연다. 그 뒤로는 다시 켜도 이어진다
- 기계를 다시 켜면 서버와 통로를 손으로 켠다
- 백업은 날마다 저절로 뜬다. 되돌리기(`app/run.sh tool restore <날짜>`)는 끈 뒤에만 된다. 저장만 되돌리고, 비밀번호와 새로 가입하거나 지운 계정은 지금 것을 따른다. 쓰던 자료가 사라졌으면 빈 자료로 켜지 않고 멈춘다
- `data/log.txt`에 한 시간마다 거절한 까닭과 횟수가 남는다. `login wrong`이 갑자기 늘면 누가 비밀번호를 찍어 보는 것이다. 자료가 한도(`GAME_ROOM`)를 넘으면 그 크기도 적는다
- 서버와 게임을 함께 바꿀 때는 서버를 먼저 올린다
- 표를 더한 판(`server/db.ts`의 `STEPS`)을 올린 뒤에는 앞의 판(`app/main.before.js`)이 자료를 열지 못한다. 되돌리려면 서버를 끄고 `data/game.db`를 복사해 둔 뒤, 더한 표를 지우고 `user_version`을 하나 내린다
- 계정 기능을 급히 멈출 때는 `src/server.json`의 주소를 비우지 말고 서버를 끈다. 주소를 비우면 로그인해 둔 사람이 로그아웃할 길이 없다. 서버만 꺼지면 기기의 저장으로 그대로 이어진다
- 개발 서버에서는 `window.__game`으로 상태를 들여다본다. 배포본에는 없다

---

## 상세 참조

| 문서 | 내용 |
|------|------|
| [SESSION.md](SESSION.md) | 현재 상태, 세션 로그 |
| [GUIDE.md](GUIDE.md) | 작업 원칙, MCP 도구 |
| [README.md](../README.md) | 하는 법, 그림과 소리 만드는 법 |
| `.work/` (이 컴퓨터에만 있음) | 이야기와 전투 설계, 그림·소리 규격, 결정 기록 |
