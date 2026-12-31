# Finding old recipes copes with thousands of large photos
Status: done
Files: README.md, app/apart.py, app/app.py, app/rparser.py, app/scan.py, app/web/app.js, app/web/compare.js, app/web/text.js, app/who.py, tests/test_apart.py, tests/test_fast.py, tests/test_recipes.py

## What's new
- Looking for old recipes no longer freezes Recipe Box on a computer with thousands of photos.
- The search now runs apart from the app. If it gets stuck, it leaves out that folder, tells you which one, and carries on.
- A recipe photo no longer gets a name such as "Category: Main Dish", and "Serves 0" is left out.
