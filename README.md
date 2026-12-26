# Two coins

Nine AI models fixed the same Django bug with the same line, the one Django uses itself. SWE-bench passed three of them and failed six.

We think it's the order of the test folders. [The plan](PLAN.md) says what we already know, what we're about to run and what we expect. The results will be here when the runs are done.

- `patches`: the 34 fixes, as OpenHands published them, plus Django's own and one that fixes nothing
- `data/official.csv`: how each of the 34 was graded, with a link to its log
- `grade.py`: grades a fix with SWE-bench 4.1.0 and lets us choose the order of the folders
- `pairs.py`: which folder breaks the ones that come after it?
- `right.py`: which of the 34 fixes pass Django's own tests for this bug?

Channel −1 · [@ChannelMinusOne](https://x.com/ChannelMinusOne) · our code is under the MIT license, Django's and SWE-bench's parts under theirs
