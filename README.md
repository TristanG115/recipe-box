![Recipe Box: your family's recipes, in one simple place](docs/banner.webp)

# Recipe Box

A very simple recipe app for Windows, with a web version for phones and everything else. Write a recipe, get one from a website, or find old ones on the computer. Print them on a full page, a recipe card or in a cookbook, and share them with your family. It is free, with no ads and no accounts.

<a href="https://apps.microsoft.com/detail/9msq97hmgr5t"><img src="docs/store.svg" height="56" alt="Get it from the Microsoft Store"></a>

Or [download it from GitHub](../../releases/latest). [Which one?](#install)

[Use it on a phone](#use-it-on-a-phone) · [Share with family](#share-recipes-with-family) · [Print a cookbook](#make-a-cookbook) · [Privacy](PRIVACY.md)

<a href="https://ko-fi.com/tristang115"><img src="docs/coffee.svg" height="44" alt="Buy me a coffee"></a>

## What it looks like

Your recipes on the left, and the open one beside them.

![Your recipes, with honey walnut pancakes open](docs/home.webp)

| Or as picture cards | Follow along while you cook |
|---|---|
| ![Recipes as picture cards](docs/cards.webp) | ![Following a recipe, step by step](docs/cook.webp) |

| Write a recipe | Choose how it prints |
|---|---|
| ![Writing a recipe](docs/write.webp) | ![Choosing how it prints](docs/print.webp) |

**On a phone**

![On a phone: the list, a recipe, and following along](docs/phone.webp)

**Printed, in the homemade styles**

![Six recipes in the homemade styles](docs/styles.webp)

<details>
<summary><b>More screens:</b> families, history, old recipes and settings</summary>

| Families | History and scores |
|---|---|
| ![A family](docs/families.webp) | ![Every time it was made](docs/history.webp) |

| Find old recipes | Settings |
|---|---|
| ![Recipes found on the computer](docs/find.webp) | ![The settings](docs/settings.webp) |

</details>

A short tour starts the first time you open it.

## Install

**[From the Microsoft Store](https://apps.microsoft.com/detail/9msq97hmgr5t)** is the easiest. Press **Get**, and that is all. Windows shows no warning, and the Store keeps it up to date.

**From GitHub:** download **RecipeBoxSetup.exe** from the [latest release](../../releases/latest) and run it. It needs no administrator password, and everything the app needs is inside. It updates itself, often some days before the Store, because Microsoft checks each version first.

One of the two is enough. Your recipes are in the same place either way.

Windows may warn that the publisher of the GitHub download is unknown, because that file is not signed. Choose **More info**, then **Run anyway**. You can check your download against the SHA-256 in the release notes:

```powershell
Get-FileHash RecipeBoxSetup.exe
```

| What | Where |
|---|---|
| Recipes to open or print | `Documents\Recipe Box\My Recipes` |
| Data, daily backups, saved feedback | `Documents\Recipe Box\App data` |
| The program, from GitHub | `Recipe Box Program` in your user folder |

The files in `My Recipes` are copies for reading. Make changes in the app.

## Make your own style

On the print page, or in a cookbook, choose **Make my own from this** under the styles. Add our doodles, draw your own, or add pictures, then drag them where you like. You can also change the colors, the lettering and the background. Our own styles are never changed.

Styles you make are on your computer and your phone, and are part of the backups. Press **Share** to let a family use one, or to save it as a file that anyone can open.

## Recipes from posts

Press **Add a recipe**, then **Get it from a link**. Paste the link of a post, or all the words you copied with it. Recipe Box finds the ingredients and directions, leaves out greetings, hashtags and "follow for more", and keeps the link.

- **Pinterest:** it follows the pin to the page with the recipe. If that page cannot be read, it uses the ingredients on the pin.
- **Facebook videos:** it reads the post, follows a link to the recipe, and reads the video's closed captions when the page has them.
- **YouTube and Lemon8:** it reads the words under the post.
- **Instagram and TikTok:** these usually do not show a post to other apps. Recipe Box then asks you to copy the words under the post and paste them. It never signs in or goes around a block.

**What is said in a video**

After reading a post, choose **Check it against the video**. Paste the transcript (on YouTube: **more**, then **Show transcript**), or choose a video that you saved. Recipe Box fills in amounts that are missing and tells you where the video and the post differ. A recipe that is only spoken can be made the same way.

**From a photo**

Press **Add a recipe**, then **Take or choose a photo**. A recipe card, a page of a cookbook or a screenshot will do, and up to 4 photos of one recipe can go together. On a computer you can also drag photos in. Your phone or computer reads printed words by itself. Handwriting, and photos that are hard to read, are read by your family's server, if you are in a family on one. The photo stays beside the recipe while you check it.

**Photos of a recipe**

When a recipe comes from a link, Recipe Box shows the photos of that page, and you pick one or more. The first one shows in your list. For a recipe without a photo, press **Add a photo**: take your own, or look for free photos of similar dishes on Wikimedia Commons. Those show who took them, and are not printed unless you want that. **Fit or fix it** moves, turns, enlarges or lightens a photo, and cuts it to the same shape as the others.

When you press **I made this**, you can add up to 6 photos of how it came out. The recipe shows them with everyone's scores and notes, over the years. Photos are made small first, about 100 to 200 KB each, so there is room for a few thousand on a free server. When a server is almost full it takes no more photos, and recipes still go through.

**The original of an old recipe**

When you accept an old recipe, a copy of its file stays with it. Press **See the original** to compare at any time. A small page beside a name in the list shows which recipes have one. Nothing you change in the recipe or its photo changes the original. If you look for old recipes again, Recipe Box recognizes the ones you already have, adds their originals if those are missing, and tells you which ones. When it is not sure, it asks you.

**The second reading**

If you are in a family on a server, the server reads each post a second time with an open AI model that Cloudflare runs. Recipe Box then checks every ingredient and number in that answer against the words of the post. Something that is not in the post is left out or marked for you to check. Hearing a saved video uses the server too. Both stay inside what Cloudflare gives for free each day. When that is used up, Recipe Box goes on with its own reading.

The server keeps its own count of the free AI use and stops at 9,000 of the 10,000 units Cloudflare gives each day. On Cloudflare's free plan there is nothing to pay in any case: past the free part, it only stops working until the next day. The count does not include other AI programs you run in the same Cloudflare account.

**Find them again:** choose **Filter and sort**, then **Came from**.

On Android, install the phone version and it appears in the Share list. On an iPhone, a Shortcut does the same: get it under **More**, under **Save from the Share button**. It comes without an address, and asks for yours when you add it. Never pass on a shortcut that has your own address in it.

### Posts that do not open

Instagram, and sometimes other apps, do not show every post to Recipe Box. Then the link is kept right away, a helper reads the post, and the recipe fills itself in a few seconds later. Until then, the link still opens the post. There is nothing to set up. The screen for a link shows if posts can be read right now. Without contact with the server, or without a signal, the link is saved all the same, and the recipe fills itself in when there is contact again. On an iPhone you can also add **Save to Recipe Box** to the Share button, under **More**, so you do not even open the app.

**If you run your own server**, the helper is one small program for a Linux computer that is always on. Without it, everything else works.

1. On that computer, see if it can read posts, and then set it up:
   ```
   curl -fsSLO https://your-server/app/recipebox-helper.py
   python3 recipebox-helper.py test
   python3 recipebox-helper.py install https://your-server
   ```
2. It shows a key. In Cloudflare, add it as a **Secret** named `HELPER_KEY`, and deploy.

To update the helper later, do step 1 again. It keeps its key, so there is nothing to change in Cloudflare.

The [helper](family-server/home/recipebox-helper.py) asks your server for links and opens nothing else: only posts on the apps in its list, never anything on your own network. It does not sign in anywhere and opens no ports. It reads one post at a time, and stops for half an hour if an app says no. The apps have their own rules about reading posts this way, so whether to use it is up to you.

## Timers

While you follow along, press the time in a step, such as **Start 10 minutes**. On a Windows computer, the timer is handed to Windows, so it rings even after Recipe Box is closed. The computer has to be on and awake.

The first time on a phone, it asks what should happen when the phone is locked:

- **The iPhone's own timer.** Rings like an alarm, even on silent. Apple only allows this through a Shortcut, so each iPhone sets it up once. The app shows the steps under **More**, **When a timer is done**.
- **A notification.** Shows up to five times until you press it. On an iPhone, Recipe Box has to be on the home screen, and the notification may be quiet.

## Shopping list

On any recipe, press **Add to shopping list**. The same thing from two recipes is added together. You can check things off there, copy the list, share it, or on an iPhone send it to a list in Reminders. Your list is the same on your computer and phone. If you do not use it, turn it off in **Settings**, and it is hidden everywhere. Cookbooks can be hidden the same way.

## Make a cookbook

![Two pages of a cookbook](docs/cookbook.webp)

Choose **Cookbooks** on the first screen. Pick the recipes, what to show with them, and a style, then print it for a binder.

- Recipe Box remembers what was printed for each cookbook. Later it prints only the new and changed pages, with a sheet that says which to swap, add and take out.
- A recipe keeps its page number for good. New ones go at the back, and extra pages are numbered 12b and 12c, so nothing else moves. The contents page sorts them by type.
- You can keep several, such as one for yourself and one for each person you print for. They are kept on the computer that made them, and are part of its backups.

### Have it made into a real book

In a cookbook, press **Have it made into a book**. It makes PDF files of the whole book: one file for a print shop near you, or two (inside and cover) for an online book printer such as Lulu, in US Letter size, coil bound or paperback. Make them on a computer, and order one copy first.

## Translate a recipe

Open a recipe, then choose **Translate** in its menu (the three dots). On a computer there is also a button beside the recipe while you write it. Choose the language. The translation opens beside the first recipe, or on a phone one at a time, and you can print it or save it as a recipe of its own. The first recipe is never changed.

There are 19 languages: English, Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Norwegian, Danish, Polish, Ukrainian, Russian, Arabic, Hindi, Chinese, Japanese, Korean and Vietnamese.

- **Your family's server does it**, with the same open AI model that reads posts, inside what Cloudflare gives for free each day. Without a family server, Edge and Chrome on a computer can often do it by themselves, and then the words stay on that computer.
- **Numbers cannot change.** Amounts and the link are never sent to be translated. Every number, time and temperature in the directions is compared with the first recipe. If one is different, that part is asked for once more, and if it is still different it stays in the first language and Recipe Box tells you where.
- **Measures come from a list**, not from the AI, so a tablespoon cannot become a teaspoon. Cups stay cups: amounts are not converted.
- A computer can still choose a wrong word. Look a translation over before you cook from it.

## Save from any website

Instagram, Facebook and TikTok often do not show a post to other programs, even when you are signed in. So the browser can do it instead. In **Settings**, under **Adding recipes**, press **Get the Save button** and drag it to your row of bookmarks. On any post, video or website, press it, and the recipe opens in Recipe Box.

- It reads the page you are looking at, as you see it. Recipe Box never signs in anywhere, and never sees a password.
- It is not made for a list of websites. It looks for the smallest part of the page that holds most of the amounts, so it works on ones it has never seen.
- If you select words first, it takes exactly those. If a transcript or captions are open, it checks the amounts against what is said.

On a computer, Recipe Box opens in a window of its own, and you can pin it to the taskbar. The window is drawn by WebView2, a part of Windows. If a computer does not have it, Recipe Box offers to get it from Microsoft. The Save button works in the browser you normally use, and brings the recipe to that window.

## Use it on a phone

There is a web version for phones, tablets, Macs and anything else with a browser. It is free, and there is no app store. Any family server runs one, at `https://your-server/app/`.

**Someone new**

1. In your own Recipe Box, open **Family**, then press **Invite someone**. On a phone, press **Add a person or a phone**, then **Someone else**.
2. They point their phone's camera at the square, open the link, and type their name. They are in, with everything the family shares.

**Your own phone**

1. In Recipe Box on the computer, open **Settings**, then **On your phone**, and press **Show me the steps**. If you are not in a family yet, it can make a private place for your recipes first, when the server has room.
2. Point the phone's camera at the square (a QR code), open the link, and press **Open my recipes**. The computer says when the phone is connected.
3. Add it to the home screen. The steps for an iPhone and for Android are beside the square.

From another phone, choose **Family**, **Add a person or a phone**, then **Me, on another phone or computer**. You stay one person.

**On the phone first, then on a computer:** on the phone, press **More**, then **Use it on a computer**. It shows a code. A new Recipe Box on a computer asks if you already have it on your phone. Press **Yes** and type the code. Later, it is in **Settings**, **On your phone**. If your recipes were only on the phone, it makes a private place for them first, when the server has room.

**Someone who is not family:** press **More**, then **Share Recipe Box**. The square there only opens the app. Whoever scans it does not join your family and cannot see your recipes, and can start a family of their own when the server has room.

**On a Windows computer,** or without a camera: press **Show a code** there. In Recipe Box on the other computer, open **Join a family** and type it, such as `K7M2-PQ4X`. A code for someone else works once within a day. A code for yourself works once within an hour, and your name, recipes, cookbooks, styles and shopping list are there right away. There is no account and no password.

**Without a family:** open the web version, type your name and press **Start**. The recipes are kept on that phone only, so save a copy now and then. On an iPhone, add it to the Home Screen first and start from the new icon, because Safari and the icon keep their things apart. You can join a family later, and choose whether your recipes come along.

**Add it to the home screen.** On an iPhone: the three dots beside the address, then **Share**, then **Add to Home Screen**. Without the dots, press the Share button itself. On Android: the browser's menu, then **Install app**.

Press a recipe to read it, then **Follow along**. First it lists everything to get out. Then it goes through the directions. Press a step when it is done, or an underlined word to see how much of it you need. To make another amount, press Half, Double or **Other**, where you can type a number, or say what you have, such as 1 egg. It keeps a copy of everything on the phone, so it opens without a signal and sends your changes later. New versions arrive by themselves.

Each phone gets a key of its own. If one is lost, open **Settings**, then **On your phone**, on your computer, and remove it from the list. A phone can invite people, but cannot delete a family or hand it over.

## Share recipes with family

In the app, press **Family**, then **Create a family**. It walks you through either way of keeping one:

| | Shared folder | Your own server |
|---|---|---|
| Kept in | Google Drive, OneDrive or Dropbox | Cloudflare's free plan |
| People get in by | Being given the folder | Opening an invitation link |
| Outside the app | Anyone with the folder can delete its files | Nobody but you can reach the files |

You can be in several families and choose which ones each recipe goes to.

**Who can do what**

- **Everyone** can add and change recipes, with pictures. Every version is kept.
- **Owners** can also invite people and remove members.
- **The person in charge**, who created the family, is the only one who can delete a recipe or the family, or remove an owner. They can hand this over to someone else.
- A deleted recipe or family waits 30 days first, and can be brought back until then.

In a shared folder the app follows these rules, but the drive itself does not enforce them. Use a server if that matters.

**Names and numbers.** Everyone types a name, and two people in a family cannot use the same one. Each person also has a number that never changes, so a new name shows up everywhere, on everything they wrote before. If someone joins with a name that is taken, Recipe Box asks if it is the same person on a new device. Then they have to say yes on a device that is already in.

**How a server keeps people out**

- Each invitation works once, for one person, for 7 days. A code lasts a day, or an hour if it lets in a device of your own, and only 60 can be tried from one place in a day.
- Each person gets their own key. When someone is removed, their key stops working at once.
- Only fingerprints of keys and invitations are stored, so a copy of the database does not let anyone in.
- Whoever runs the server can read its database, so use one run by someone you trust.

**Set up a server, once**

The app shows these steps too.

1. Make a free account at [cloudflare.com](https://dash.cloudflare.com/sign-up) and at [github.com](https://github.com/signup).
2. Save the **start code** the app shows you, or make one up: at least 20 random letters and numbers. Keep it to yourself. If you lose it, you do not have to start over: in Cloudflare, open your Worker, then **Settings**, **Variables and Secrets**, change `START_CODE`, and choose **Deploy**.
3. Choose this button and sign in. When it asks for `START_CODE`, paste your code. Leave everything else as it is and deploy.

   [![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/TristanG115/recipe-box/tree/main/family-server)
4. In the app, choose **Create a family**, then **On your own free server**, and paste the address Cloudflare gives you.

Or from a terminal with Node.js installed:

```
cd family-server
npm install
npx wrangler login
npx wrangler deploy
npx wrangler secret put START_CODE
```

**See how it is doing**

Open your family, then **More**, then **My server**. It shows how much of the free plan is used, all families, and how many people use them. It needs the 6-digit code from your authenticator app. You can look on your phone too, but pausing or deleting a family only works on your computer.

There you can also **let anyone start a family** on your server, up to a number you choose. It is off until you turn it on. Whoever starts one can invite others, never sees other families, and can keep up to 120 pictures. You can turn it off again at any time, and the families that exist stay.

**Updates**

A server updates itself, with the web version, once the file [`update.yml`](family-server/.github/workflows/update.yml) is in its copy on GitHub. Cloudflare leaves that file out when it makes the copy, so you add it once: the app shows how when you create a family on a server, and opens a page on GitHub where everything is filled in. After that:

- Four times a day it looks for a new release. The server of this project's owner gets it first, and all others a day later.
- The new version is checked before anything changes. If it could remove stored recipes, points to another database, is older, or is not complete, the server stays as it is and GitHub emails you.
- Cloudflare puts it online. If that fails, the old version simply keeps running.
- To update at once: **Actions**, **Keep the family server up to date**, **Run workflow**. To stop updates: the three dots there, **Disable workflow**.
- `https://your-server/version` shows which version is running, and `"guarded": true` when the protection below is in place.

**Why an update cannot lose recipes**

- The database refuses it. Rules inside the database itself (`GUARDS` in `src/index.js`) stop any version of the server from changing or deleting a saved recipe, unless it was 30 days in the trash.
- No release goes out before `tests/test_upgrades.py` passes. It fills a server and a computer with every release there has ever been, updates each one to the newest, one by one and in a single step, and compares everything that was stored.
- On a computer, the first start of a new version makes a full copy first, in `App data\backups`, and compares afterwards. Anything missing is put back.
- Cloudflare keeps 7 days of history on the free plan. To go back: `npx wrangler d1 time-travel restore family-recipes --timestamp=2026-12-30T10:00:00Z`. This also undoes everything people did since then.

**Hear what people think, from phones too**

Feedback goes to one person: whoever makes this app. Anyone who uses it can press **Send feedback**, on a computer or a phone, with or without a family, and on any family's server. The maker gets it by email, with the picture and a file of details that help to find a problem. If the person typed an email address, pressing Reply answers them. This part is only for the maker, or for someone running their own version of the app. You do not need a domain name.

1. Make a free account at [Resend](https://resend.com) **with the email address that should get the feedback**. Without a domain, Resend delivers only to that address.
2. In Resend, open **API Keys**, choose **Create API Key**, and copy it.
3. In Cloudflare, open your server's Worker, then **Settings**, then **Variables and Secrets**. Add two, both of the type **Secret**: `RESEND_KEY` with the key, and `FEEDBACK_EMAIL` with the same email address. Then press **Deploy**. The variables under **Settings**, then **Build** are something else, and the server cannot see those. If something is missing, Recipe Box names it when you send feedback from the computer that made the server.

4. Put the address of that server, such as `https://name.account.workers.dev`, in [`feedback.json`](feedback.json) in this project. Every copy of the app looks there, so nothing else has to change.

**Links that did not work** come in by themselves. When Recipe Box cannot make a recipe from a link, it tells that same server: the link, what went wrong and the words it could read there, never who it was. The server keeps each link once and sends one email a day at most, with everything new since the last one, at least an hour after a link came in. A link that still fails in a newer version is listed again. Anyone can turn this off in **Settings**, under **Help**, **Links that do not work**. It needs no extra setup.

Keep the key and the email address out of the code, because the copy of the server in your GitHub account may be public. If the first email is missing, look in the spam folder. Or, for a private Discord channel, add the secret `FEEDBACK_WEBHOOK` with its webhook link. The picture and the details come only by email. To keep junk away, one internet connection can send 12 a day without a family, one person in a family 20, and everyone without a family together 80.

**Look after every family on your server**

In the family you started with your start code, choose **More**, then **Manage all families on this server**. It needs both that computer and a 6-digit code from your phone, and the app shows how to set that up. You can see each family's name, people and number of recipes, pause it, invite someone to take charge of it, or delete it after 30 days. You cannot see recipes there. No more than 3 families can be deleted in a day, and each family can see what you did.

It is off until you add the `ADMIN_TOTP` secret. The app shows a square for your authenticator app and the key to give your server. If your phone has no code for Recipe Box, or you have a new phone, press **My phone has no code for Recipe Box** where it asks for the code. Turn on two-step sign-in for your Cloudflare and GitHub accounts too, because whoever gets into those controls the server.

If the person in charge loses their computer, that invitation is how they get back in. If it was you, and you lost the computer you manage the server from, open a terminal:

```
curl -X POST https://YOUR-SERVER/v2/recover -d '{"code":"YOUR-START-CODE","family":"FAMILY-NUMBER"}'
```

It replies with a code. To manage every family from the new computer, also create a family there with your start code. Your invitation link is `https://YOUR-SERVER/join/THAT-CODE`. The family's number is in the `families` table of the database in Cloudflare.

To let a friend start a family on your server, choose **More**, then **Let someone start their own family**.

**Send invitations from the server**

Without any setup, the app writes the email for you to send from your own address. To have the server send it, you need a domain name and a [Resend](https://resend.com) account. Add two secrets to the server: `RESEND_KEY`, and `MAIL_FROM`, such as `Recipe Box <invite@yourdomain.com>`.

## Run from source

```
pip install -r requirements.txt pytest
python app/app.py
python tools/work.py test
```

The family tests also need `npm install` in `family-server`.

## Recipe types

The built-in types and kinds are in `app/web/types.json`. A type someone makes in the app travels with their recipe, so the whole family sees it.

## Release an update

Finished work collects on `main` and goes out together, as one version. Each piece of work has a note in `work/` that says who is changing what, and what people will notice.

1. See what is waiting: `python tools/work.py`
2. On a new branch from `main`: `python tools/work.py release`. It picks the next version and moves the notes into `CHANGELOG.md`. The app shows these lines after it updates.
3. Merge that branch into `main`.

[`AGENTS.md`](AGENTS.md) has the rules for everyone who changes this project, people and AI agents alike.

If you changed anything in `app/web`, run `python tools/web.py` first. It rebuilds the web version, and the tests fail if it is old.

GitHub Actions then does the rest, all parts at the same time, and publishes nothing if any of them fails:

- tests sharing against the real server code
- clicks through every screen in Edge on Windows
- builds the installer, installs it, and checks that it starts and can update itself
- publishes the release with its SHA-256

A push that does not raise the version is tested the same way but not released.

Installed copies look for a new version each time they open, and install it by themselves. Each download is checked against the SHA-256 that GitHub lists before it runs.

## Feedback

Press **Send feedback** in **Settings**, under **Help**, or at the top while you write. It goes to the person who makes this app. If it cannot be sent, it waits on that computer and is sent the next time the app opens. The setup is under **Hear what people think** above.

## Where things are

| File | Does |
|---|---|
| `app/app.py` | Local server, storage, backups |
| `app/web/nutrition.js` | Protein, vitamins and the rest. `app/web/nutrients.json` holds the common foods, written by `tools/nutrients.py` |
| `app/web/pictures.js`, `tools/live_photos.py` | Picking and cutting photos, free photos of a dish, and the original of an old recipe |
| `app/web/kitchen.js` | Scores, calories, choosing and moving folders |
| `app/web/art.js`, `theme.js` | The homemade styles, and making your own |
| `app/web/kit.js` | Timers, the shopping list, sharing styles, and book files |
| `app/web/reader.js`, `tools/check_reader.py` | Takes the recipe out of a web page, and tries that on over a thousand real ones |
| `app/web/online.js`, `text.js`, `tools/web.py` | The web version |
| `tools/work.py`, `work/` | Who is working on what, and making a release from it |
| `app/folderhost.py` | Families kept in a shared folder |
| `app/family.py`, `family-server/` | Sharing: the app's side and the server's side |
| `app/rparser.py`, `app/readers.py` | Turn text and old files into recipes |
| `app/web/post.js` | Finds the recipe in the words of a post or a video, and compares two readings |
| `app/web/links.js` | The screens for that, and hearing a saved video |
| `app/alarm.py` | Hands timers to Windows |
| `app/web/translate.js` | A recipe in another language, and the check of its numbers |
| `app/scan.py`, `app/again.py` | Searches drives, read-only, and recognizes what is already there |
| `app/apart.py` | Runs the search for old recipes in a process of its own. When it crashes or gets stuck there, it goes on without that folder or file, and Recipe Box keeps running |
| `app/oldprogram.py` | Reads the cookbooks of The Recipe Processor |
| `app/webimport.py` | Fetches a web page |
| `app/calories.py`, `app/foods.txt` | Estimates calories |
| `app/updater.py`, `app/feedback.py` | Updates and feedback |
| `app/web/page.js` | Print styles, sizes, fitting, numbers, half and double |
| `app/web/home.js`, `family-server/home` | Posts that the helper of a server reads |
| `app/web/sizes.js` | Any other size, or as much as there is of one thing |
| `app/web/app.js`, `more.js`, `family.js`, `book.js` | The screens |

## Calories and nutrition

Estimates come from the list in `app/foods.txt`, based on public USDA figures. For other foods the app can ask the USDA's [FoodData Central](https://fdc.nal.usda.gov/), sending only the name of the food. They are a rough guide, not nutrition advice.

Protein, carbs, fat, vitamins and minerals come from FoodData Central too. For the common foods in `foods.txt` they come with the app, in `app/web/nutrients.json`, so nobody has to ask. `tools/nutrients.txt` says which USDA listing each one is. Any other food is asked for through a family server. The server keeps every answer in its own database, in the table `pantry`, and all families on it share them. So each food is asked for once, and again after a year. Apps keep the answers as well.

**Your own USDA key.** Without one, the server can only ask about 25 new foods an hour. With one, 900.

1. Get a free key at [fdc.nal.usda.gov](https://fdc.nal.usda.gov/api-key-signup.html).
2. In Cloudflare, open your server's Worker, then **Settings**, then **Variables and Secrets**. Add `FOOD_KEY`, of the type **Secret**, paste the key, and press **Deploy**. The variables under **Build** are something else.

Or from a terminal: `npx wrangler secret put FOOD_KEY`. The key stays on the server. Never put it in this project, because anyone can read that.

## Privacy

No accounts, ads or tracking. [PRIVACY.md](PRIVACY.md) lists everything the app connects to, and when.

## Code signing policy

The copy in the [Microsoft Store](https://apps.microsoft.com/detail/9msq97hmgr5t) is signed by Microsoft. Releases on GitHub are not signed yet, so Windows may warn that the publisher is unknown. Choose **More info**, then **Run anyway**. Every release lists its SHA-256, and GitHub keeps signed proof that the file was built from this code:

    gh attestation verify RecipeBoxSetup.exe --repo TristanG115/recipe-box

The same build makes `RecipeBoxStore.msix`, the package for the Microsoft Store, with `installer/store.py`. The Store signs it. Its name and publisher are in `installer/store.json`. `tools/pictures.py store` takes the pictures for its page there.

### Sending releases to the Microsoft Store

`tools/to_store.py` sends each release to the Store, with its lines from `CHANGELOG.md`. GitHub runs it after every build and once a day (`.github/workflows/store.yml`), and it does nothing when the Store is up to date. Microsoft still looks at each version, and only takes one at a time, so a release that comes meanwhile goes the next day. An update that is open in Partner Center is never thrown away. The notes for the people who check it are in `installer/store_review.txt`. Pictures and the rest of the page are still changed by hand.

It is off until these three secrets are in the repository's **Settings**, **Secrets and variables**, **Actions**:

1. In [Partner Center](https://partner.microsoft.com/dashboard), open the gear, **Account settings**, **Tenants**, and create a Microsoft Entra ID. Microsoft does not charge for it.
2. Sign in with the new account that this made. Under **User management**, **Microsoft Entra applications**, create an application with the role **Manager**.
3. Open that application and press **Add new key**. Save its Tenant ID as `STORE_TENANT_ID`, its Client ID as `STORE_CLIENT_ID`, and the key as `STORE_CLIENT_SECRET`. The key is shown once, and it runs out on the day listed there.

To try it, open **Actions**, **Microsoft Store**, **Run workflow**. With the box checked, it only says what it would do.

Only GitHub Actions builds the releases, from the code in this repository. Privacy: [PRIVACY.md](PRIVACY.md).

## Say thanks

Recipe Box is free, and everything in it stays free. If it helps you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/tristang115).

## License

From version 1.18, Recipe Box is under the [GNU Affero General Public License, version 3](LICENSE), with the extra terms in [NOTICE](NOTICE). In plain words:

- You may use it, look inside, change it and share it, for free.
- If you share your version, or run it for other people as a website, you have to share its code under the same license.
- You have to show, where people can see it, that it is **based on Recipe Box by TristanG115**, with a link to this page.
- You may not call it Recipe Box or use its icon as your own.

Versions up to 1.17 were under the MIT License, and stay that way. Bundled parts keep their own licenses, in `app/licenses`. This is a summary, and the files are what counts.
