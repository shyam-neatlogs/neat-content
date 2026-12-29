# The film team

Agreed with Shyam on 29 Dec 2026. Anyone in the team asks for a film in Slack and gets one, without knowing how it works.

    Scout  ->  Script  ->  [Make it]  ->  Editor  ->  Judge  ->  the person
                                            ^           |
                                            '-- once ---'
    feedback on a finished film  ->  Editor  ->  Judge (those scenes)  ->  the person

| Who | What it does | How it runs |
|---|---|---|
| Scout | Finds facts and real product screens for the topic, in `pack/docs` and `pack/screens` | Claude, may only read |
| Script | Asks at most three questions when something important is open, then writes the plan | Claude, the thread's own session |
| Editor | Turns a wish into the smallest change (`change.json`), which code puts on the last plan | Claude, the thread's own session |
| Judge | Looks at frames of every shot and at what is really heard. Says what is wrong and how to repair it | Claude, fresh, may only read |

Code makes the pictures, voices, clips, sounds and cut. No agent has the media key or the network.
All of them can read the video skills in `pack/skills` (`scripts/refresh_skills.py` copies them from the laptop).

## Rules
- **A finished part is kept.** Every picture, voice, clip, sound and cut scene is kept by what it shows (`kept.py`), not by how we
  ask a model for it. Changing a prompt or the edit code never remakes a finished film. Only a changed shot, or a `redo`, does.
- **A clear fix starts at once.** No press needed when it touches at most three drawn shots, the scenes stay the same, and every
  new spoken or shown word is the person's own. Everything else is shown first and waits for Make it.
- **An unclear wish is asked about**, with buttons and a recommended answer. Never guessed, never asked twice.
- **Only changed scenes are cut again.** A film is cut scene by scene and joined without encoding it again.
- **The Judge sends work back once.** It may only touch the shots it named, and never the words. What is still wrong then is told.
- **A person's face and voice** are only used after that person said yes themselves.
