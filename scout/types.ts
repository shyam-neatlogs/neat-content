export type Source = "hn" | "x";
export interface Item {
  id: string; // `${source}:${nativeId}`
  source: Source;
  url: string;
  author: string;
  text: string;
  createdAt: string; // ISO 8601
  metrics: { score: number; comments: number; views?: number; reposts?: number };
  seenAt?: string; // set by the store: when these metrics were read
}
export interface SourceAdapter {
  name: Source;
  fetch(opts: { keywords: string[]; since: Date }): Promise<Item[]>;
}
export type CardKind = "repost" | "reply" | "post";
export type CardStatus = "pending" | "approved" | "skipped" | "done" | "failed" | "needs_login";
export interface Card {
  id: string;
  userId: string;
  kind: CardKind;
  itemId: string | null; // null only for kind "post"
  text: string; // empty for "repost"
  reason: string;
  evidence: string;
  status: CardStatus;
  resultUrl: string | null;
  createdAt: string;
}
export interface ScoutUser {
  slackUserId: string;
  name: string;
  xHandle: string;
  kernelProfile: string;
}
