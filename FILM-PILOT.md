# Films led by screens: how to review one

A film with people and a story is what the bot makes by default. This page is about the second kind: a product walkthrough, a lesson, an event
recap or a team film, led by real screens, with or without speaker badges, spoken or with captions only. The writer uses it only when you ask for it.

> Make a 30 second product walkthrough for LinkedIn, captions only, no drawn people. Use the returns test project. Open on the refusal on day 46, then the member policy, the practice score and the hidden cases. Keep the four failures visible.

1. Read the first two lines. The problem should be clear. Check the numbers, what they are out of, and the screens in the plan.
2. Press **Change** or write what you want different. A small, clear fix of a finished film starts by itself and touches only its scene, as in every film.
3. Whoever asks for the film says yes by pressing **Make it**. Any other teammate in it presses **Approve my part** first. A change of the words, the claims or the voice asks
   them again; a better crop or camera does not. They can take their yes back until the film is out.
4. A teammate speaks only with their own agreed voice. Without one, use captions only or an invented narrator.
5. Watch it on a phone, on mute first. Can you say what failed, what got better and what still fails?

For your own script write one line per row as `Name: "Words."`. The bot checks that the plan keeps every line, in order, by the right speaker.

## What stops a film and what does not

- Stops: a speaker nobody knows, a voice without agreement, a voice take with broken word times, a missing yes. Only for this kind of film.
- Does not stop: possible invented writing in a drawing or a clip. On 59 real parts the check was wrong 15 times, so it tells the Judge where to look, and the Judge decides.

The fields and an example are in [the writer's guide](pack/film.md), under "A film led by screens".

## Checks

    python -B -m unittest discover -s tests -t . -q

To render the example of the guide with no network and no paid call, inside the film image:

    mkdir -p data/film-preview
    docker run --rm --network none --shm-size 1g --entrypoint /opt/neatcontent/venv/bin/python \
      -v "$PWD:/src:ro" -v "$PWD/data/film-preview:/preview" -w /src -e PYTHONPATH=/src "$IMAGE" -B -m tests.test_direction --preview
