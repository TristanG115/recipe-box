<img src="docs/icon.png" width="72" alt="">

# Recipe Box

A very simple recipe app for Windows. Write a recipe, get one from a website, or find old ones on the computer. Print them on a full page, a recipe card or in a cookbook, and share them with your family.

![Your recipes](docs/home.png)

| Write | Print | Cook |
|---|---|---|
| ![](docs/write.png) | ![](docs/print.png) | ![](docs/cook.png) |

| History of a recipe | Filter and sort | Find old recipes |
|---|---|---|
| ![](docs/history.png) | ![](docs/filter.png) | ![](docs/find.png) |

A short tour starts the first time you open it.

## Install

Download **RecipeBoxSetup.exe** from the [latest release](../../releases/latest) and run it. It needs no administrator password, and everything the app needs is inside.

Windows may warn that the publisher is unknown, because the app is not signed. You can check your download against the SHA-256 in the release notes:

```powershell
Get-FileHash RecipeBoxSetup.exe
```

| What | Where |
|---|---|
| Recipes to open or print | `Documents\Recipe Box\My Recipes` |
| Data, daily backups, saved feedback | `Documents\Recipe Box\App data` |
| The program | `Recipe Box Program` in your user folder |

The files in `My Recipes` are copies for reading. Make changes in the app.

## Share recipes with family

Family recipes live in a small server you own, on Cloudflare's free plan. Anyone with the family link can see, add and change recipes. The server keeps every version and has no way to delete one. Nobody can get in without the link.

1. Make up a long random code, at least 20 letters and numbers.
2. Choose the button, sign in to Cloudflare, and enter the code as `FAMILY_CODE`.

   [![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/TristanG115/recipe-box/tree/main/family-server)
3. Your family link is the address Cloudflare gives you, then `/join/`, then the code. For example: `https://family-recipes.you.workers.dev/join/your-code`
4. In Recipe Box, open **Settings and help**, type your name, paste the link and join.

Or from a terminal:

```
cd family-server
npm install
npx wrangler deploy
npx wrangler secret put FAMILY_CODE
```

Treat the link like a house key: share it with family only, and never put it in this repository.

## Run from source

```
pip install -r requirements.txt pytest
python app/app.py
python -m pytest
```

The family tests also need `npm install` in `family-server`.

## Recipe types

The built-in types and kinds are in `app/web/types.json`. A type someone makes in the app travels with their recipe, so the whole family sees it.

## Release an update

1. Raise `VERSION` in `app/version.py`.
2. Add a section for it at the top of `CHANGELOG.md`. The app shows these lines after it updates.
3. Push to `main`.

GitHub Actions tests it on Windows, builds the installer, installs it, checks that it can update itself, and publishes the release. Installed copies update by themselves the next time they open. Each download is checked against the SHA-256 that GitHub lists before it runs.

## Feedback

In the app: **Settings and help**, then the last section, then paste a Discord webhook link. It is stored on that computer only.

## Where things are

| File | Does |
|---|---|
| `app/app.py` | Local server, storage, backups |
| `app/family.py`, `family-server/` | Sharing: the app's side and the server's side |
| `app/rparser.py`, `app/readers.py` | Turn text and old files into recipes |
| `app/scan.py` | Searches drives, read-only |
| `app/webimport.py` | Gets the recipe out of a web page |
| `app/updater.py`, `app/feedback.py` | Updates and feedback |
| `app/web/page.js` | Print styles, sizes, fitting, numbers, half and double |
| `app/web/app.js`, `app/web/more.js` | The screens |

## License

[MIT](LICENSE). Bundled parts keep their own licenses, in `app/licenses`.
