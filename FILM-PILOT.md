# Reviewing a neatlogs short

Use a private thread in the existing bot. Start with the screen version before paying for a voice or illustrated take.

> Make a 30-second casual engineering film for X. Use the returns test project. Open on the refusal on day 46, then show the member policy, practice score and hidden results. Keep the four failures and open PR visible. Use captions only, two fictional speakers with initials and no music.

1. Read the first two lines aloud. The viewer should understand the policy conflict. Check the destinations, numbers, denominators and screen references in the plan. An unsupported claim goes back for revision.
2. Ask for the same plan with a single full-screen product recording, then with badges. Use **Change** to adjust a crop, replace a line, or ask for an explicit sketch. A revised brief needs a new review. The cache can reuse unchanged media.
3. For real people, use a shared private thread they can all access. Each named teammate presses **Approve my part** on the current plan. They can withdraw on that card before **Make it**. Only the requester starts the film. This approves a draft in that thread. Publication is separate.
4. Ask for a spoken cut only after reviewing the silent one. A registered speaker needs a matching voice agreement. If unavailable, keep captions or use a separately named fictional narrator. Never share a personal voice key.
5. On a phone, check both 16:9 and 9:16. Read every caption on mute, then listen to each speaker. A colleague should be able to say what failed, what improved and why the team still has work. Check that the proof stays visible when speakers change.

## What changed

Scout prepares evidence. The writer chooses a team story, lesson, product update, event or explicit skit. The editor uses supplied screens, optional small portraits and a separate caption area. The Judge sees the brief, source and annotations. Only generated art and clips go through the lettering check. It can miss stylized text or flag a patterned background. Check the actual export.

The plan fields and example are in [the writer guide](pack/film.md). For an exact script, give each line on its own row as `Name: "Words."`. The bot checks these pairs against the planned dialogue. Unstructured scripts still need a human comparison. Keep personal feedback in the author's existing reviewed voice setup. No new Slack permissions or second listener are required.

## Local checks

Run from the repo root with Python 3.12, requirements.txt and ffmpeg available.

```sh
python -B -m unittest discover -s tests -t . -q
```

For a real local render, use the existing film image with the editor installed. Set IMAGE to the local image tag. This runs the example in the writer guide with no network or live app data.

```sh
mkdir -p data/film-preview
docker run --rm --network none --shm-size 1g --entrypoint /opt/neatcontent/venv/bin/python \
  -v "$PWD:/src:ro" -v "$PWD/data/film-preview:/preview" -w /src -e PYTHONPATH=/src \
  -e NEATCONTENT_WORKERS=2 -e NEATCONTENT_SCENES=2 "$IMAGE" -B -m tests.test_direction --preview
```

Check the two MP4 files under data/film-preview. The fixture uses the bundled test project, a fictional narrator and no paid calls.

## Rollout and recovery

Agree the deploy window and check the film queue with the operator. Start with a private silent draft, then a two-person review and a single approved spoken draft. Older plans with teammate identities need replanning. Existing avatar records that lack the exact accepted drawing show initials until the owner approves a drawing again. A legacy voice without a resolvable matching owner needs review.

Keep the last working image available. If speaker checks, delivery or layout fail, pause new renders, let active work finish and coordinate rollback. Never replay queued approvals on an older renderer. No public posting or automatic deployment is part of the pilot.
