# Working on Recipe Box

Several chats and agents change this project at the same time, and they cannot see each other. GitHub is the only place they share, so each one says there what it is changing. These rules are for all of them, wherever they run.

## Before you change anything

1. Run `python tools/work.py`. It shows what everyone is working on, what is finished, and what waits for the next release.
2. Make a branch from the newest `origin/main`, or use the one you were given.
3. Say what you are going to do, before you do it:

   ```
   python tools/work.py start scan-photos --goal "Read a recipe from a photo" --files app/scan.py app/web/photo.js
   ```

   This writes `work/scan-photos.md` and pushes it. Name whole folders if you are not sure yet. If someone is in the same files, it tells you. Then work around them, or build on their branch. Do not redo their work.

This project is public, and so are the notes. Leave out names of family members, addresses, keys and server details.

If your work grows into other files, change the `Files:` line in your note and push it.

## When it is finished

1. Run `python tools/work.py update`. It brings in `main` and rebuilds the generated files, which otherwise conflict nearly every time.
2. Run the tests: `python tools/work.py test`, with anything pytest takes after it. It tests your work as the next version, and puts the version back. Plain `python -m pytest` fails on updates, because your work still has the number of the last release. GitHub's check does the same.
3. Say that it is done, with one plain line for each thing people will notice. These lines are shown in the app after an update:

   ```
   python tools/work.py done --new "Take a photo of a recipe card, and Recipe Box reads it."
   ```

   If nobody will notice, use `--nothing-new`.
4. Open a pull request to `main`. Merging it does not publish anything. It waits there with the other finished work.

One note is for one piece of work. Start a new one, with a new name, for the next.

## Never do these

- **Do not choose a version number.** Leave `app/version.py` and `CHANGELOG.md` alone, and do not call your work "1.25" in a branch, a title or a message. GitHub's check fails if you change them.
- **Do not release** unless Tristan asks for a release. Finishing your work is not a reason to.
- **Do not edit** `family-server/public/` or `family-server/src/version.js`. `python tools/web.py` writes them from `app/`.
- **Do not push to `main`**, and do not change someone else's branch or note.

## When Tristan asks for a release

One agent does it, for everyone:

1. Run `python tools/work.py`. Tell Tristan about work that is still going on, or finished but not on `main`, because it will not be in the release.
2. From the newest `origin/main`, on a branch of its own, run `python tools/work.py release`. It takes the next number, moves every note's lines into `CHANGELOG.md`, and removes the notes. For a small repair, give the number yourself: `release 1.25.1`.
3. Read the new lines in `CHANGELOG.md`. The app shows 12, so join small ones and put the most important first. Then run `python tools/web.py` and commit.
4. Push, open a pull request, and merge it when the checks pass. GitHub then tests, builds and publishes it. Check that it is on the releases page. GitHub then sends it to the Microsoft Store by itself (`tools/to_store.py`). If the release connects to something new or uses AI in a new way, say so in `installer/store_review.txt`, which Microsoft reads.
