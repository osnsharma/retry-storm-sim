# retry-storm-sim

Simulate retries against a service that is having a bad few seconds, and see the bill for them in everyone else's latency.

```
$ python3 demo.py
600 requests over 30 seconds, 20 per second
8 slots at 120 ms, so about 66 per second when healthy and 16 per second while degraded
degraded from 10s to 24s: four times slower, 60% of attempts fail

policy                  succeeded  attempts     amp      p50      p99
no retries                465/600       600    1.00    0.12s    2.56s
fixed x3, 200ms           592/600       727    1.21    1.19s   11.73s
exp x3, no jitter         592/600       727    1.21    1.11s   11.57s
exp x3, full jitter       585/600       721    1.20    0.83s   11.06s
exp x3, jitter+budget     490/600       634    1.06    0.12s    3.96s

what the table says:
  retries raise completion from 465 to 585 of 600, and take the median
  request from 0.12s to 0.83s and the p99 from 2.56s to 11.06s: the
  retries are paid for by everyone in the queue, not just by the failures.
  a retry budget gives up 95 completions and brings the median back to 0.12s
  and the p99 to 3.96s.
```

No dependencies, no API key. Python 3.9 or newer, standard library only.

## The model

Eight slots at 120 ms each, so about 66 requests a second when healthy. From 10 to 24 seconds the service degrades: four times slower, 60% of attempts fail, which drops capacity to about 16 a second. 600 requests arrive at 20 a second throughout, so the degraded window is genuinely overloaded and the queue does the rest.

A request holds a slot for its latency, a failed attempt may come back after a delay, and every attempt is counted. The policy is four numbers: attempts, base delay, exponential or not, and jitter mode, plus an optional retry budget expressed as retries allowed per success.

## What the numbers say

| policy | succeeded | attempts | amp | p50 | p99 |
| --- | --- | --- | --- | --- | --- |
| no retries | 465/600 | 600 | 1.00 | 0.12s | 2.56s |
| fixed x3, 200 ms | 592/600 | 727 | 1.21 | 1.19s | 11.73s |
| exp x3, no jitter | 592/600 | 727 | 1.21 | 1.11s | 11.57s |
| exp x3, full jitter | 585/600 | 721 | 1.20 | 0.83s | 11.06s |
| exp x3, jitter + budget | 490/600 | 634 | 1.06 | 0.12s | 3.96s |

Retries do what they are for: completion goes from 465 to 585 of 600. They also take the median request from 0.12 s to 0.83 s and the p99 from 2.6 s to 11.1 s. Nobody opted into that: a retry occupies a slot, the slot is the thing that was scarce, and every other request in the queue waits behind it.

The retry budget is the only policy here that protects the tail. It gives up 95 completions and brings the median back to 0.12 s and the p99 to 3.96 s. That is the trade in one line: retries buy completions with other people's latency, and a budget decides how much of that you are willing to spend.

Two things the table does not show. Jitter helps less than the folklore suggests at this scale, because the failures are spread across a fourteen second window rather than arriving as one synchronised burst; the honest reading is that jitter matters when many clients fail in the same instant, and this trace only partly models that. And exponential backoff barely differs from a fixed delay here, because the attempt cap is three and the queue is the bottleneck, not the delay.

## Command line

```
$ python3 -m retrysim run --policy budget --requests 600 --rate 20
600 requests at 20/s, 8 slots, degraded 10s to 24s
exponential with jitter and a budget: succeeded 487/600, attempts  632 (x1.05), retries  32, dropped 113, p50 0.12s, p99 3.85s, goodput 16.2/s
```

`--policy` is one of `none`, `fixed`, `exp`, `jitter` or `budget`; `--attempts`, `--delay` and `--retry-budget` shape it; `--slots`, `--latency` and the four `--degraded-*` flags shape the service. Everything is seeded, so the same arguments produce the same table.

## Layout

```
retrysim/service.py  slots, latency, the degraded window and its failure rate
retrysim/client.py   retry policies and their delays
retrysim/sim.py      the event loop, arrival traces, the metrics
retrysim/cli.py      run
demo.py              the run printed above
```

## Tests

```
$ python3 -m unittest discover -s tests -p 'test_*.py'
Ran 29 tests in 0.007s

OK
```

29 tests: every delay rule including the last-attempt case, jitter staying inside its window, the degraded window's boundaries, the failure rate over a thousand seeded attempts, arrivals being ordered and reproducible, every request accounted for, attempts bounded by the cap, the retry budget actually capping retries, peak load never above the slots, and the two behavioural claims the README makes (retries complete more and raise the median).

## What it does not do

- One service, no replicas, no load balancer, no circuit breaker. A circuit breaker is the other half of this conversation and is not modelled.
- Failures are independent per attempt. Real outages are correlated, which is exactly when retries are worst.
- Slots are the only resource. No connection pool, no memory limit, no rate limiter in front.
- Latency is fixed per state, not sampled from a distribution, so the p99 here comes from queueing rather than from a heavy tail in service time.
