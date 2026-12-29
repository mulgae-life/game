import type { KingId, MobId, MobSkillId, NoteId, StanceId, StatusId } from '../core/types';

// 곁 사냥터의 왕이 따르는 규칙과 그 수치. 규칙은 core/battle/bosses가 이 값을 읽어 움직인다

/** 기술마다 쓰는 확률. 남은 몫은 기본 공격이다 */
export type Moves = Partial<Record<MobSkillId, number>>;

interface Rule {
  /** 싸움이 시작될 때 곁에 서는 것 */
  escort?: MobId[];
  /** 여느 턴에 쓰는 기술 */
  moves: Moves;
}

/** 몇 턴마다 부하를 부른다. 부를 수 있는 만큼 부르고 나면 더 부르지 못한다 */
export interface Brood extends Rule {
  kind: 'brood';
  every: number;
  call: MobSkillId;
  /** 부르기 전에 머리 위에 띄우는 말 */
  hint: string;
  young: MobId[];
  /** 부하가 이만큼 서 있으면 부르지 않는다 */
  most: number;
  /** 부르는 수 */
  calls: number;
  /** 모두 부른 뒤에 적는 말. 이름 뒤에 이어진다 */
  spent: string;
  /** 부르고 나면 앙상한 모습이 되었다가, 다시 부르기 한 턴 전에 돌아온다. 돌아올 때 적는 말이다. 이름 뒤에 이어진다 */
  regains?: string;
}

/** 한 사람을 산 채로 삼킨다. 배를 세게 맞으면 뱉는다 */
export interface Swallow extends Rule {
  kind: 'swallow';
  every: number;
  gulp: MobSkillId;
  /** 배가 부른 동안 쓰는 기술 */
  full: MobSkillId;
  /** 이만큼 맞으면 뱉는다. 최대 체력에 견준 몫 */
  spill: number;
  /** 삼켜진 사람이 턴마다 잃는 체력의 몫 */
  digest: number;
  /** 뱉을 때까지의 턴 */
  turns: number;
  /** 삼키려고 벼를 때 머리 위에 띄우는 말과 적는 말, 삼킨 동안 띄우는 말. 적는 말은 이름 뒤에 이어진다 */
  says: { ready: string; readies: string; full: string };
  /** 삼킨 것을 물고 있는 곳. at은 때릴 자리, inside는 갇힌 자리다 */
  maw: { at: string; inside: string };
  /** 이 상태에 걸린 사람은 벼르지 않고 바로 삼킨다 */
  lures?: StatusId;
}

/** 껍데기가 여러 겹이다. 다 깨지면 맨몸으로 버티다가 다시 두른다 */
export interface Plates extends Rule {
  kind: 'plates';
  /** 두를 때마다 막아 주는 수. 뒤로 갈수록 얇다 */
  hits: number[];
  /** 맨몸으로 있는 턴 */
  bare: number;
  /** 맨몸일 때 쓰는 기술 */
  naked: Moves;
  rebuild: MobSkillId;
  hint: string;
}

/** 날아올라 가까운 공격을 피하다가 한 사람에게 내리꽂는다 */
export interface Sky extends Rule {
  kind: 'sky';
  every: number;
  soar: MobSkillId;
  plunge: MobSkillId;
  hint: string;
  /** 떠 있는 동안 이만큼 맞으면 떨어진다. 최대 체력에 견준 몫 */
  crash: number;
  /** 곁에 두고 지키는 것. 하나라도 깨지면 싸움이 끝날 때까지 성을 내고, 떠 있었으면 바로 내려온다 */
  nest?: MobId;
}

/** 둔갑한 모습 하나 */
export interface Guise {
  name: string;
  /** 늘 잡는 자세 */
  stance: StanceId;
  skill: MobSkillId;
  /** 기본 공격을 피할 확률 */
  evade?: number;
  /** 껍데기처럼 막아 주는 수 */
  shell?: number;
}

/** 몇 턴마다 다른 것으로 둔갑한다. 다 돌면 제 모습으로 돌아와 비틀거린다 */
export interface Suitors extends Rule {
  kind: 'suitors';
  disguise: MobSkillId;
  /** 한 모습으로 있는 턴 */
  turns: number;
  guises: Guise[];
}

/** 몇 턴마다 허물을 벗어 걸린 것을 씻고, 벗은 허물을 앞에 세운다. 한동안 속살이 여려 무너진 것처럼 아프게 맞는다 */
export interface Molt extends Rule {
  kind: 'molt';
  every: number;
  shed: MobSkillId;
  hint: string;
  /** 벗어 놓은 허물 */
  husk: MobId;
  /** 속살이 여린 턴 */
  tender: number;
}

/** 마디가 남은 만큼 이어 때린다. 다칠 때마다 마디가 떨어져 비틀거리고, 마지막에는 성을 낸다. 느려지면 이어 때리지 못한다 */
export interface Segments extends Rule {
  kind: 'segments';
  /** 체력이 이 몫 아래로 내려갈 때마다 마디가 떨어진다 */
  at: number[];
  /** 모습마다 이어 때리는 힘 */
  more: number[][];
}

/** 쓰러진 것을 다시 돋게 한다. 불에 타서 쓰러진 것은 돋지 않는다 */
export interface Regrow extends Rule {
  kind: 'regrow';
  every: number;
  sow: MobSkillId;
  hint: string;
  /** 다시 돋게 하는 수 */
  calls: number;
  /** 다시 돋은 것의 체력. 처음 것에 견준 몫 */
  frail: number;
  /** 더는 돋게 하지 못할 때 적는 말. 이름 뒤에 이어진다 */
  spent: string;
}

/** 어둡게 덮어 자세와 하려는 일을 감춘다. 불을 맞으면 밝아져 비틀거린다 */
export interface Dark extends Rule {
  kind: 'dark';
  every: number;
  lid: MobSkillId;
  hint: string;
  /** 어두운 턴 */
  turns: number;
  /** 어두울 때 쓰는 기술 */
  night: Moves;
  /** 어두워질 때와, 때가 되어 다시 밝아질 때 적는 말 */
  covers: string;
  clears: string;
}

/** 맞을 때마다 품에서 새끼가 튀어나온다. 한 번에 크게 맞으면 뒤집혀 비틀거린다 */
export interface Crowd extends Rule {
  kind: 'crowd';
  pup: MobId;
  /** 튀어나오는 수 */
  pups: number;
  /** 한 번에 이만큼 깎이면 뒤집힌다. 최대 체력에 견준 몫 */
  flip: number;
}

/** 몇 턴마다 한 사람을 표적으로 짚어 부하와 함께 덮친다. 부하가 쓰러질 때마다 사나워지는 몫은 몹의 자료(mourns)에 있다 */
export interface Pack extends Rule {
  kind: 'pack';
  every: number;
  /** 짚을 때 머리 위에 띄우는 말 */
  hint: string;
  /** 부하를 잃었을 때 적는 말. 이름 뒤에 이어진다 */
  grieves: string;
}

/** 한 사람을 실로 감는다. 감긴 사람은 실뭉치가 깨질 때까지 움직이지 못한다 */
export interface Web extends Rule {
  kind: 'web';
  every: number;
  bind: MobSkillId;
  /** 감으려고 벼를 때 머리 위에 띄우는 말과 적는 말. 적는 말은 이름 뒤에 이어진다 */
  says: { ready: string; readies: string };
  /** 감긴 사람을 가두고 앞에 서는 것 */
  cocoon: MobId;
  /** 저절로 풀릴 때까지의 턴 */
  turns: number;
  /** 감긴 사람이 턴마다 잃는 체력의 몫 */
  squeeze: number;
}

/** 껍데기에 싸여 있다가, 다 깨지거나 많이 다치면 형제들과 함께 나온다 */
export interface Trio extends Rule {
  kind: 'trio';
  /** 껍데기가 막아 주는 수 */
  hits: number;
  /** 껍데기가 남아 있어도 체력이 이 몫 아래로 내려가면 나온다 */
  at: number;
  brothers: MobId[];
  /** 나온 뒤에 왕을 부르는 이름. 셋을 함께 부르던 이름은 헷갈린다 */
  first: string;
  /** 나온 뒤에 쓰는 기술 */
  out: Moves;
  /** 나올 때 적는 말 */
  opens: string;
}

/** 크게 다칠 때마다 땅속에 숨고, 앞에 똑같은 잎이 돋는다. 진짜를 건드리면 끌려 나와 크게 다친다 */
export interface Shuffle extends Rule {
  kind: 'shuffle';
  /** 이만큼 깎일 때마다 숨는다. 최대 체력에 견준 몫 */
  each: number;
  dig: MobSkillId;
  hint: string;
  /** 숨은 동안 쓰는 기술. 남은 몫은 가만히 있는다 */
  below: Moves;
  leaf: MobId;
  /** 돋는 잎의 수. 그 가운데 하나만 진짜다 */
  leaves: number;
  /** 가짜를 건드리면 뿜는 것 */
  puff: MobSkillId;
  /** 숨어 있는 턴과, 그동안 턴마다 아무는 몫 */
  turns: number;
  heals: number;
  /** 뽑혀 나올 때 잃는 체력의 몫 */
  pull: number;
}

/** 달빛이 한 사람씩 차례로 비춘다. 왕은 비친 사람을 노리고, 비친 사람만 왕을 또렷이 본다. 몇 턴마다 구름이 달을 가린다 */
export interface Moon extends Rule {
  kind: 'moon';
  /** 구름이 끼는 간격. 구름이 낀 턴에는 moves를 쓴다 */
  every: number;
  /** 비친 사람에게 쓰는 기술 */
  swoops: Moves;
  /** 비친 사람과 비치지 않은 사람이 왕을 때리는 배율 */
  bright: number;
  dim: number;
  /** 구름이 낀 턴에 머리 위에 띄우는 말과 적는 말 */
  hint: string;
  clouds: string;
}

/** 한 사람이 기술을 쓸 때까지 눈여겨보다가, 쓰고 나면 다음 턴에 훔쳐 제가 쓴다. 한 턴에 크게 맞으면 떨어뜨리고 비틀거린다 */
export interface Robber extends Rule {
  kind: 'robber';
  grab: MobSkillId;
  /** 훔친 것이 때리는 기술일 때, 고치는 기술일 때, 그 밖의 것일 때 쓰는 제 기술 */
  copies: { blow: MobSkillId; mend: MobSkillId; other: MobSkillId };
  /** 한 턴에 이만큼 깎이면 떨어뜨린다. 최대 체력에 견준 몫 */
  drop: number;
  /** 눈여겨볼 때와 훔치려 할 때 머리 위에 띄우는 말 */
  says: { watch: string; grab: string };
}

/** 지난 턴과 같은 수는 읽고 되받아친다. 새 수로만 맞은 턴마다 칼끝이 흔들리고, 다 흔들리면 무너진다 */
export interface Duel extends Rule {
  kind: 'duel';
  /** 무너질 때까지 흔들리는 수와, 무너져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  sways: number;
  kneels: number;
  down: string;
  /** 읽은 수를 되받아치는 힘 */
  riposte: number;
}

/** 모래판에서 밀고 밀린다. 한 턴에 준 피해가 버티는 힘을 넘으면 한 걸음 밀리고, 모자라면 한 걸음 다가온다 */
export interface Shove extends Rule {
  kind: 'shove';
  /** 가운데에서 끝까지의 걸음 */
  steps: number;
  /** 버티는 힘. 최대 체력에 견준 몫 */
  hold: number;
  /** 수비하는 한 사람이 보태는 몫. 버티는 힘에 견준다 */
  brace: number;
  /** 끝까지 밀고 들어왔을 때 쓰는 기술과, 그때 머리 위에 띄우는 말 */
  toss: MobSkillId;
  hint: string;
  /** 끝까지 밀려나 뒤집혀 있는 턴과, 그동안 머리 위에 띄우는 말 */
  flat: number;
  down: string;
}

/** 장단을 되풀이한다. 모두가 박자에 맞는 자세를 잡으면 흥이 오르고, 다 차면 빈틈을 보인다 */
export interface Song extends Rule {
  kind: 'song';
  /** 박자의 말과 소리, 맞는 자세, 그 박자에 쓰는 기술 */
  beats: { word: string; sfx: string; stance: StanceId; moves: Moves }[];
  /** 다 찰 때까지의 흥과, 흥에 겨운 턴과, 그동안 머리 위에 띄우는 말 */
  joy: number;
  trance: number;
  down: string;
  /** 아무도 맞추지 않을 때마다 더 아프게 때리는 몫과, 쌓이는 수 */
  louder: number;
  most: number;
}

/** 턴마다 불길이 커지고, 다 커지면 모두를 덮친다. 얼음과 흙으로 다 끄면 늘어졌다가, 큰 불로 다시 일어난다 */
export interface Blaze extends Rule {
  kind: 'blaze';
  /** 이 칸부터 가까이서 때리면 불이 옮는다 */
  sears: number;
  /** 이 칸이 되면 큰 불을 일으키고, 그 뒤에는 rests칸이 남는다 */
  bursts: number;
  rests: number;
  inferno: MobSkillId;
  hint: string;
  /** 얼음 기술과 쉬는 사람이 끄는 칸과, 한 턴에 꺼지는 칸의 끝. 끝까지 끄면 큰 불도 막는다 */
  ice: number;
  dirt: number;
  most: number;
  /** 다 꺼져 늘어진 턴과, 그동안 머리 위에 띄우는 말 */
  ash: number;
  down: string;
}

/** 곁의 것이 쓰러지면 다음 턴에 먹으러 간다. 먹는 턴에는 빈틈투성이고, 먹고 나면 아물고 세진다. 그 턴에 크게 맞으면 뱉는다 */
export interface Feast extends Rule {
  kind: 'feast';
  eat: MobSkillId;
  hint: string;
  /** 한 번 먹을 때 아무는 몫과, 더 아프게 때리는 몫과, 쌓이는 수 */
  heals: number;
  fattens: number;
  most: number;
  /** 먹기 전에 이만큼 깎이면 뱉는다. 최대 체력에 견준 몫 */
  spits: number;
  /** 곁이 비면 다시 부르는 기술과, 부르는 수와, 그때 머리 위에 띄우는 말 */
  call: MobSkillId;
  calls: number;
  calling: string;
}

/** 맞은 것을 배에 담았다가 몇 턴마다 모두에게 게워 낸다. 담을 수 있는 것보다 많이 맞으면 터져 비틀거린다 */
export interface Hoard extends Rule {
  kind: 'hoard';
  every: number;
  /** 배에 담을 수 있는 피해. 최대 체력에 견준 몫 */
  holds: number;
  belch: MobSkillId;
  hint: string;
  /** 배가 가득 찼을 때 게워 내는 힘에 더하는 몫 */
  full: number;
  /** 배가 찬 만큼을 나눠 보이는 칸 */
  cells: number;
  /** 터져서 비틀거리는 턴과, 그동안 머리 위에 띄우는 말 */
  bursts: number;
  down: string;
}

/** 두 사람을 한 실로 묶는다. 한 사람이 다치면 다른 사람도 다치고, 낫거나 북돋우면 함께 받는다. 묶인 둘이 한 턴에 함께 때리면 실이 끊겨 왕이 엉킨다 */
export interface Tie extends Rule {
  kind: 'tie';
  every: number;
  knot: MobSkillId;
  hint: string;
  turns: number;
  /** 제 실에 엉켜 있는 턴과, 그동안 머리 위에 띄우는 말 */
  tangled: number;
  down: string;
}

/** 이번 턴에 더 아프게 때린 줄의 편이 되어, 다음 턴에는 그 줄의 공격이 덜 듣는다. 이어서 편을 바꾸면 갈팡질팡하다가 고꾸라진다 */
export interface Turncoat extends Rule {
  kind: 'turncoat';
  /** 편을 든 줄의 공격이 듣는 몫 */
  favors: number;
  /** 고꾸라질 때까지 이어서 편을 바꾸는 수와, 고꾸라진 턴과, 그동안 머리 위에 띄우는 말 */
  flips: number;
  dizzy: number;
  down: string;
  /** 앞줄 편일 때와 뒷줄 편일 때 쓰는 기술과 머리 위에 띄우는 말. 아직 편이 없으면 moves를 쓴다 */
  sides: [Moves, Moves];
  says: [string, string];
}

/** 줄을 세워 맨 먼저 움직인 사람과 맨 나중에 움직인 사람을 번갈아 들이받는다. 숨거나 다치지 않는 사람을 받으면 뿔이 박힌다 */
export interface Queue extends Rule {
  kind: 'queue';
  charge: MobSkillId;
  /** 맨 앞을 노릴 때와 맨 뒤를 노릴 때 머리 위에 띄우는 말 */
  says: [string, string];
  /** 뿔이 박혀 있는 턴과, 그동안 머리 위에 띄우는 말 */
  stuck: number;
  down: string;
}

/** 저주를 여러 겹 지고 있다. 때린 사람에게 한 겹씩 옮고, 쉬거나 씻으면 되돌아가며 다친다. 모두 옮겨 가면 제정신이 들어 주저앉는다 */
export interface Hex extends Rule {
  kind: 'hex';
  /** 처음 지고 있는 겹과, 한 겹마다 더 아프게 때리는 몫 */
  layers: number;
  heavier: number;
  /** 한 겹이 되돌아갈 때 깎이는 몫. 최대 체력에 견준다 */
  backlash: number;
  /** 제정신이 들어 있는 턴과, 그동안 머리 위에 띄우는 말 */
  sane: number;
  down: string;
}

/** 몇 턴마다 다친 사람을 모두 고쳐 주고, 고친 만큼을 빚으로 적는다. 기한이 되면 이자를 얹어 빨아 간다. 그 전에 크게 맞으면 장부를 떨어뜨려 빚이 모두 없던 일이 된다 */
export interface Loan extends Rule {
  kind: 'loan';
  every: number;
  /** 꾸어 주는 기술과, 그때 머리 위에 띄우는 말과, 고쳐 주는 몫. 최대 체력에 견준다 */
  lend: MobSkillId;
  hint: string;
  heals: number;
  /** 거두기까지의 턴과, 거두는 기술과, 그때 머리 위에 띄우는 말. 거두는 것은 꾸어 준 것의 이만큼 배다 */
  due: number;
  collect: MobSkillId;
  calling: string;
  interest: number;
  /** 거둘 때마다 더 아프게 때리는 몫과, 쌓이는 수 */
  fattens: number;
  most: number;
  /** 꾸어 준 뒤 이만큼 깎이면 장부를 떨어뜨린다. 최대 체력에 견준 몫 */
  drop: number;
  /** 장부가 흔들린 만큼을 나눠 보이는 칸 */
  cells: number;
  /** 장부를 줍는 턴과, 그동안 머리 위에 띄우는 말 */
  gathers: number;
  down: string;
}

/** 몇 턴마다 울어서 한 사람을 꾄다. 그 턴에 다른 사람이 붙잡지 않으면 물속으로 끌고 가 누르고, 붙잡으면 헛물어 나뒹군다 */
export interface Lure extends Rule {
  kind: 'lure';
  every: number;
  weep: MobSkillId;
  hint: string;
  /** 끌고 갈 때의 기술과, 누르고 있는 동안 쓰는 기술과, 그동안 머리 위에 띄우는 말 */
  drag: MobSkillId;
  press: MobSkillId;
  says: string;
  /** 누르고 있는 턴과, 눌린 사람이 턴마다 잃는 체력의 몫과, 이만큼 맞으면 놓치는 몫. 모두 최대 체력에 견준다 */
  turns: number;
  squeeze: number;
  spill: number;
  /** 헛물어 나뒹구는 턴과, 그동안 머리 위에 띄우는 말 */
  gagged: number;
  down: string;
}

/** 하지 말라는 것. 기술 쓰기, 쉬기와 막기, 맹공과 선공, 남과 같은 자세 */
export type BanId = 'craft' | 'idle' | 'rash' | 'alike';
/** 턴마다 하지 말라는 것이 하나 있다. 어긴 사람만 회초리를 맞고, 모두 지키면 도장을 찍어 준다. 도장이 다 모이면 흐뭇해서 차를 마신다 */
export interface Lesson extends Rule {
  kind: 'lesson';
  /** 하지 말라는 것과, 그때 머리 위에 띄우는 말 */
  bans: { id: BanId; says: string }[];
  cane: MobSkillId;
  stamp: MobSkillId;
  /** 다 모아야 하는 도장 */
  marks: number;
  /** 차를 마시는 턴과, 그동안 머리 위에 띄우는 말 */
  rests: number;
  down: string;
}

/** 턴마다 폭포를 한 칸씩 오른다. 높이 오르면 가까운 공격이 닿지 않는다. 한 턴에 크게 맞으면 떨어지고, 높은 데서 떨어질수록 크게 다친다. 끝까지 오르면 용이 되어 날뛰다가 지쳐 떨어진다 */
export interface Climb extends Rule {
  kind: 'climb';
  /** 가까운 공격이 닿지 않는 칸과, 용이 되는 칸 */
  clear: number;
  top: number;
  /** 한 턴에 이만큼 깎이면 떨어진다. 최대 체력에 견준 몫 */
  hold: number;
  /** 떨어질 때 한 칸마다 다치는 몫과, 칸마다 뒤집혀 있는 턴 */
  crash: number;
  flips: number[];
  down: string;
  /** 용이 되어 있는 턴과, 그동안 쓰는 기술과, 더 아프게 때리는 몫과, 지쳐 떨어져 있는 턴 */
  reign: number;
  storms: Moves;
  fattens: number;
  spent: number;
}

/** 한 턴에 한 사람하고만 겨룬다. 맨 먼저 나선 사람의 공격이 크게 듣고, 끼어든 사람의 것은 흘려 내고 되갚는다. 방금 겨룬 사람은 이어서 받아 주지 않는다 */
export interface Bout extends Rule {
  kind: 'bout';
  /** 맞수의 공격이 듣는 배율 */
  honors: number;
  /** 흘려 내고 되갚는 기술 */
  flow: MobSkillId;
  /** 한 사람하고만 겨룬 턴이 이만큼 이어지면 졌다고 절한다 */
  bouts: number;
  /** 절하고 물러나 있는 턴과, 그동안 머리 위에 띄우는 말 */
  bows: number;
  down: string;
}

/** 타고 있는 물레가 턴마다 왕을 때린 사람의 수만큼 돈다. 턴이 끝날 때 멈춘 칸의 일을 하고, 빈칸이면 굴러떨어진다 */
export interface Wheel extends Rule {
  kind: 'wheel';
  /** 물레의 칸. 첫 칸에서 시작한다. 기술이 없으면 빈칸이다 */
  slots: { name: string; skill?: MobSkillId }[];
  /** 굴러떨어져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  falls: number;
  down: string;
}

/** 한 박자 늦는 왕. 머리 위에 뜨는 것은 다음 턴의 일이고, 이번 턴에는 전에 뜬 대로 움직인다 */
export interface Lag extends Rule {
  kind: 'lag';
  /** 하는 일과 그 몫. 기술이 없으면 아무것도 못 하고, 그동안 이 모습으로 이만큼 곱해 맞는다. 겨누는 사람이 있으면 그 이름 뒤에 말이 이어진다 */
  acts: { says: string; skill?: MobSkillId; aims?: true; form?: number; takes?: number; weight: number }[];
  /** 전에 띄운 것이 없어 아무것도 못 하는 턴에 적는 말. 이름 뒤에 이어진다 */
  hint: string;
  /** 체력이 이 비율 아래면 두 턴 뒤의 일을 띄운다 */
  late: number;
  /** 겨눈 사람이 수비로 받아 내면 하나씩 쌓이고, 이만큼이면 응답이 없어진다 */
  errors: number;
  /** 멎어 있는 턴과 모습과, 그동안 머리 위에 띄우는 말 */
  hangs: { turns: number; form: number };
  down: string;
}

/** 네 칸짜리 차례표를 보여 주고 그대로 움직인다. 넷을 다 하면 태엽이 풀린다. 한 턴에 크게 맞으면 다음 칸이 빠지고, 번개를 맞으면 이번 칸을 건너뛴다 */
export interface Program extends Rule {
  kind: 'program';
  /** 차례표에 적는 한 글자와 이름과 기술 */
  parts: { mark: string; name: string; skill: MobSkillId }[];
  /** 첫 칸이 아닌 곳에 꼭 하나 들어가는, 가장 아픈 것 */
  worst: MobSkillId;
  slots: number;
  /** 한 턴에 이만큼 깎이면 다음 칸이 빠진다. 최대 체력에 견준 몫 */
  pops: number;
  /** 빠진 칸에서 머리 위에 띄우는 말 */
  empty: string;
  /** 태엽을 감는 턴과, 그동안 머리 위에 띄우는 말 */
  winds: number;
  down: string;
}

/** 술래가 된 왕. 정한 수만큼 우리가 움직이는 동안 등을 보이고, 그 뒤에 움직인 사람을 문다 */
export interface Redlight extends Rule {
  kind: 'redlight';
  /** 하나부터 차례대로, 그 수까지 셀 때 머리 위에 띄우는 말 */
  counts: string[];
  /** 등을 보이는 동안 맞는 배율 */
  open: number;
  /** 들킨 사람을 무는 기술 */
  bite: MobSkillId;
  /** 들키지 않고 때린 턴이 이만큼 쌓이면 술래가 잡힌다. 들키면 처음부터 센다 */
  streak: number;
  /** 넘어져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  falls: number;
  down: string;
}

/** 때릴수록 산에 눈이 쌓인다. 넘치면 우리도 왕도 눈사태를 맞는다 */
export interface Avalanche extends Rule {
  kind: 'avalanche';
  /** 한 사람이 때리면 쌓이는 눈과, 불로 때릴 때 쌓이는 눈 */
  packs: number;
  melts: number;
  /** 발을 굴러 눈을 쌓는 기술과 그때 쌓이는 눈 */
  stomp: MobSkillId;
  heaps: number;
  /** 이만큼 쌓이면 턴이 끝날 때 무너진다 */
  top: number;
  slide: MobSkillId;
  /** 무너질 때 왕이 잃는 몫 */
  crash: number;
  /** 파묻혀 있는 턴과, 그동안 머리 위에 띄우는 말 */
  buried: number;
  down: string;
}

/** 턴이 끝나면 그 턴에 마력을 가장 많이 쓴 사람을 덮친다. 아무도 쓰지 않은 턴이 이어지면 떠오른다 */
export interface Thirst extends Rule {
  kind: 'thirst';
  gulp: MobSkillId;
  /** 냄새를 맡는 동안 머리 위에 띄우는 말 */
  says: string;
  /** 아무도 마력을 쓰지 않은 턴이 이만큼 이어지면 떠오른다 */
  dry: number;
  /** 떠올라 있는 턴과, 그동안 머리 위에 띄우는 말 */
  beached: number;
  down: string;
}

/** 아직 쓰지 않은 수로 때릴 때마다 별이 하나 켜진다. 다 켜지면 별이 쏟아진다. 새 별이 없는 턴에는 구름이 가린다 */
export interface Stars extends Rule {
  kind: 'stars';
  top: number;
  /** 새 별이 없는 턴이 끝날 때 가려지는 별. 가려진 수는 다시 쓸 수 있다 */
  veils: number;
  /** 켜진 별마다 더 아프게 때리는 몫 */
  fattens: number;
  rain: MobSkillId;
  /** 별이 쏟아질 때 왕이 잃는 몫 */
  crash: number;
  /** 별에 맞아 주저앉아 있는 턴과, 그동안 머리 위에 띄우는 말 */
  dazed: number;
  down: string;
}

/** 몇 턴마다 고친 내역을 읽고, 다음 내역까지 세상이 정말 그렇게 바뀐다. 바뀐 것을 써먹어 때리면 얼룩이 진다 */
export interface Patch extends Rule {
  kind: 'patch';
  every: number;
  reads: MobSkillId;
  /** 읽으려 할 때 머리 위에 띄우는 말 */
  hint: string;
  /** 무엇이 바뀌는지와, 오르고 내리는 배율 */
  notes: { id: NoteId; says: string; up?: number; down?: number }[];
  /** 얼룩이 이만큼이면 종이를 갈러 들어가 멎는다 */
  bugs: number;
  /** 점검하는 턴과, 그동안 머리 위에 띄우는 말 */
  maint: number;
  down: string;
}

/** 종이로 접은 호랑이. 정말 덮치는 턴과 무서운 척만 하는 턴이 섞이고, 머리 위의 말로 가린다. 척하는 것에 속아 움츠리면 더 빳빳해지고, 속지 않으면 풀이 죽는다. 다 풀이 죽으면 구겨진다 */
export interface Boast extends Rule {
  kind: 'boast';
  /** 빳빳한 칸의 끝과, 싸움이 시작될 때와 다시 펴졌을 때의 칸 */
  most: number;
  rests: number;
  /** 한 칸마다 더 아프게 때리는 몫 */
  firmer: number;
  /** 정말 덮칠 때 쓰는 기술. moves에 적힌 것을 쓰고 남은 몫이다 */
  pounce: MobSkillId;
  /** 정말 덮칠 때와 무서운 척만 할 때 머리 위에 띄우는 말 */
  real: string[];
  bluffs: string[];
  /** 무서운 척하는 동안 맞는 배율 */
  open: number;
  /** 아무도 속지 않은 턴에 풀이 죽는 칸과, 불에 덴 턴에 줄어드는 칸 */
  droops: number;
  chars: number;
  /** 구겨져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  flat: number;
  down: string;
}

/** 삼킨 호랑이들로 차례차례 둔갑한다. 둔갑한 동안에는 그 호랑이의 규칙을 그대로 따르고, 체력이 한 몫 깎일 때마다 다음 모습이 된다. 마지막에는 제 모습으로 그 호랑이들의 그림자를 하나씩 두른다. 그림자를 다 벗기면 주저앉는다 */
export interface Guises extends Rule {
  kind: 'guises';
  /** 첫 턴에 머리 위에 띄우는 말 */
  gaze: string;
  /** 둔갑하는 차례. 그림자도 이 차례로 두른다 */
  masks: {
    id: KingId;
    /** 둔갑하자마자 차 있는 눈금. 적지 않으면 그 호랑이가 싸움을 시작할 때와 같다 */
    gauge?: number;
    /** 그림자를 두를 때 머리 위에 띄우는 말과, 벗기지 못했을 때 쓰는 기술 */
    says: string;
    skill: MobSkillId;
  }[];
  /** 불 그림자가 꺼지는 데 드는 수. 쉬면 하나, 얼음 기술이면 둘로 친다 */
  douse: number;
  /** 한 턴에 이만큼 깎이면 태엽 그림자가 멎는다. 최대 체력에 견준 몫 */
  jams: number;
  /** 주저앉아 있는 턴과, 그동안 머리 위에 띄우는 말 */
  sits: number;
  down: string;
}

/** 연을 날리는 왕. 턴이 끝날 때 예고한 바람과 우리의 자세를 더해 줄이 당겨지거나 늦춰진다. 맹공은 한 칸 당기고 수비는 한 칸 늦춘다. 가운데에 있으면 더 아프게 맞고, 이어서 지키면 제 줄에 감긴다 */
export interface Kite extends Rule {
  kind: 'kite';
  /** 줄이 끊어지는 칸. 0이면 감긴다 */
  top: number;
  /** 더 아프게 맞는 칸의 처음과 끝 */
  sweet: readonly [number, number];
  /** 처음의 줄. 끊어지거나 감기거나 무너진 뒤에도 여기서 다시 시작한다 */
  start: number;
  winds: { by: number; name: string }[];
  /** 가운데에 있는 동안 곱해 맞는 배율 */
  soft: number;
  /** 가운데를 이만큼 이어서 지키면 감겨 무너진다 */
  holds: number;
  falls: number;
  down: string;
  /** 줄이 끊긴 다음 턴에 모두를 덮치는 기술과, 그때 머리 위에 띄우는 말 */
  snap: MobSkillId;
  hint: string;
  /** 줄이 감길 때 맨 나중에 움직인 사람을 휘감는 기술 */
  reeled: MobSkillId;
}

/** 수수께끼의 답. 말이 아니라 이번 턴에 하는 일이다 */
export type RiddleId = 'rest' | 'guard' | 'counter' | 'first' | 'heal' | 'fire' | 'ice' | 'bolt' | 'solo' | 'alike';
/** 턴마다 수수께끼를 내는 왕. 맞히면 동그라미가 하나 늘고 다음 턴에 더 아프게 맞는다. 못 맞히면 다음 턴에 한 번 더 물고, 도움말을 붙여 다시 낸다 */
export interface Riddle extends Rule {
  kind: 'riddle';
  marks: number;
  /** 답마다 묻는 글과, 다시 낼 때 붙이는 도움말 */
  quiz: { id: RiddleId; asks: readonly string[]; hint: string }[];
  /** 문제를 내는 동안 머리 위에 띄우는 말. again은 다시 낸 문제, bites는 못 맞혀 한 번 더 무는 턴, both는 둘 다일 때다 */
  says: { fresh: string; again: string; bites: string; both: string };
  soft: number;
  falls: number;
  down: string;
  /** 맞힌 사람들에게 동그라미를 쳐 주는 기술 */
  seal: MobSkillId;
}

/** 윷을 두는 왕. 나서서 친 사람의 수만큼 우리 말이 가고, 예고한 만큼 왕의 말이 간다. 같은 칸에 닿은 쪽이 다른 쪽을 잡는다 */
export interface Yut extends Rule {
  kind: 'yut';
  /** 고리의 칸 수 */
  cells: number;
  /** 왕의 말이 놓이는 칸. 우리 말은 0에서 시작한다 */
  start: number;
  /** 끗마다의 이름. 한 칸이 맨 앞이다 */
  names: readonly [string, string, string, string, string];
  /** 왕이 끗을 고르는 몫 */
  odds: readonly [number, number, number, number, number];
  /** 잡혀서 무너져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  falls: number;
  down: string;
  /** 우리 말을 잡은 다음 턴에 모두를 밟는 기술과, 그때 머리 위에 띄우는 말 */
  trample: MobSkillId;
  hint: string;
  /** 우리 말이 나면 모두가 되찾는 체력의 몫과 차는 기세 */
  home: { heal: number; momentum: number };
  /** 왕의 말이 나면 다음 턴에 더 아프게 때리는 배율 */
  laps: number;
  throws: MobSkillId;
}

/** 실을 뜨는 왕. 털이 겹마다 피해를 막는다. 턴마다 두 사람을 차례대로 짚고, 그 차례로 잇달아 움직이면 한 겹이 풀린다 */
export interface Yarn extends Rule {
  kind: 'yarn';
  coats: number;
  /** 한 겹이 막는 몫. 겹마다 곱한다 */
  wool: number;
  /** 두 사람을 이을 때 보이는 기술 */
  link: MobSkillId;
  falls: number;
  down: string;
}

/** 가위바위보로 내는 손. 자세가 곧 손이다. 앞의 것이 바로 다음 것을 이기고, 맨 끝의 것은 맨 앞의 것을 이긴다 */
export interface Hand {
  pose: 'assault' | 'first' | 'guard';
  name: string;
  /** 이 손을 낸 턴에 쓰는 기술 */
  skill: MobSkillId;
}
/** 가위바위보를 하는 왕. 지난 턴에 우리가 가장 많이 낸 손을 낸다. 이긴 사람은 더 아프게, 진 사람은 덜 아프게 때린다. 절반을 넘겨 이기면 한 판이고, 세 판을 먼저 딴 쪽이 이긴다 */
export interface Hands extends Rule {
  kind: 'hands';
  hands: readonly [Hand, Hand, Hand];
  /** 낸 손의 기술을 쓰는 몫. 남은 몫은 그냥 때린다 */
  often: number;
  wins: number;
  loses: number;
  /** 이만큼 따면 판이 끝난다 */
  rounds: number;
  /** 우리가 따면 무너져 있는 턴과, 그동안 머리 위에 띄우는 말 */
  falls: number;
  down: string;
  /** 왕이 따면 다음 턴에 모두를 덮치는 기술과, 그때 머리 위에 띄우는 말 */
  gloat: MobSkillId;
  hint: string;
}

/** 한 다리로 선 왕. 가까이서 친 사람은 뒤로, 멀리서 친 사람은 앞으로 민다. 턴이 끝날 때마다 가운데로 뛰어 돌아오고, 끝에 닿으면 넘어진다 */
export interface Tilt extends Rule {
  kind: 'tilt';
  /** 가운데에서 끝까지의 칸 */
  edge: number;
  /** 맹공 자세로 밀 때의 칸 */
  shoves: number;
  /** 한 턴에 밀리는 칸의 끝 */
  most: number;
  /** 턴이 끝날 때 돌아오는 칸과, 한 사람만 남았을 때 돌아오는 칸 */
  hops: number;
  lone: number;
  /** 이만큼 기울면 그쪽 발로 버틴다. 움직일 수 있는 사람이 crew보다 적으면 버티지 않는다 */
  braces: number;
  crew: number;
  /** 앞으로 한 칸 기울 때마다 더 아프게, 뒤로 한 칸마다 덜 아프게 때리는 몫 */
  leans: number;
  /** 뒤로 넘어졌을 때와 앞으로 넘어졌을 때 무너져 있는 턴 */
  falls: { back: number; front: number };
  down: string;
  /** 앞으로 넘어지며 앞줄을 깔아뭉개는 기술 */
  crush: MobSkillId;
}

/** 공을 물어 오는 왕. 턴마다 맨 먼저 멀리서 친 기술 하나를 받아 문다. 다음 턴에 물고 돌아와 첫 공격에 크게 다친다. 여러 번 물어 오면 지치고, 던져 주지 않으면 심심해한다 */
export interface Fetch extends Rule {
  kind: 'fetch';
  /** 공을 받아 무는 기술 */
  catches: MobSkillId;
  /** 기다릴 때와 물고 돌아왔을 때 머리 위에 띄우는 말 */
  waits: string;
  back: string;
  /** 물고 돌아온 턴의 첫 공격에 곱해 맞는 배율 */
  soft: number;
  /** 이만큼 물어 오면 지친다 */
  tires: number;
  falls: number;
  down: string;
  /** 받을 수 있는 턴이 이만큼 이어 비면 다음 턴에 모두를 문다. 그 기술과 그때 머리 위에 띄우는 말 */
  bored: number;
  bites: MobSkillId;
  hint: string;
}

/** 점을 보는 왕. 턴마다 한 사람에게 대길을, 한 사람에게 흉을 뽑아 준다. 흉인 사람이 쉬면 액땜이 되어 다음 턴에 대길이 되고, 왕의 주머니가 하나 찬다 */
export interface Oracle extends Rule {
  kind: 'oracle';
  draws: MobSkillId;
  /** 액땜이 이만큼 모이면 배가 불러 무너진다 */
  bags: number;
  falls: number;
  down: string;
  /** 점괘를 뽑아 준 턴과, 흉이던 사람을 노리는 턴과, 뽑아 줄 것이 없는 턴에 머리 위에 띄우는 말 */
  says: { fresh: string; aims: string; plain: string };
}

/** 먼저 뛰는 왕. 사람마다 왕의 앞이나 뒤에 있고, 뒤에 있다가 먼저 움직이면 제친 것이다. 턴마다 내달리거나 숨을 골라 제 차례를 크게 당기거나 늦춘다 */
export interface Race extends Rule {
  kind: 'race';
  /** 처음 벌어져 있는 칸과, 더 벌어지면 한 바퀴 도는 칸 */
  starts: number;
  far: number;
  /** 내달리는 턴과 숨을 고르는 턴에 차례에 더하는 값. 자세가 벌리는 폭(STANCES의 order) 사이에 있어야 한다 */
  dash: number;
  rest: number;
  /** 제치면서 친 공격에 곱하는 배율 */
  passes: number;
  /** 움직인 사람 가운데 이만큼이 제쳐야 따라잡는다 */
  crew: number;
  falls: number;
  down: string;
  /** 너무 벌어지면 한 바퀴 돌아 모두를 들이받는 기술 */
  laps: MobSkillId;
  says: { dash: string; rest: string; laps: string };
}

/** 귀를 닫은 왕. 턴마다 자세 하나를 되묻고, 그 자세로 새로 바꾼 첫 사람을 다음 턴에 들이받는다. 받히고도 같은 자세로 서 있으면 알아듣는다 */
export interface Deaf extends Rule {
  kind: 'deaf';
  /** 이만큼 알아들으면 주저앉는다 */
  words: number;
  falls: number;
  down: string;
  /** 말을 건 사람을 들이받는 기술과, 아무도 말을 걸지 않으면 모두를 쓸어 치는 기술 */
  answers: MobSkillId;
  sweeps: MobSkillId;
  /** 자세마다 되묻는 말 */
  asks: Partial<Record<StanceId, string>>;
}

/** 떡을 찾는 왕. 한 사람을 짚고 떡을 부른 뒤 맨 나중에 움직인다. 나머지가 그만큼 쉬거나 물건을 쓰면 받아먹고, 모자라면 짚은 사람을 덮친 뒤 받아먹은 수만큼의 턴 동안 주저앉는다 */
export interface Toll extends Rule {
  kind: 'toll';
  /** 한 번에 부르는 떡과 주저앉는 턴은 많아야 이만큼이다 */
  most: number;
  pounce: MobSkillId;
  /** 받아먹은 수마다 덮치는 힘에 더하는 값 */
  swells: number;
  down: string;
}

/** 떡을 찧는 왕. 턴마다 사람 수만큼 박자를 부른다. 나선 차례대로 쿵에는 치고 떡에는 치지 않아야 한 판이 맞는다 */
export interface Beat extends Rule {
  kind: 'beat';
  /** 이만큼 맞추면 주저앉는다 */
  rounds: number;
  falls: number;
  down: string;
  /** 떡을 맞춘 바로 다음의 쿵에 곱하는 배율 */
  lifts: number;
  /** 떡을 하나도 안 넣을 몫, 하나 넣을 몫, 둘 넣을 몫 */
  rests: number[];
  /** 틀린 사람이 턴이 끝날 때 맞는 기술 */
  misses: MobSkillId;
  names: { hit: string; rest: string };
}

export type RuleDef = Brood | Swallow | Plates | Sky | Suitors | Molt | Segments | Regrow | Dark | Crowd | Pack | Web | Trio | Shuffle | Moon | Robber | Duel | Shove | Song | Blaze | Feast | Hoard | Tie | Turncoat | Queue | Hex | Loan | Lure | Lesson | Climb | Bout | Wheel | Lag | Program | Redlight | Avalanche | Thirst | Stars | Patch | Boast | Guises | Kite | Riddle | Yut | Yarn | Hands | Tilt | Fetch | Oracle | Race | Deaf | Toll | Beat;
