import { read, write } from './store';

/** 기기마다 하나씩 두는 설정. 캐릭터 칸과 따로 저장한다 */
export interface Settings {
  /** 음악과 효과음의 크기. 0~1 */
  music: number;
  sfx: number;
  /** 한꺼번에 끄기. 크기는 그대로 둔다 */
  mute: boolean;
  /** 동료에게도 직접 명령한다. 처음에는 꺼 둔 채 다른 이름으로 저장했다. 그 값은 이어받지 않는다 */
  lead: boolean;
  /** 전투를 두 배 빠르게 */
  fast: boolean;
  /** 화면이 흔들릴 때 휴대폰도 떨게 한다 */
  buzz: boolean;
  /** 화면 흔들림과 번쩍임을 줄인다. 고른 적이 없으면 null이고 기기의 '움직임 줄이기'를 따른다 */
  calm: boolean | null;
  /** 글자를 크게 */
  big: boolean;
  /** 스틱을 오른쪽에, 메뉴를 왼쪽에 */
  righty: boolean;
}

const KEY = 'last-night:settings';

const DEFAULTS: Settings = { music: 0.7, sfx: 0.8, mute: false, lead: true, fast: false, buzz: true, calm: null, big: false, righty: false };

const share = (x: unknown, or: number): number => (typeof x === 'number' && x >= 0 && x <= 1 ? x : or);
const flag = (x: unknown, or: boolean): boolean => (typeof x === 'boolean' ? x : or);

const still = (): MediaQueryList => window.matchMedia('(prefers-reduced-motion: reduce)');
export const isCalm = (s: Settings): boolean => s.calm ?? still().matches;
/** 기기의 '움직임 줄이기'가 바뀌면 알린다 */
export const onStill = (fn: () => void): void => still().addEventListener('change', fn);

/** 저장된 설정은 한 항목씩 살펴 읽는다. 빠졌거나 이상한 것만 처음 값으로 둔다 */
export function loadSettings(): Settings {
  const raw = read(KEY);
  const d = (typeof raw === 'object' && raw !== null ? raw : {}) as Record<string, unknown>;
  return {
    music: share(d.music, DEFAULTS.music), sfx: share(d.sfx, DEFAULTS.sfx), mute: flag(d.mute, DEFAULTS.mute),
    lead: flag(d.lead, DEFAULTS.lead), fast: flag(d.fast, DEFAULTS.fast), buzz: flag(d.buzz, DEFAULTS.buzz), calm: typeof d.calm === 'boolean' ? d.calm : DEFAULTS.calm,
    big: flag(d.big, DEFAULTS.big), righty: flag(d.righty, DEFAULTS.righty),
  };
}

export const saveSettings = (s: Settings): boolean => write(KEY, s);
