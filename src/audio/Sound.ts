import { assetUrl } from '../assets';

/** 되풀이하는 곡은 start~end 구간이 돌고, 한 번만 도는 곡은 둘 다 0이다 */
interface Track {
  start: number;
  end: number;
}

/** 파일 안의 자리, 길이, 가장 크게 울리는 순간(초) */
type Clip = [at: number, length: number, peak: number];

export interface Volume {
  music: number;
  sfx: number;
  mute: boolean;
}

const FADE = 0.6;
/** 풀어 둔 곡 하나가 30MB쯤이라 최근 것만 남긴다. 휴대폰에서 메모리가 모자라 꺼지는 것을 막는다 */
const KEEP_SONGS = 3;
/** 전투를 마치고 돌아오면 끊긴 데서 이어지는 곡 */
const RESUME = new Set(['town', 'town_full', 'meadow', 'ratden', 'foxden', 'goblin', 'haunt', 'lake', 'void']);
/** 짧은 곡이 나오는 동안 배경 음악을 줄이는 정도 */
const DUCK = 0.25;

/**
 * 음악과 효과음.
 * 브라우저는 손짓이 있기 전에는 소리를 내지 못하게 하므로, 처음 누를 때 켜고 그때까지 부탁받은 곡을 이어서 튼다.
 */
export class Sound {
  private ctx: AudioContext | null = null;
  private musicOut!: GainNode;
  private sfxOut!: GainNode;
  private duck!: GainNode;
  private tracks: Record<string, Track> = {};
  /** 자주 나는 소리는 조금씩 다른 것이 여럿이다 */
  private readonly takes = new Map<string, Clip[]>();
  /** 여럿 가운데 다음에 낼 차례 */
  private readonly turns = new Map<string, number>();
  private sheet: Promise<AudioBuffer> | null = null;
  private clips: AudioBuffer | null = null;
  private readonly files = new Map<string, Promise<ArrayBuffer>>();
  private readonly songs = new Map<string, Promise<AudioBuffer>>();
  /** 짧은 곡은 작아서 모두 남긴다. 긴 곡의 자리를 빼앗지 않게 따로 둔다 */
  private readonly shorts = new Map<string, Promise<AudioBuffer>>();
  private now: { name: string; src: AudioBufferSourceNode; gain: GainNode; from: number } | null = null;
  /** 곡마다 멈춘 자리(초) */
  private readonly marks = new Map<string, number>();
  /** 틀어야 할 곡. 받는 동안 바뀌었는지 견준다 */
  private want: string | null = null;
  private vol: Volume;
  /** 같은 소리가 한꺼번에 겹쳐 커지지 않게 마지막으로 낸 때를 적어 둔다 */
  private readonly last = new Map<string, number>();

  constructor(vol: Volume) {
    this.vol = { ...vol };
    const wake = (): void => this.unlock();
    for (const type of ['pointerup', 'keydown', 'touchend'] as const) window.addEventListener(type, wake, { capture: true });
    document.addEventListener('visibilitychange', () => this.power(!document.hidden));
    window.addEventListener('online', () => this.begin());
  }

  /** 소리 길을 켜고 끈다. 통화 중처럼 기기가 거절할 때가 있는데, 다음에 누를 때 다시 켜 본다 */
  private power(on: boolean): void {
    if (!this.ctx) return;
    (on ? this.ctx.resume() : this.ctx.suspend()).catch((e: unknown) => console.warn('소리를 켜거나 끄지 못했습니다', e));
  }

  /** 들리게 해 두었는지. 꺼 둔 소리는 받지도 않는다 */
  private heard(what: 'music' | 'sfx'): boolean {
    return !this.vol.mute && this.vol[what] > 0;
  }

  /** 곡과 효과음의 목록을 받아 둔다. 소리 파일 자체는 처음 켤 때 받는다 */
  async prepare(): Promise<void> {
    const get = async <T>(name: string): Promise<T> => {
      const res = await fetch(assetUrl(`audio/${name}`), { signal: AbortSignal.timeout(20_000) });
      if (!res.ok) throw new Error(`소리 목록을 받지 못했습니다: ${name} (${res.status})`);
      return (await res.json()) as T;
    };
    const [tracks, clips] = await Promise.all([get<Record<string, Track>>('music.json'), get<Record<string, Clip>>('sfx.json')]);
    this.tracks = tracks;
    for (const [name, clip] of Object.entries(clips)) {
      const base = name.replace(/_[bc]$/, '');
      this.takes.set(base, [...(this.takes.get(base) ?? []), clip]);
    }
    this.begin();
  }

  private unlock(): void {
    if (this.ctx) {
      // 전화가 오거나 다른 앱이 소리를 가져가면 멈춰 있다
      if (this.ctx.state !== 'running' && !document.hidden) this.power(true);
      // 받다가 끊긴 것이 있으면 다시 받는다
      if (!this.now || !this.sheet) this.begin();
      return;
    }
    let ctx: AudioContext;
    try {
      ctx = new AudioContext();
    } catch (e) {
      console.warn('소리를 낼 수 없는 기기입니다', e);
      return;
    }
    this.ctx = ctx;
    this.duck = ctx.createGain();
    this.musicOut = ctx.createGain();
    this.sfxOut = ctx.createGain();
    this.duck.connect(this.musicOut).connect(ctx.destination);
    this.sfxOut.connect(ctx.destination);
    this.applyVolume();
    this.power(true);
    this.begin();
  }

  /** 소리 길과 목록이 모두 준비됐으면 들려야 할 것을 받아 튼다. 이미 받은 것은 다시 받지 않는다 */
  private begin(): void {
    if (!this.ctx || Object.keys(this.tracks).length === 0) return;
    if (this.heard('sfx') && !this.sheet) {
      this.sheet = this.decode('sfx');
      this.sheet.then((b) => (this.clips = b), (e: unknown) => {
        this.sheet = null;
        console.warn('효과음을 받지 못했습니다', e);
      });
    }
    if (this.heard('music') && this.want && this.now?.name !== this.want) this.start(this.want);
  }

  setVolume(v: Volume): void {
    this.vol = { ...v };
    this.applyVolume();
    this.begin();
  }

  private applyVolume(): void {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    // 귀에는 제곱에 가깝게 들려 낮은 쪽을 더 잘게 나눈다
    this.musicOut.gain.setTargetAtTime(this.vol.mute ? 0 : this.vol.music ** 1.6, t, 0.03);
    this.sfxOut.gain.setTargetAtTime(this.vol.mute ? 0 : this.vol.sfx ** 1.6, t, 0.03);
  }

  private file(name: string): Promise<ArrayBuffer> {
    let p = this.files.get(name);
    if (!p) {
      // 그림보다 먼저 받아 시작을 늦추지 않게 한다
      p = fetch(assetUrl(`audio/${name}.mp3`), { signal: AbortSignal.timeout(60_000), priority: 'low' }).then((res) => {
        if (!res.ok) throw new Error(`소리를 받지 못했습니다: ${name} (${res.status})`);
        return res.arrayBuffer();
      });
      this.files.set(name, p);
      p.catch(() => this.files.delete(name));
    }
    return p;
  }

  private async decode(name: string): Promise<AudioBuffer> {
    // 풀고 나면 원본이 비워지므로 베껴서 넘긴다
    return this.ctx!.decodeAudioData((await this.file(name)).slice(0));
  }

  private song(name: string): Promise<AudioBuffer> {
    const p = this.songs.get(name) ?? this.decode(name);
    // 다시 쓴 곡을 맨 뒤로 보내 가장 오래된 것부터 버린다
    this.songs.delete(name);
    this.songs.set(name, p);
    p.catch(() => this.songs.delete(name));
    for (const old of [...this.songs.keys()].slice(0, Math.max(0, this.songs.size - KEEP_SONGS))) if (old !== this.now?.name) this.songs.delete(old);
    return p;
  }

  /** 첫 곡과 효과음을 미리 받아 둔다. 화면을 처음 누르는 순간부터 소리가 나게 한다 */
  warm(): void {
    for (const n of [this.heard('sfx') && 'sfx', this.heard('music') && this.want]) if (n) this.file(n).catch((e: unknown) => console.warn('소리를 받지 못했습니다', e));
  }

  /** 곧 쓸 곡을 미리 받아 둔다 */
  preload(...names: string[]): void {
    if (!this.ctx || !this.heard('music')) return;
    for (const n of names) if (this.tracks[n]) this.file(n).catch((e: unknown) => console.warn('음악을 받지 못했습니다', e));
  }

  /** 바로 이어 틀 곡을 미리 풀어 둔다. 휴대폰에서는 푸는 데도 시간이 걸린다 */
  ready(name: string): void {
    if (this.ctx && this.heard('music') && this.tracks[name]) this.song(name).catch((e: unknown) => console.warn('음악을 받지 못했습니다', e));
  }

  /** 배경 음악을 바꾼다. null이면 fade(초) 동안 잦아들며 끝난다 */
  music(name: string | null, fade = FADE): void {
    if (this.want === name) return;
    this.want = name;
    this.stop(fade);
    this.begin();
  }

  private start(name: string): void {
    const t = this.tracks[name];
    if (!t) {
      console.warn(`없는 곡입니다: ${name}`);
      return;
    }
    this.song(name).then(
      (buf) => {
        if (this.want !== name || this.now?.name === name) return;
        const ctx = this.ctx!;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.loop = t.end > t.start;
        src.loopStart = t.start;
        src.loopEnd = t.end;
        const gain = ctx.createGain();
        gain.gain.setValueAtTime(0.0001, ctx.currentTime);
        gain.gain.linearRampToValueAtTime(1, ctx.currentTime + FADE * 0.5);
        src.connect(gain).connect(this.duck);
        const from = RESUME.has(name) ? (this.marks.get(name) ?? 0) : 0;
        src.start(0, from);
        this.now = { name, src, gain, from: ctx.currentTime - from };
      },
      (e: unknown) => console.warn('음악을 받지 못했습니다', e),
    );
  }

  private stop(fade: number): void {
    if (!this.now || !this.ctx) return;
    const { src, gain, name, from } = this.now;
    this.now = null;
    const t = this.ctx.currentTime;
    const { start, end } = this.tracks[name]!;
    const at = t - from;
    this.marks.set(name, end > start && at > end ? start + ((at - start) % (end - start)) : at);
    gain.gain.cancelScheduledValues(t);
    gain.gain.setValueAtTime(gain.gain.value, t);
    gain.gain.linearRampToValueAtTime(0.0001, t + fade);
    src.stop(t + fade + 0.05);
  }

  private short(name: string): Promise<AudioBuffer> {
    let p = this.shorts.get(name);
    if (!p) {
      p = this.decode(name);
      this.shorts.set(name, p);
      p.catch(() => this.shorts.delete(name));
    }
    return p;
  }

  /** 승리, 합류처럼 한 번 나오는 짧은 곡. 그동안 배경 음악은 작아진다 */
  jingle(name: string): void {
    if (!this.ctx || !this.tracks[name] || !this.heard('music')) return;
    this.short(name).then(
      (buf) => {
        const ctx = this.ctx!;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.connect(this.musicOut);
        src.start();
        const t = ctx.currentTime;
        this.duck.gain.cancelScheduledValues(t);
        this.duck.gain.setTargetAtTime(DUCK, t, 0.05);
        this.duck.gain.setTargetAtTime(1, t + Math.max(0.3, buf.duration - 0.6), 0.35);
      },
      (e: unknown) => console.warn('짧은 곡을 받지 못했습니다', e),
    );
  }

  /**
   * 효과음. rate로 높이를 조금씩 바꾸면 되풀이해도 덜 물린다.
   * hit(초)를 주면 가장 크게 울리는 순간이 그때 오도록 기다렸다 틀거나 앞의 뜸을 건너뛴다. brief면 꼬리를 줄인다
   */
  play(name: string, o: { rate?: number; volume?: number; hit?: number; brief?: boolean } = {}): void {
    if (!this.ctx || !this.clips || !this.heard('sfx') || this.ctx.state !== 'running') return;
    const t = this.ctx.currentTime;
    if (t - (this.last.get(name) ?? -1) < 0.035) return;
    const takes = this.takes.get(name);
    if (!takes) {
      console.warn(`없는 효과음입니다: ${name}`);
      return;
    }
    this.last.set(name, t);
    const turn = this.turns.get(name) ?? 0;
    this.turns.set(name, turn + 1);
    const [at, length, peak] = takes[turn % takes.length]!;
    const rate = o.rate ?? 1;
    const volume = o.volume ?? 1;
    const wait = o.hit === undefined ? 0 : o.hit - peak / rate;
    const start = t + Math.max(0, wait);
    const skip = Math.max(0, -wait) * rate;
    const src = this.ctx.createBufferSource();
    src.buffer = this.clips;
    src.playbackRate.value = rate;
    const gain = this.ctx.createGain();
    // 중간부터 틀면 딱 소리가 나므로 아주 짧게 키운다
    gain.gain.setValueAtTime(skip > 0 ? 0 : volume, start);
    if (skip > 0) gain.gain.linearRampToValueAtTime(volume, start + 0.006);
    if (o.brief) {
      const cut = start + ((length - skip) / rate) * 0.6;
      gain.gain.setValueAtTime(volume, cut);
      gain.gain.linearRampToValueAtTime(0, cut + 0.12);
    }
    src.connect(gain).connect(this.sfxOut);
    src.start(start, at + skip, length - skip);
  }
}
