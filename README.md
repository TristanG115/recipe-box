<img src="docs/icon.png" width="72" alt="">

# Recipe Box

A very simple recipe app for Windows, made for my grandpa. Write a recipe, get one from a website, or find old ones on the computer, then print it on a full page or a recipe card. It runs on his computer and needs no account.

![Page and print](docs/3-print.png)

| Home | Write | From a website |
|---|---|---|
| ![](docs/1-home.png) | ![](docs/2-write.png) | ![](docs/6-website-result.png) |

| Find old recipes | Preview | Feedback |
|---|---|---|
| ![](docs/7-find.png) | ![](docs/8-preview.png) | ![](docs/10-feedback.png) |

## Install

Download `RecipeBoxSetup.exe` from the latest release and run it. It installs for the current person, so it needs no administrator password.

| What | Where |
|---|---|
| Recipes to open or print | `Documents\Recipe Box\My Recipes` |
| Data, backups, saved feedback | `Documents\Recipe Box\App data` |
| The program | `Recipe Box Program` in the user folder |

The files in `My Recipes` are copies for reading. Make changes in the app.

## Run from source

```
pip install -r requirements.txt pytest
python app/app.py
python -m pytest
```

## Release an update

Raise `VERSION` in `app/version.py` and push to `main`. GitHub Actions tests it on Windows, builds the installer, checks that it installs and starts, and publishes a release. Installed copies then show **Update now**. The download is checked against the SHA-256 that GitHub lists before it runs.

Updates only reach installed copies while this repository is public, because they download without signing in.

## Feedback

In the app: Help and settings, then the setup section, then paste a Discord webhook link. The link is stored on that computer only. Do not commit it.

## Where things are

| File | Does |
|---|---|
| `app/app.py` | Local server and storage |
| `app/rparser.py` | Turns text into recipes |
| `app/readers.py` | Reads Word, Works, WordPerfect, RTF, PDF, Excel, email, HTML |
| `app/scan.py` | Searches drives, read-only |
| `app/webimport.py` | Gets the recipe out of a web page |
| `app/updater.py`, `app/feedback.py` | Updates and feedback |
| `app/web/page.js` | Print styles, sizes, fitting, ingredient numbers |
| `app/web/app.js` | The screens |

Bundled: Tesseract.js and html-to-image, plus fonts from Fontsource. Each keeps its own license.
