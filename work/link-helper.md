# One helper on the server reads links for everyone, and the app shows if it can be reached
Status: done
Files: .github/workflows/build.yml, AGENTS.md, CLAUDE.md, PRIVACY.md, README.md, app/app.py, app/web/app.css, app/web/app.js, app/web/family.js, app/web/home.js, app/web/online.js, app/webimport.py, family-server/home/recipebox-helper.py, family-server/src/index.js, tests/test_app.py, tests/test_family.py, tests/test_home.py, tests/test_work.py, tools/work.py

## What's new
- Links to posts that do not open, such as Instagram, now fill in for everyone, with nothing to set up. Read posts at home is gone from the menu.
- The screen for a link shows if posts can be read right now, on a computer and on a phone.
- Without a signal, or when the server cannot be reached, a link is saved all the same. The recipe fills itself in when there is contact again.
- Fixed: once in a while, a saved post stayed only a link, although it had been read.
- If you run a server: the helper is set up once, for everyone on it. Set it up again if you had one.
- Recipe Box can read Instagram and Threads posts by itself much more often.
