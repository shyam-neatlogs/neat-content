import type { Item, Source } from "./types.ts";

const FALLBACK: Record<Source, number> = { hn: 5, x: 200 };
const HOT = 3;

export function ratePerHour(item: Item, now: Date): number {
  // A stored item's metrics are as old as its last read, so its age is counted up to then.
  const until = item.seenAt ? Date.parse(item.seenAt) : now.getTime();
  const hours = (until - Date.parse(item.createdAt)) / 3_600_000;
  return (item.metrics.views ?? item.metrics.score) / Math.max(0.5, hours);
}

export function baseline(history: Item[], source: Source, now: Date): number {
  const rates = history.filter((i) => i.source === source).map((i) => ratePerHour(i, now)).sort((a, b) => a - b);
  if (rates.length < 20) return FALLBACK[source];
  const mid = rates.length >> 1;
  const median = rates.length % 2 ? rates[mid] : (rates[mid - 1] + rates[mid]) / 2;
  return median || FALLBACK[source];
}

export function rank(items: Item[], history: Item[], now: Date): { item: Item; heat: number }[] {
  const normal = { hn: baseline(history, "hn", now), x: baseline(history, "x", now) };
  return items
    .map((item) => ({ item, heat: ratePerHour(item, now) / normal[item.source] }))
    .filter((r) => r.heat >= HOT)
    .sort((a, b) => b.heat - a.heat);
}
