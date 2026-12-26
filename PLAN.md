# The plan, written before our first run

December 26, 2026.

## What we already know, from public logs

SWE-bench Verified is 500 real bugs. One of them is `django__django-10097`: Django accepted web addresses with a `:`, `@` or `/` in the username or the password. OpenHands gave all 500 bugs to 34 AI models between January and June 2026 and published every session, every patch and every grading log.

- 6 of the 34 fixes for this bug passed, 28 failed.
- Nine models changed Django's file to exactly what it is after Django's own fix. Three of the nine passed, six failed.
- `patch.diff` of GPT-5.4 (failed) and MiniMax M3 (passed) is the same file, byte for byte.
- The list for this bug has 1,870 tests. None of them is from `validators`, where Django tests this. In the 28 failures only two things ever go wrong: 7 tests about password pages (16 times) and 5 tests about inline forms (23 times). Each group fails as a whole or not at all.
- We read two of the grading logs. All of Django's tests ran, 12,317 of them, in 197 folders. The folders came in a different order in each log. In both logs the group that ran early passed and the one that ran late failed, with "TemplateDoesNotExist".

Django collects its test folders with `os.listdir`, and that returns whatever order the disk has.

## What we want to know

**1. Does the order decide?** We take the nine models' fix and grade it with SWE-bench 4.1.0, the version these results come from: its container, its script, its list. The only thing we change is the order of the folders. Ten times: as the disk has them, alphabetical, and shuffled with the seeds 1 to 8.

We expect that some pass and some fail.

**2. Which folder is it?** We run every test folder once, followed by the two groups.

We expect one folder, and from the two logs our best guess is `flatpages_tests`.

**3. Does a patch that fixes nothing pass?** It adds one text file. We grade it with the same orders.

We expect it to pass and fail exactly like the real fix. Others have reported that the listed tests pass without any fix.

**4. How many of the 34 fixes are right?** We run Django's own tests for this bug on all of them.

We have already tried the 34 lines of code outside the container, against Django's lists of good and bad addresses: 17 were right, 17 let `http://foo:bar:baz@example.com` through. Three of the 17 wrong ones had passed, 14 of the 17 right ones had failed. We expect the same here.

Whatever comes out goes into the README.
