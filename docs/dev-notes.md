# Dev notes

While the walkthrough runs in development, F1 takes a picture of the game and opens a small window for a
note. The note goes to the "Dev notes" thread in T3 Code, where an agent fixes it. This page is for that agent.

For the owner:

- Start the game with `cd web && pnpm dev`, then open `localhost:5190/blockout.html` or `localhost:5190`.
- F1 opens the window. Enter or Send saves the note, Shift+Enter starts a new line, Esc closes it.
- If a note did not reach T3 Code, run `node web/tools/devnotes.mjs send`, or tell any agent in this
  project "process the dev notes".
- Every fix is its own commit on this computer. `git revert <commit>` takes back one fix and nothing else.

## Handling a note

A note is a request from the owner. Work on one at a time, oldest first. Commands run from the project folder.

1. **Take it:** `node web/tools/devnotes.mjs next`. It marks the note as being worked on, so nobody else takes
   it, and prints the note, where the visitor stood, what they pointed at, and recent errors. If it says that
   another note is still being worked on, check whether that was you (`next --resume <name>`). Otherwise stop
   and tell the owner.
2. **Look at the screenshot** before reading any code. It shows exactly what the owner saw.
3. **Find the cause and fix that,** following `AGENTS.md`. Change what the note asks for and nothing else.
   **If the note belongs to a later phase** (section 11 of `AGENTS.md`), do not build it now (owner). Write it into the
   room spec, or into `AGENTS.md` if it is about the whole project, with where to look in the videos, and finish the
   note with that. Fix now only what the blockout is for: sizes, positions, doors, walking, and missing or wrong pieces.
   Positions in the note are house coordinates, the same as in `house/`.
   - Something in the wrong place or missing: `house/layout/<room-id>.json` or `house/house.json`.
   - A shape or color in the blockout: `pipeline/forms.py`, `pipeline/shell.py`.
   - Walking, doors, controls, light: `web/src/`.
4. **Rebuild and check.** After a change in `house/` or `pipeline/`, rebuild the blockout (command in
   `AGENTS.md`). Then run the checks that cover the change: `pipeline/house.py check` for the house data,
   `node web/tools/test.mjs walk` for anything that can block a visitor, `npx tsc --noEmit` in `web/` for
   code. Nothing more: see "Testing" in `AGENTS.md`. Take a picture from the same spot (`web/tools/blockout-shots.mjs`) and compare it with the screenshot.
   The owner's page reloads by itself and comes back to the same spot.
5. **Finish it** with one of these. The summary is one or two plain sentences for the owner.
   - `node web/tools/devnotes.mjs done <name> --summary "..." <changed file> ...` commits only those files,
     with the note in the message, and marks the note as processed. Never commit a fix by hand.
   - `node web/tools/devnotes.mjs close <name> --summary "..."` if nothing had to change.
   - `node web/tools/devnotes.mjs ask <name> --question "..."` if the note is unclear or needs the owner's
     decision. Ask the same question in the thread and end your turn. After the answer: `next --resume <name>`.
6. **Run `next` again** until it says "No new notes". Then tell the owner in a few words what changed, with the
   commit of each fix.

## Rules

- **Do not push.** These commits stay on this computer until the owner says otherwise.
- If `done` says a file already had unfinished changes, another agent is working in it. Do not commit, stash, or
  undo their work. Take back your own edits in that file, use `ask`, and tell the owner.
- If `done` says the note contains something private, give a neutral version with `--public "..."`. It replaces
  the note in the commit message. The original stays in `.devnotes/`, which is never committed.
- Never open, copy, or send `.devnotes/` anywhere outside this computer.
- In a worktree, `devnotes.mjs` works with the notes of the main folder.
- Small edits to things that already exist do not need approval. Moving, adding, or removing a main piece of
  furniture does, unless the note itself asks for it.
- How it works: `web/src/dev/notes.ts` (window and screenshot), `web/tools/devnotes-plugin.mjs` (saving, and the
  guard that stops a release build containing any of it), `web/tools/devnotes.mjs` (commands).
