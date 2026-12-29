import type { Item, SourceAdapter } from "../types.ts";

interface Hit { objectID: string; title: string | null; author: string; points: number | null; num_comments: number | null; created_at: string }

export function hnSource(fetchImpl: typeof fetch = fetch): SourceAdapter {
  async function search(query: string, since: Date): Promise<Item[]> {
    const params = new URLSearchParams({
      query, tags: "story", hitsPerPage: "100", numericFilters: `created_at_i>${Math.floor(since.getTime() / 1000)}`,
    });
    const res = await fetchImpl(`https://hn.algolia.com/api/v1/search_by_date?${params}`, { signal: AbortSignal.timeout(15_000) });
    if (!res.ok) {
      console.error(`hn: HTTP ${res.status} for "${query}"`);
      return [];
    }
    const { hits } = (await res.json()) as { hits: Hit[] };
    return hits.map((h) => ({
      id: `hn:${h.objectID}`,
      source: "hn",
      url: `https://news.ycombinator.com/item?id=${h.objectID}`,
      author: h.author,
      text: h.title ?? "",
      createdAt: h.created_at,
      metrics: { score: h.points ?? 0, comments: h.num_comments ?? 0 },
    }));
  }
  return {
    name: "hn",
    async fetch({ keywords, since }) {
      const found = (await Promise.all(keywords.map((k) => search(k, since)))).flat();
      return [...new Map(found.map((i) => [i.id, i])).values()];
    },
  };
}
