# Joining a family works on a Windows computer that lacks a certificate, says what went wrong, and a code says how long it lasts
Status: done
Files: .github/workflows/build.yml, app/app.py, app/family.py, app/feedback.py, app/licenses/certifi.txt, app/net.py, app/web/family.js, app/web/more.js, app/web/share.js, requirements.txt, tests/test_net.py, tests/test_screens.py, tests/test_web.py, tests/windows_certificate.py

## What's new
- Fixed: on some Windows computers Recipe Box could not join or reach a family, although the same link opened in the browser.
- If a family cannot be reached, Recipe Box now says what is wrong, and tells the maker of the app, without your invitation. You can turn that off in Settings.
- A code to join or connect says how long it works, such as for the next 24 hours.
