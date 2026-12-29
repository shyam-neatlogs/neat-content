# Private team film

A director can stage one reviewed team film on the existing Slack bot. The feature is dormant until an operator places a project file in the bot’s data directory. No second listener, background invitations or automatic publishing are involved.

## Participant workflow

1. DM **My avatar** to Neat Content. Choose **Preview existing avatar** when available or **Draw my avatar**. A new drawing uses the Slack profile image and film providers. A saved drawing can be reused in later team films. Preview uploads remain in the DM.
2. Choose **Use it**, **Draw again** or **Discard preview**. Previewing and saving a drawing are separate from agreeing to a film. Return to **My avatar** to remove it. Discard a pending preview first.
3. DM **Team film** to see the intended audience, your scenes, words and voice mode. Choose **Approve my part** or **Withdraw**. A new script, media file, drawing or voice can invalidate an approval. Open a new review after a change.
4. The director checks **Team film** for the entire roster. **Render private draft** appears only when everyone is ready. This spends media credits. Check every frame, voice and caption before any further sharing. A change or withdrawal during processing blocks delivery but cannot undo completed provider calls.

The director receives the draft in the originating DM. The reviewed team library is isolated from legacy story films. Removing a team avatar does not erase previously delivered drafts, cached production assets, or legacy enrollments.

## Operator setup

Keep all project inputs outside Git. Use the existing bot home and explicitly allow each participant in the listener configuration. Changing that allowlist grants general bot access. Coordinate any change with the owner. Do not use a wildcard just to run a pilot.

Stage approved recordings in `team-footage/` and the script in `team-film.json` under the bot home. Install the script last. One minimal example with invented IDs follows.

```json
{
  "title": "Two seats",
  "director": "U100",
  "audience": "Private draft for Sam",
  "audio": "captions",
  "world": "Daylight portrait studio with an orange chair",
  "cast": [
    {"id": "U100", "name": "Sam A", "group": "A"},
    {"id": "U200", "name": "Sam B", "group": "A"}
  ],
  "shots": [
    {"kind": "action", "seconds": 3, "players": ["U100", "U200"], "see": "Sam A and Sam B reach for one chair."},
    {"kind": "portrait", "seconds": 4, "players": ["U100", "U200"], "see": "Both in frame."},
    {"kind": "end", "seconds": 3, "players": [], "see": "End card.", "text": "Two seats"}
  ]
}
```

- Use unique Slack member IDs and distinct display names. List every visible person and speaker in each shot. Each group and generated shot can contain up to six people. A single edit supports up to 24 cast entries and 24 shots totaling up to 60 planned seconds. Shots last 1.25 to 8 seconds in quarter-second increments. Allow time for speech, which can extend shots.
- Use `talk` for a speaking character, `action` for movement, `screen` for an MP4 under `team-footage/` named by `proof`, `portrait` for a tiled contact print of everyone, and `end` for the wordmark. Supply `speaker` and `line` together. In `voice` mode each speaker needs an agreed voice linked to their own Slack ID. The other mode is `captions`.
- The contact print uses the face half of each approved sheet. For the sunglasses gag, use neutral portraits without sunglasses. Flag the initial wearer with `wears_glasses` and set `glasses` on the reverse shot. Adjust a member’s `eyes` array (center x, center y, width as fractions of the square crop) if needed. Recheck placement against the actual drawings.
- Review the complete offline cut before activating a script. Only the operator can stage or replace scripts and footage. The bot reads approvals again before rendering and uploading. The operator should retire old render caches under `team-cast/` according to team retention practice. Disable a project by removing the script after queued work is finished. Keep participant controls available while a review is active.

## Local verification

Run from the repository root with the existing film image or its editor dependencies available. The preview reads a separate project directory containing only the script and footage. It uses diagrams, captions and silent audio. No photo, model, voice or Slack access is needed.

```sh
python -m unittest tests.test_cast
python -m scripts.team_preview /path/to/project /path/to/output
```

Check `timing.mp4` for timing, legibility and shot order. Live provider behavior, face matching, lip sync and Slack delivery require a separate approved pilot.
