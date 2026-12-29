/** 정해진 시간 안에 몇 번까지 받을지. 메모리에만 두므로 서버를 다시 켜면 처음부터 센다 */
export interface Quota {
  max: number;
  /** 하나가 다시 차는 데 걸리는 시간(ms) */
  refill: number;
}

/** 이만큼 쌓이면 다 찬 것을 치운다 */
const CROWD = 10_000;

/** 열쇠마다 남은 횟수. 시간이 지나면 하나씩 다시 찬다 */
export class Limiter {
  private readonly left = new Map<string, { n: number; at: number }>();
  private readonly quota: Quota;
  private readonly now: () => number;
  constructor(quota: Quota, now: () => number = Date.now) {
    this.quota = quota;
    this.now = now;
  }

  private count(key: string): number {
    const x = this.left.get(key);
    return x ? Math.min(this.quota.max, x.n + (this.now() - x.at) / this.quota.refill) : this.quota.max;
  }

  /** 남은 것이 없으면 다시 해 볼 수 있을 때까지의 시간(ms). 남아 있으면 0 */
  wait(key: string): number {
    const n = this.count(key);
    return n >= 1 ? 0 : Math.ceil((1 - n) * this.quota.refill);
  }

  /** 하나를 쓴다. 쓸 것이 없었으면 false */
  take(key: string): boolean {
    const n = this.count(key);
    if (n < 1) return false;
    if (this.left.size >= CROWD) this.sweep();
    this.left.delete(key);
    this.left.set(key, { n: n - 1, at: this.now() });
    return true;
  }

  /** 쓴 것을 하나 돌려준다 */
  give(key: string): void {
    if (this.left.has(key)) this.left.set(key, { n: Math.min(this.quota.max, this.count(key) + 1), at: this.now() });
  }

  private sweep(): void {
    for (const key of this.left.keys()) if (this.count(key) >= this.quota.max) this.left.delete(key);
    // 다 찬 것을 치워도 넘치면 오래 안 쓴 것부터 버린다
    for (const key of this.left.keys()) if (this.left.size >= CROWD) this.left.delete(key);
  }
}
