"""The line of requests. Several are worked on at the same time, but never two that touch the same things.

Messages in one thread share a folder and build on each other, so they go one after the other, in order. Learning how somebody
writes rewrites their voice files, so it never runs next to another request of the same person. Everything else runs side by side.
"""
from __future__ import annotations

import os
import queue


def slots() -> int:
    raw = os.environ.get("NEATCONTENT_WORKERS", "")
    return min(max(int(raw), 1), 8) if raw.isdigit() else 4


def clash(a, b) -> bool:
    """These two must not run at the same time."""
    return (a.channel, a.thread) == (b.channel, b.thread) or a.user == b.user and "learn" in (a.kind, b.kind)


class Line(queue.Queue):
    def __init__(self, size: int | None = None):
        super().__init__()
        self.size = size or slots()  # how many workers there are
        self.running: list = []

    def take(self):
        """The oldest request that can start now. Waits until there is one. Call done() with it at the end."""
        with self.not_empty:
            while True:
                for i, job in enumerate(self.queue):
                    if not any(clash(job, o) for o in [*self.running, *list(self.queue)[:i]]):
                        del self.queue[i]
                        self.running.append(job)
                        return job
                self.not_empty.wait()

    def done(self, job) -> None:
        with self.mutex:
            self.running = [j for j in self.running if j is not job]
            self.not_empty.notify_all()  # the next one in its thread may start
        self.task_done()

    def is_running(self, job) -> bool:
        with self.mutex:
            return any(j is job for j in self.running)

    def ahead(self, job=None) -> tuple[int, bool]:
        """(how many must finish before this one starts, it waits for an earlier one in its own thread). No job: for a new one."""
        with self.mutex:
            waiting = list(self.queue)
            before = waiting[:next((i for i, j in enumerate(waiting) if j is job), len(waiting))]
            if job is not None and any(clash(job, o) for o in [*self.running, *before]):
                return 1, True
            return max(len(self.running) + len(before) - self.size + 1, 0), False
