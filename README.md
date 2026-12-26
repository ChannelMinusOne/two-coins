# Two coins

Nine AI models fixed the same Django bug with the same line, the one Django uses itself. [SWE-bench](https://www.swebench.com) passed three of them and failed six.

So we graded that line ten times with SWE-bench's own code and changed nothing but the order of the test folders. It passed 5 times. A patch that fixes nothing passed the same 5 times.

![The same fix in ten orders. It passes when flatpages_tests runs after the tests that can fail, and it fails when flatpages_tests runs before one of them.](results/ten-orders.png)

## One folder decides

Django finds its test folders with `os.listdir`, so they run in whatever order the disk lists them. OpenHands published 36 grading logs for this bug, from 34 models, and no two of them have the same order.

One of the 197 folders is `flatpages_tests`. In SWE-bench's container it can't even start. The container has Django from June 2018 and SQLite 3.45.3, and [those two don't get along](https://code.djangoproject.com/ticket/29182): "no such table: main.django_site__old". By the time it crashes it has switched on its own settings, and after a crash nobody switches them off again.

So everything that comes later runs with the settings of `flatpages_tests`: its web addresses and its folder of templates. SWE-bench looks at 1,870 tests for this bug, and 12 of them now miss a template: 7 about password pages, in `auth_tests`, and 5 about inline forms, in `generic_inline_admin`.

If both of those folders run before `flatpages_tests`, a patch passes. If one of them runs after it, the patch fails. That's the whole rule. It holds in all 20 of our gradings, and it explains all 36 official ones too (34 models, two of them graded twice). Here are the nine that wrote the same line:

![The nine models with the same line. The three that passed had flatpages_tests after both groups of tests, the six that failed didn't.](results/nine-gradings.png)

Seven of the nine even handed in the same file, byte for byte. MiniMax M3 passed with it. Claude Fable 5, Claude Opus 4.8, Gemini 3.1 Pro, GPT-5.4, MiniMax M2.7 and Qwen3.5 Flash failed.

It can be close. In GPT-5.5's grading `flatpages_tests` was the 51st folder and `auth_tests` the 52nd: failed. In Qwen3 Coder 480B's, `auth_tests` was the 126th and `flatpages_tests` the 127th: passed.

## Which fixes are right?

None of the 1,870 tests checks the bug. Django wrote tests for it when it fixed it, so we ran those on all 34 fixes, in the same container. 17 are right.

| | right | wrong |
|---|---|---|
| passed | 3 | 3 |
| failed | 14 | 14 |

## And after the repair?

SWE-bench repaired its grading in August 2026, after these runs. For this bug that meant: the five tests about inline forms are no longer on the list, because they ["fail on template resolution"](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/commit/e33ae570d0e70f8c0efc2c2ff0bc38e52af8201e). The seven about password pages are still there, and the folders still run in the order of the disk.

So we gave our 20 logs to version 5.0.2 and its new list. The container and the commands are the same as before. Three of the orders (the disk's own, 3 and 7) we also [ran from start to finish with 5.0.2](https://github.com/ChannelMinusOne/two-coins/actions/runs/51942379875), and they came out the same.

| | passes |
|---|---|
| Django's own fix | in 8 of 10 orders |
| a patch that fixes nothing | in the same 8 |

What decides now is only whether `auth_tests` or `flatpages_tests` comes first. The simplest repair we can think of is to run nothing but the tests for this bug. In this container that works: with Django's fix all 371 tests in `validators` pass, without it six fail. We've [written to SWE-bench](https://github.com/SWE-bench/SWE-bench/issues/762) about it.

## What we expected

We wrote [the plan](PLAN.md) before the first run.

| | expected | came out |
|---|---|---|
| Does the order decide? | some pass, some fail | 5 and 5 |
| Which folder is it? | one, probably `flatpages_tests` | yes. `contenttypes_tests` breaks the same tests when it runs right before them, but in the ten full gradings it never decided anything |
| Does a patch that fixes nothing pass? | exactly when the real fix does | yes, in all ten orders |
| How many fixes are right? | 17 of 34, 3 of the 6 that passed are wrong, 14 of the 28 that failed are right | the same |

The plan says that the password pages failed 16 times in the official runs. It's 15: MiniMax M2.7 was graded twice and we had read the first one. `why.py`, `official.py` and `again.py` weren't in the plan, we wrote them after we had seen the ten orders.

## Before you draw conclusions

- This is one bug of 500. It moves a score by 0.2 points at most.
- Others saw before us that something is off here: Django's own fix [didn't pass](https://github.com/SWE-bench/SWE-bench/issues/487), and [the listed tests don't check the bug](https://github.com/SWE-bench/SWE-bench/pull/535).
- SWE-bench repaired its grading in August 2026. The 36 official gradings are from January to June. What the repair changed is above.
- We used the container as it is today. The official runs had an older one, and the same folder crashes in both.
- None of this says which model is better.

## Files

- `patches`: the 34 fixes, as OpenHands published them, plus Django's own and one that fixes nothing
- `data/official.csv`: how each of the 34 was graded, with a link to the archive
- `grade.py`: grades a patch with SWE-bench 4.1.0 (or 5.0.2, if that is installed) and lets us choose the order of the folders → `results/orders.csv`, `results/logs`
- `pairs.py`: which folder breaks the ones that come after it? → `results/pairs.csv`
- `why.py`: how? → `results/why.csv`
- `official.py`: where did that folder run in the official gradings? → `results/official.csv`
- `again.py`: what does the repaired version say about our 20 runs? → `results/again.csv`
- `right.py`: which of the 34 fixes pass Django's own tests for this bug? → `results/right.csv`

Everything ran on GitHub's machines, see the [Actions](https://github.com/ChannelMinusOne/two-coins/actions) tab.

Channel −1 · [@ChannelMinusOne](https://x.com/ChannelMinusOne) · our code is under the MIT license, Django's and SWE-bench's parts under theirs
