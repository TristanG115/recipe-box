<img src="docs/icon.png" width="72" alt="">

# Recipe Box

A very simple recipe app for Windows. Write a recipe, get one from a website, or find old ones on the computer. Print them on a full page, a recipe card or in a cookbook, and share them with your family.

![Your recipes](docs/home.png)

| Write | Print | Cook |
|---|---|---|
| ![](docs/write.png) | ![](docs/print.png) | ![](docs/cook.png) |

| History and scores | Families | Find old recipes |
|---|---|---|
| ![](docs/history.png) | ![](docs/families.png) | ![](docs/find.png) |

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

Shared recipes live on a small server that you own, on Cloudflare's free plan. One server can hold many families, and each is closed to the others.

**Who can get in**

- Nobody, until an owner invites them. Each invitation works once, for one person, for 7 days.
- Each person gets their own key when they accept. An owner can remove someone, and their key stops working at once.
- The server keeps only fingerprints of keys and invitations, so a copy of the database does not let anyone in.
- Recipes can be added and changed but not deleted. Every version is kept.
- Whoever runs the server can read its database, so use one run by someone you trust.

**Set up the server, once**

1. Make a free account at [cloudflare.com](https://dash.cloudflare.com/sign-up).
2. Make up a **start code**: at least 20 random letters and numbers, such as a password manager makes. Keep it to yourself.
3. Choose this button and sign in. When it asks for `START_CODE`, paste your code. Leave everything else as it is and deploy.

   [![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/TristanG115/recipe-box/tree/main/family-server)
4. Open the address Cloudflare gives you, such as `https://family-recipes.you.workers.dev`. It should say the server is running.

Or from a terminal with Node.js installed:

```
cd family-server
npm install
npx wrangler login
npx wrangler deploy
npx wrangler secret put START_CODE
```

**Start your family**

1. In Recipe Box, open **Settings and help** and find **Families**.
2. Type your name. For the link, use your server address, then `/start/`, then your start code: `https://family-recipes.you.workers.dev/start/your-start-code`
3. Name the family and choose **Start the family**.
4. Choose **Invite someone** for each person, and send each their own link privately.

**Let friends run their own family**

In your family, choose **More**, then **Let someone start their own family**, and send them that link. They get a separate, private collection on your server. They can also set up a server of their own with the steps above.

**If a family loses its only owner**

The person who runs the server can make a new owner invitation. The family's number is in the `families` table of the database.

```
curl -X POST https://YOUR-SERVER/v2/recover -d '{"code":"YOUR-START-CODE","family":"FAMILY-NUMBER"}'
```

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

GitHub Actions then does the rest, and stops if any step fails:

- tests sharing against the real server code
- clicks through every screen in Edge on Windows
- builds the installer, installs it, and checks that it starts and can update itself
- publishes the release with its SHA-256

A push that does not raise the version is tested the same way but not released.

Installed copies update by themselves the next time they open. Each download is checked against the SHA-256 that GitHub lists before it runs.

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
| `app/calories.py`, `app/foods.txt` | Estimates calories |
| `app/updater.py`, `app/feedback.py` | Updates and feedback |
| `app/web/page.js` | Print styles, sizes, fitting, numbers, half and double |
| `app/web/app.js`, `more.js`, `kitchen.js` | The screens |

## Calories

Estimates come from the list in `app/foods.txt`, based on public USDA figures. For other foods the app can ask the USDA's [FoodData Central](https://fdc.nal.usda.gov/), sending only the name of the food. They are a rough guide, not nutrition advice.

## License

[MIT](LICENSE). Bundled parts keep their own licenses, in `app/licenses`.
