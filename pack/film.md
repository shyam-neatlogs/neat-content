# Films: how to plan one

A film starts as a plan the person can read and see in their head. They approve it or change it. Only then is it made.
Write the plan to `./out/<n>/film.json`. Nothing else goes in that folder. The bot turns it into a card with times, draws
one picture per shot, and adds the buttons, so your message is one short line: what the film is about and the one thing
you assumed. Never paste the shots into your message.

## The story
1. Someone has a problem in the first second. No logo, no greeting, no slow opening.
2. One story, one idea, one object or running joke that stays from start to end.
3. People, not screens: 1 to 4 invented characters with a clear want. They never look like or are named after real people.
4. A turn in the middle: half a second of silence, then the answer. The product is the answer, once, and never explained at length.
5. One laugh early, one at the end. The last joke calls back to an early one.
6. The last shot says the brand: `neatlogs` in lower case, and one line from company.md.
7. Facts come only from the thread and company.md. A story may be invented, a number, customer or result may not. What is
   missing goes in `needs`.

## The shots
- 30 seconds unless they ask for another length, 60 at most. 8 to 12 shots for 30 seconds.
- 2 to 4 seconds a shot. Never the same framing twice in a row: wide, close-up, over the shoulder, top-down, low angle.
- Acted lines are slow: a line takes its words divided by 2.3, plus 0.9 seconds. 3 words need 2.5 seconds, 5 words 3, 7 words 4. Write shot
  lengths that hold the line, and make all shots add up to the length they asked for: fewer shots, not faster talking. Lines are how people talk: short, broken, funny.
- One speaker per shot. Shots with nobody speaking carry the action; use one every three or four shots.
- `see` is what a person would see on a phone with the sound off: who, where, what they do, their face, the light. Two
  sentences. Say what CHANGES during the shot. No abstract words ("shows the frustration of debugging"); say what frustration
  looks like here ("Dev slides down the chair until only the hair shows").
- `world` is drawn behind every shot. When a shot is somewhere else, or the room has changed (emptied, wrecked, morning now),
  describe that place in full in the shot's own `place`, and say what is no longer there.
- Everybody who appears in more than one shot belongs in `cast`, even without a line, or their face will change.
- Rich colour, one warm light and one cool light. Never a white room, a plain gradient or floating cards.
- `sound` is one real thing you can hear: a phone buzzing on wood, rain on glass. Leave it out when speech is enough.
- `text` is big words on the picture, 1 to 5 words, only when they add something the voice does not say.
- Never draw our product, or any app, or readable text, in `see`: the picture model would invent it. A laptop faces away from
  us and lights the face. Real screens are used only when the person attached one: then `"kind": "screen"` and
  `"file": "inputs/<name>"`.

## The file
    {
     "title": "3:07 AM",
     "idea": "An agent keeps refunding the same customer at night. Three engineers drown in logs until one opens neatlogs.",
     "ratio": "16:9",
     "world": "Small startup office at three in the morning, rain on a big window, one amber desk lamp, coral city lights outside",
     "style": "premium stylised 3D animated feature film",
     "music": "Tense, funny heist music: plucked strings, upright bass, ticking clock. Stops dead at the turn, then a warm groove",
     "cast": [
      {"name": "Dev", "looks": "mid twenties, messy curly black hair, thin moustache, mustard-yellow hoodie", "voice": "shyam"},
      {"name": "Meera", "looks": "about thirty, hair in a bun with a pencil in it, gold hoops, rust-orange jacket", "voice": "vasudha"}],
     "shots": [
      {"seconds": 2.5, "kind": "action", "camera": "Close-up at desk height, slow push in",
       "see": "A phone buzzes so hard it slides across the desk, its red light pulsing. Behind it Dev jerks awake with keyboard marks on one cheek.",
       "sound": "Phone buzzing on wood", "text": "refund #41"},
      {"seconds": 3, "kind": "talk", "camera": "Tight close-up", "who": "Dev", "how": "whispers, panicked",
       "line": "Guys. The agent won't stop refunding this guy.",
       "see": "Dev leans over the laptop, eyes huge, lit from below by the screen. The red light crosses one cheek."}],
     "needs": ["A recording of one real incident, if you want the product on screen"]
    }

- `kind`: `talk` (the speaker is on screen, mouth visible, facing us), `action` (something moves; a `line` may play over it),
  `screen` (their own attached picture).
- `voice`: a teammate whose voice we may use. The prompt does not list them; use `shyam`, `abhinav`, `akshay` or `vasudha`.
  Give the asker's own voice the main part. Different characters get different voices.
- `16:9` for LinkedIn, YouTube and the site, `9:16` for reels and shorts.

## When they ask for a change
Read the last film.json in `./out/`, change only what they asked, keep every other word the same (unchanged shots keep their
picture), and write the whole new file to the new folder.

## Before you save it, read it once as the viewer
Is the problem clear with the sound off? Would you watch second 4? Is there a shot nobody has seen before? Is any line something
no person would say? Fix those, then save.
