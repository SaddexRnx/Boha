<p align="center"><a href="https://boha.sdxrnx.xyz"><img src="docs/logo/banner.jpg" alt="Blood × oha: boha" width="100%"></a></p>

<p align="center"><b>A fast HTTP load tester that uses very little memory, written in <a href="https://github.com/anomalyco/blood">Blood</a>.</b><br>10 million requests in under 5 MB. The Rust original needs 2,182 MB.</p>

<p align="center"><a href="https://github.com/SaddexRnx/Boha/actions/workflows/test.yml"><img src="https://github.com/SaddexRnx/Boha/actions/workflows/test.yml/badge.svg" alt="test status"></a></p>

<p align="center"><a href="https://boha.sdxrnx.xyz"><b>boha.sdxrnx.xyz</b></a></p>

## The race

![Seven load testers racing to 3 million requests. boha finishes in 7.7 seconds, wrk in 11.9, ab in 16.7, bombardier in 18.2 and oha in 20.0. hey and k6 are still running after 24 seconds.](docs/race.gif)

*A real recording of version 0.1.0 at real speed, one run each. The tools ran one after the other on the same machine, and the
server did the counting. [Watch it as a video](docs/race.mp4).*

## What is boha?

boha tests how much traffic a website can take. It sends lots of pretend visitors at once, then tells you:

- how many the site served each second
- how long they waited
- how many got an error

So you find out whether your site can handle a crowd *before* the real crowd arrives. It works with `http://` and
`https://` sites, over HTTP/1.1 or HTTP/2, and with both TLS 1.2 and TLS 1.3.

```sh
./boha-linux-x64 -n 10000 -c 50 http://localhost:3000/   # 10,000 visits, 50 at a time
```

![boha's live screen: requests per second, how many are done, errors, memory and response times](docs/live.png)

It is the core of [oha](https://github.com/hatoo/oha) by [hatoo](https://github.com/hatoo), rebuilt from Rust in
[Blood](https://github.com/anomalyco/blood), a new compiled language by [Anomaly](https://github.com/anomalyco).
Blood × oha = boha. Go and give both a star.

## Results

Requests per second, higher is better. Every number comes from a file in [`bench/results`](bench/results).

### Against six other load testers

| Tool | HTTP, 2-byte page | HTTP, 10 KB page | HTTPS, 2-byte page | Memory |
|---|---:|---:|---:|---:|
| **boha** | **384,480** | **198,656** | **251,375** | **4.5 MB** |
| wrk 4.1.0 | 263,287 | 136,102 | 182,934 | 5.7 MB |
| ab 2.3 | 186,939 | 128,106 | 108,328 | 64.7 MB |
| oha 1.17.0 | 184,220 | 144,692 | 138,286 | 275.0 MB |
| bombardier 1.2.6 | 176,764 | 138,163 | 172,367 | 9.1 MB |
| hey | 47,366 | 43,593 | 46,253 | 92.5 MB |
| k6 1.4.0 | 28,957 | 24,173 | 27,744 | 95.8 MB |

Version 0.1.0. Medians of 5 rounds of 5 seconds, with 50 connections, over HTTP/1.1. Memory is from the first test. k6
runs test scripts, so it does more work for each request.

### With HTTP/2

New in version 0.2.0. The same kind of test over HTTPS, with one request at a time on each connection, because three
of these tools can't do more:

| Tool | HTTPS and HTTP/2, 2-byte page | Memory |
|---|---:|---:|
| **boha** | **217,299** | **4.9 MB** |
| h2load 1.59.0 | 123,110 | 39.5 MB |
| oha 1.17.0 | 101,694 | 166.9 MB |
| hey | 48,963 | 97.2 MB |
| bombardier 1.2.6 | 45,698 | 57.1 MB |
| k6 1.4.0 | 27,259 | 95.5 MB |

Sending several requests at once is what HTTP/2 is for, and there h2load, written in C++, catches up:

| Requests at once on each connection | Rival | boha | Rival's speed | Rounds boha won |
|---|---|---:|---:|---:|
| 1 | h2load | **215,483** | 122,889 | 15 of 15 |
| 10 | h2load | 300,239 | 276,971 | 11 of 15 |
| 50 | h2load | 340,792 | 331,693 | 11 of 15 |
| 10 | oha | **249,542** | 161,715 | 15 of 15 |

boha's lead at 10 and 50 is small enough to be luck, so call those a tie.

### With older HTTPS (TLS 1.2)

New in version 0.3.0. Many sites still use TLS 1.2, and boha now picks the right version by itself. The same test
against a server that speaks nothing newer:

| Tool | TLS 1.2, 2-byte page | Memory |
|---|---:|---:|
| **boha** | **246,753** | **5.7 MB** |
| wrk 4.1.0 | 174,074 | 11.8 MB |
| bombardier 1.2.6 | 157,018 | 14.9 MB |
| oha 1.17.0 | 128,165 | 201.0 MB |
| ab 2.3 | 119,025 | 47.1 MB |
| hey | 38,858 | 89.0 MB |
| k6 1.4.0 | 24,962 | 85.7 MB |

| Test | Rival | boha | Rival's speed | Difference | Rounds boha won |
|---|---|---:|---:|---:|---:|
| TLS 1.2, 2-byte page | wrk | **222,654** | 169,262 | +32% | 15 of 15 |
| TLS 1.2, 10 KB page | wrk | **128,733** | 90,976 | +42% | 15 of 15 |
| TLS 1.2, 2-byte page | oha | **231,570** | 135,226 | +71% | 15 of 15 |

### Head-to-head rounds

Over HTTP/1.1. The two run in turns, and who goes first swaps every round. Each set of rounds was run once with
version 0.1.0, and nothing was left out. Later versions are just as fast: 0.2.0 won 14 of 30 rounds
against 0.1.0, 0.3.0 won 17 of 30 against 0.2.0, and
0.4.0 won 14 of 30 against 0.3.0.

| Test | Rival | boha | Rival's speed | Difference | Rounds boha won |
|---|---|---:|---:|---:|---:|
| HTTP, 2-byte page | wrk | **447,432** | 260,707 | +72% | 24 of 25 |
| HTTP, 10 KB page | wrk | **203,784** | 135,937 | +50% | 15 of 15 |
| HTTPS, 2-byte page | wrk | **239,404** | 175,779 | +36% | 15 of 15 |
| HTTPS, 10 KB page | wrk | **123,447** | 92,277 | +34% | 15 of 15 |
| HTTP, 2-byte page | oha | **451,511** | 180,907 | +150% | 15 of 15 |
| HTTP, 10 KB page | oha | **211,013** | 143,944 | +47% | 15 of 15 |
| HTTPS, 2-byte page | oha | **250,231** | 136,920 | +83% | 15 of 15 |
| HTTP, new connection every time | oha | **65,046** | 51,147 | +27% | 15 of 15 |
| HTTPS, new connection every time | oha | **5,938** | 4,064 | +46% | 15 of 15 |

In the last row, both tools do the full HTTPS handshake. If the server lets oha reuse earlier sessions, which skips
most of that work, boha is ahead by 5% and won 13 of 15.

### Where boha is not faster

The big lead over wrk needs two things: the server runs on the same computer, and it uses more than one process.
Without them, the two are about level:

| Test | boha | wrk | Rounds boha won |
|---|---:|---:|---:|
| Server reached by the computer's network address, not `localhost` | 267,290 | 257,654 | 10 of 15 |
| Server with a single process | 189,419 | 213,933 | 5 of 15 |

Neither result is clear enough to rule out luck.

### Over the internet

Against a real website, our own [boha.sdxrnx.xyz](https://boha.sdxrnx.xyz), all six tools are about level:

| Tool | Requests per second | Range over 5 rounds | Half of replies within |
|---|---:|---:|---:|
| boha | 545 | 426 to 556 | 16.97 ms |
| k6 | 524 | 481 to 535 | 17.41 ms |
| hey | 512 | 459 to 541 | 17.30 ms |
| oha | 467 | 386 to 507 | 17.69 ms |
| bombardier | 451 | 432 to 543 | 17.10 ms |
| ab | 443 | 320 to 457 | 17.00 ms |

boha came first, but the ranges overlap, so don't read a win into it. Nearly all the time goes on waiting for the
website. This was a small test on purpose: 330 visits a round with 10 connections, from one of GitHub's computers.
Every visit got a good reply. wrk is missing because it can't stop at an exact number of visits.

### Memory and response times

| | boha | oha |
|---|---:|---:|
| Memory after 10 million requests | **4.5 MB** | 2,181.9 MB |
| Half of requests finish within | **0.036 to 0.037 ms** | 0.097 to 0.106 ms |
| 99% finish within | **0.087 to 0.092 ms** | 0.261 to 0.310 ms |

The times are at a steady 20,000 requests per second: the range over 5 rounds of 4 seconds.

**How it was measured:** a 2-core Linux VM (Intel Xeon, 2.30 GHz), with nginx on the same machine using two
processes. oha is its fastest official build. Speed on a shared VM moves around, so your numbers will differ.

## How it works

**1. Count, don't remember.** oha keeps a record of every request until the end, so its memory grows with the test.
boha drops each response time into a fixed table of 7,424 buckets and forgets it. Percentiles come out within about
0.8% of the exact value, and the table is the same size after 10 requests or 10 billion.

**2. Keep each connection on the CPU that serves it.** This is where the lead over wrk comes from. When a request
crosses from one CPU to another, waking the other CPU can cost more than the request itself. So each thread stays on
one CPU, and idle connections move between threads until every thread holds the ones that its own CPU serves. That
slows some servers down, so boha tries both ways at the start, measures them, and keeps the faster one.

**3. Know when to stay awake.** If boha slept between replies, the server would spend its time waking it up. So it
watches for a moment first, and lets anyone else who needs the CPU go ahead.

**4. Let one counter be the schedule.** With a rate limit, request number `i` is due at `i / rate` seconds. Threads
take the next number from a shared counter, so there is no queue to fill up.

**5. Do little per request.** The request is built once and its bytes are reused. Reply bodies are counted and
thrown away as they arrive.

**6. Don't repeat identical HTTPS work.** We changed Blood's `tls` package in two ways. If a server sends exactly
the same certificates again within an hour, only the search for a trusted issuer is skipped: the name, the dates and
the server's proof that it holds the key are still checked every time. And after 64 connections with the same key,
boha prepares tables that make checking its signatures much quicker.

## Does it count correctly?

A fast tool that miscounts is useless, so boha was run against servers that count requests, check every byte and
misbehave on purpose.

- nginx counted exactly the same 12 million requests as boha, on exactly 50 connections each run.
- The counts matched oha's when servers sent replies in pieces, dropped connections or closed after every reply.
- 5 MB uploads arrived intact over HTTP and HTTPS.
- When a server froze for a second, `--latency-correction` showed the stall just as oha does.
- Untrusted and wrong-name certificates are refused, even when a server swaps one in after 300 good connections.
- TLS 1.2 works with all eight ciphers boha offers for it, and with RSA and elliptic-curve certificates, against
  OpenSSL. Ciphers that are no longer safe, and TLS 1.1, are refused.
- If someone in between fakes a "no TLS 1.3" answer, a server that has TLS 1.3 still gets TLS 1.3.
- 5,000 requests over TLS 1.2 lines that change, drop or repeat bytes on the way did no harm.
- 135,000 broken, random or endless replies caused no crash, no lost count and no memory error.
- For HTTP/2, a strict and independent library ([h2](https://pypi.org/project/h2/)) checked every frame boha sent and
  found no mistake. Another 60,000 broken HTTP/2 replies did no harm, and nginx, Go and Node servers all work.
- Builds that check every memory access, and every access shared between threads, found nothing wrong.
- The changed `tls` package passes Blood's own 564 TLS tests and all 484
  [Wycheproof](https://github.com/C2SP/wycheproof) P-256 cases, a collection built to break signature checkers.

## Use it

`boha-linux-x64` is a ready-made Linux program. To build boha yourself, you need Blood 0.0.26 and Clang 16 or later.

```sh
git clone https://github.com/SaddexRnx/Boha && cd Boha
blood test
blood build boha.main -o boha

./boha -n 10000 -c 50 https://localhost:3000/                      # 10,000 requests
./boha -z 30s -q 500 --latency-correction http://localhost:3000/   # 500 a second for 30 seconds
./boha -m POST -T application/json -d '{"a":1}' -H 'X-Key: abc' http://localhost:3000/
./boha -z 10s --http2 -p 10 https://localhost:3000/                # HTTP/2, 10 at once on each connection
./boha -z 10s -t 2s --output-format json http://localhost:3000/    # JSON, 2-second timeout
```

| Flag | Meaning | Default |
|---|---|---|
| `-n` | Requests to send (ignored with `-z`) | 200 |
| `-c` | Connections open at once | 50 |
| `-z` | Send for this long instead: `500ms`, `10s`, `3m`, `1h` | off |
| `-w` | With `-z`, let running requests finish when time is up | off |
| `-q` | Requests per second, over all connections | no limit |
| `--latency-correction` | With `-q`, time each request from when it was due | off |
| `-t` | Give up on a request after this long | never |
| `--connect-timeout` | Give up on connecting after this long | 5s |
| `-m` | Method | GET |
| `-H` | Extra header (repeat for more) | none |
| `-d`, `-D` | Body as text, or from a file | none |
| `-T` | Content-Type | none |
| `--cacert` | Extra trusted certificates (PEM file) | none |
| `--http2` | Use HTTP/2 | off |
| `-p` | With `--http2`, requests at once on each connection | 1 |
| `--disable-keepalive` | New connection for every request | off |
| `-r` | Follow up to this many redirects first, then test the page they lead to | 0 |
| `--no-tui` | No live charts, only the results at the end | off |
| `--output-format` | `text` or `json` | text |
| `--fail-if-p99-over` | Fail unless 99% of requests finish within this, such as `80ms` | off |
| `--fail-if-errors-over` | Fail if more than this share of requests goes wrong, such as `1%` | off |
| `--fail-if-rate-under` | Fail if fewer than this many requests a second finish | off |
| `--worker-threads` | Threads (0 means one per CPU) | 0 |

**Only test servers you own or have permission to test.**

### Catch a slow release before your users do

New in version 0.4.0. Give boha limits, and it says whether your server kept to them:

```sh
./boha-linux-x64 -n 10000 --fail-if-p99-over 80ms --fail-if-errors-over 1% http://localhost:3000/
```

This is how a run against a server with a problem ends:

```
Status codes:
  [200] 9750
  [503] 250

Limits:
  passed  99% in 3.9895 ms, limit 80.0000 ms
  FAILED  2.5000% went wrong, limit 1.0000%
```

boha then exits with a code that any script or CI job understands. In GitHub Actions, a broken limit stops the job:

```yaml
- run: git clone --depth 1 https://github.com/SaddexRnx/Boha
- run: ./Boha/boha-linux-x64 -n 10000 --fail-if-p99-over 80ms --fail-if-errors-over 1% http://localhost:3000/
```

| Exit code | Meaning |
|---|---|
| 0 | At least one reply came, and every limit was kept |
| 1 | No reply came at all |
| 2 | An option is wrong |
| 3 | A limit was broken |

Going wrong means that no whole reply came, or one with a status of 400 or more. A request that never got its reply
also counts as slower than any that did, so a server that hangs can't pass as fast. With JSON output, the verdicts are
under `limits`.

## Good to know before you use it

**Safety first:** use fake data. Don't send real passwords or keys through boha. Its HTTPS code comes from Blood
and, for TLS 1.2, from [blood-browser](https://github.com/context-dot-dev/blood-browser). Both are still
experimental, and we changed parts of them. They pass the tests above, but no independent security expert has checked
them.

| Not there yet | What it means for you |
|---|---|
| HTTP/3 | Sites are tested over HTTP/1.1 or HTTP/2, and nearly all of them accept both |
| Bursts | You can set a steady rate, but not waves of traffic |
| TLS 1.1 and older | These are no longer safe, and boha refuses them |
| Skipping certificate checks | For your own test server, pass its certificate with `--cacert` |
| Reusing HTTPS sessions | Every new connection does the full handshake, like a first-time visitor |
| Windows and macOS | Windows is not tested. An earlier version passed its tests on macOS, but this one has only run on Linux |

oha does more than boha, so use it if you need these.

**One extra HTTPS connection.** Before an HTTPS run, boha connects once to see which TLS version the server speaks. It
sends no request on it, so your request count stays exact.

**Comparing numbers with oha's own output?** boha's `requestsPerSec` counts only finished requests, while oha's
also counts failed ones. boha's JSON has oha's main sections, not all of them.

## Read the code

| File | What's in it |
|---|---|
| `main.blood` | The options, and starting a run |
| `request.blood` | Addresses, the bytes of a request, and redirects |
| `engine.blood` | The plan, the schedule and adding up the results |
| `worker.blood` | One thread and the loop that keeps its connections busy |
| `conn.blood` | One connection, from dialling to the end of the reply |
| `cpu.blood` | Keeping connections on the CPU that serves them |
| `wire.blood` | Reading HTTP/1.1 replies |
| `h2.blood` | HTTP/2 |
| `secure.blood` | HTTPS |
| `probe.blood` | Asking a server which TLS version it speaks |
| `hist.blood` | The fixed table of response times |
| `limits.blood` | Pass or fail limits |
| `live.blood`, `report.blood` | The live screen, and the results |
| `vendor/tls/` | Blood's TLS package with our changes, listed in `CHANGES.patch` |
| `vendor/tls12/` | TLS 1.2 from blood-browser, with our changes listed the same way |
| `bench/` | Every test, and its results |
| `docs/`, `site/` | The website |

There is no C in boha. It calls four system functions directly: `sched_yield`, `sched_getaffinity`,
`sched_setaffinity` and `getsockopt`.

## Run the tests yourself

You need nginx, Python 3, OpenSSL, GNU `time`, and the tools you want to race.

```sh
cd bench && sh setup.sh                              # makes test certificates and starts nginx
python3 race.py 5 http://127.0.0.1:9300/             # every tool, 5 rounds
python3 duel.py wrk 25 http://127.0.0.1:9300/        # head-to-head rounds against one
python3 details.py                                   # memory, response times and new connections
python3 attack.py 20000                              # broken and hostile servers
python3 check_options.py                             # timed runs, rates, timeouts and frozen servers
python3 check_limits.py                              # pass or fail limits, on good and bad servers
python3 check_https.py                               # HTTPS, headers and uploads
python3 check_tls12.py                               # TLS 1.2 with every cipher, and what must be refused
python3 check_http2.py                               # HTTP/2, with a strict library and hostile servers
python3 check_swap.py                                # certificates swapped mid-run
python3 record.py && python3 film.py                 # the race video
python3 online.py https://your-own-site.example/     # 10,000 visits over the internet
sh setup.sh stop
```

## Credit

oha is by [hatoo](https://github.com/hatoo) and contributors, under the MIT licence (see `LICENSE-oha`). Blood
is by Anomaly, also under the MIT licence (see `vendor/tls/LICENSE`).
The TLS 1.2 code is from [blood-browser](https://github.com/context-dot-dev/blood-browser), under the MIT licence (see
`vendor/tls12/LICENSE`).
The signature test cases in `vendor/tls/p256_wycheproof_tests.blood` come from
[Wycheproof](https://github.com/C2SP/wycheproof), under the Apache 2.0 licence.
boha is an independent rebuild and is not affiliated with oha or Blood. It exists because oha set the bar.

## Licence

MIT, see [LICENSE](LICENSE). The logo files are in [docs/logo](docs/logo).
