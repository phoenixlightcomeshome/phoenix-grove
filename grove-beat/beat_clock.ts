export type HitGrade = 'PERFECT' | 'GOOD' | 'MISS';

export interface BeatNote {
  id: number;
  bar: number;
  beat: number;
  t: number; // Song time in seconds
  lane: 0 | 1 | 2 | 3;
  band: string;
}

export class BeatClockScorer {
  public score = 0;
  public streak = 0;
  public multiplier = 1;
  private hitIds = new Set<number>();

  constructor(private readonly sliceStartSec = 109.7143) {}

  public reset(): void {
    this.score = 0;
    this.streak = 0;
    this.multiplier = 1;
    this.hitIds.clear();
  }

  public judgeTap(lane: number, elapsedSliceSec: number, notes: BeatNote[]): { grade: HitGrade; note?: BeatNote } | null {
    const songSec = this.sliceStartSec + elapsedSliceSec;
    let best: { note: BeatNote; dtMs: number } | null = null;

    for (const n of notes) {
      if (n.lane !== lane || this.hitIds.has(n.id)) continue;
      const dtMs = Math.abs(n.t - songSec) * 1000;
      if (dtMs <= 120 && (!best || dtMs < best.dtMs)) best = { note: n, dtMs };
    }
    if (!best) return null;

    this.hitIds.add(best.note.id);
    if (best.dtMs <= 45) {
      this.streak++;
      this.multiplier = Math.min(4, 1 + Math.floor(this.streak / 8));
      this.score += 100 * this.multiplier;
      return { grade: 'PERFECT', note: best.note };
    }
    if (best.dtMs <= 100) {
      this.streak++;
      this.multiplier = Math.min(4, 1 + Math.floor(this.streak / 8));
      this.score += 60 * this.multiplier;
      return { grade: 'GOOD', note: best.note };
    }
    this.streak = 0;
    this.multiplier = 1;
    return { grade: 'MISS', note: best.note };
  }

  public sweepMissed(elapsedSliceSec: number, notes: BeatNote[]): number {
    const songSec = this.sliceStartSec + elapsedSliceSec;
    let misses = 0;
    for (const n of notes) {
      if (!this.hitIds.has(n.id) && (songSec - n.t) * 1000 > 120) {
        this.hitIds.add(n.id);
        this.streak = 0;
        this.multiplier = 1;
        misses++;
      }
    }
    return misses;
  }
}