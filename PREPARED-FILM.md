# Inside neatlogs in Slack

This is a local, single-project renderer for approved footage. The launch brief selects this project. FFmpeg assembles the shots on request, syncs the audio, adds captions and decodes the result before the bot uploads it in the thread. The worker uses the existing bot token and user allowlist. It does not start another Socket Mode connection or change the hosted bot.

## Run a demo

On the Mac with the media, install the repo requirements into .venv and put FFmpeg on PATH. Use the existing local Slack secrets setup from HANDOVER.md. The bot must be a member of the chosen channel and able to read channel history and replies, write messages and upload files.

    scripts/prepared-film --channel "$CHANNEL_ID" --owner "$SLACK_USER_ID" --watch

1. In that channel send the plain text “We’re launching neatlogs. Show what happens behind the scenes. Make it funny.” Avoid selecting a live app mention, which would also trigger the hosted bot.
2. When the bot asks “How far behind the scenes?” reply **Go inside** in the thread.
3. Review the storyboard. **Change** toggles the ending before rendering. Reply **Make it** for the selected cut. These controls are text replies.
4. After the default Still Loading MP4 appears, reply **bhai paras ko ab rukne de** in the same thread for Water Break. The worker ends after the alternate upload. Slack can take a little longer to display large files.

Only the selected requester controls the project. By default the worker waits up to 20 minutes for a new brief and another 20 minutes for the conversation. Use --minutes to adjust. To process a specific existing request or resume after a timeout, replace --watch with --thread and the parent timestamp. Keep the state file. An upload marked upload_pending needs manual reconciliation against the thread before retrying to avoid duplicate posts.

## Private project

The default folder is ~/neat-content/data/prepared/inside-neatlogs. Set NEATCONTENT_HOME to override the data root. Keep all media, thread state and render outputs outside Git. Use only material cleared for the chosen audience.

- scene1 through scene6 each have an MP4 and a JPG storyboard still. Video frame counts are 288, 672, 480, 384, 312 and 120.
- slack.mp4 has 190 frames. running.mp4 has 32 frames, break.mp4 has 168 and logo.mp4 has 18. All video clips use compatible 1080p H.264 at 24 fps.
- mix.wav covers the first 2,446 frames. running.wav, break.wav and logo.wav match their clips. Use stereo 16-bit PCM at 48 kHz, 2,000 samples per channel per frame.
- original.srt ends with the Still loading! cue. The alternate replaces only that cue.

Run the offline tests with `.venv/bin/python -B -m unittest tests.test_prepared`.
