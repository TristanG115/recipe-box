# Recipe Box opens in its own window on Windows and pins to the taskbar as Recipe Box, not as Microsoft Edge
Status: done
Files: .github/workflows/build.yml, .gitignore, PRIVACY.md, README.md, app/app.py, app/licenses/cffi.txt, app/licenses/clr-loader.txt, app/licenses/pythonnet.txt, app/licenses/webview2.txt, app/web/app.js, app/web/family.js, app/web/save.js, app/window.py, installer/RecipeBox.iss, installer/store_review.txt, installer/window_parts.py, requirements.txt, tests/test_window.py, tests/windows_from_old.py, tests/windows_store.py, tests/windows_window.py

## What's new
- On a computer, Recipe Box opens in a window of its own. The taskbar shows its name and picture, and you can pin it there.
- If Recipe Box ever gets stuck, its window says so and can start it again, instead of staying blank.
- Write it in Gmail opens Gmail again when you invite someone.
