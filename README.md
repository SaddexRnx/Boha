<p align="center"><a href="https://github.com/SaddexRnx/Boha"><img src="docs/logo/banner.jpg" alt="Blood × oha: boha" width="100%"></a></p>

<p align="center"><b>A fast HTTP load tester with flat memory, written in <a href="https://github.com/anomalyco/blood">Blood</a>.</b><br>10 million requests in 4 MB. The Rust original needs 1,815 MB.</p>

<p align="center"><a href="https://github.com/SaddexRnx/Boha/actions/workflows/test.yml"><img src="https://github.com/SaddexRnx/Boha/actions/workflows/test.yml/badge.svg" alt="test status"></a></p>

<p align="center"><a href="https://boha.sdxrnx.xyz"><b>boha.sdxrnx.xyz</b></a></p>

<p align="center"><a href="#watch-the-race">Race</a> · <a href="#results">Benchmarks</a> · <a href="#use-it">Get started</a> · <a href="#how-we-fixed-it-and-why-it-works">How it works</a></p>

## Blood × oha

| Project | What it is | By |
|---|---|---|
| [Blood](https://github.com/anomalyco/blood) | A new compiled language with memory safety and no garbage collector | [Anomaly](https://github.com/anomalyco) |
| [oha](https://github.com/hatoo/oha) | A popular HTTP load tester written in Rust | [hatoo](https://github.com/hatoo) |
| boha | The core of oha, rebuilt in Blood | [SaddexRnx](https://github.com/SaddexRnx) |

Plenty of tools get rewritten in Rust. This one goes from Rust to Blood. oha set the bar and Blood gave us the
tools, so go and give both a star.

## Watch the race

![boha and oha each sending 3 million requests. boha finishes in 12.2 seconds using 5 MB. oha takes 22.0 seconds and 444 MB.](docs/race.gif)

*Real recordings at real speed: 3 million requests each, live charts on. The two ran one after the other on the
same machine, so neither slowed the other down. [Watch as a video](docs/race.mp4).*

## What is boha?

boha tests how much traffic a website can take. It sends lots of pretend visitors at once, then tells you:

- how many the site served each second
- how long they waited
- how many got an error

So you find out whether your site can handle a crowd *before* the real crowd arrives.

```sh
./boha -n 10000 -c 50 http://localhost:3000/   # 10,000 visits, 50 at a time
```

```
Memory after 10 million requests

oha   ████████████████████████████████████████  1,815 MB
boha  ▏                                             4 MB
```

In our tests it used **432 times less memory** and was **faster in all 9 speed tests**, by 5% to 89%.

## See it

**While it runs**, you get live charts:

![boha's live screen: requests per second, how many are done, errors, memory and response times](docs/live.png)

**The end of the race above.** boha took 12.2 s and 5 MB, oha 22.0 s and 444 MB:

![Final screens of both tools](docs/finish.png)

**Head-to-head rounds**, straight from the terminal. The number after each name is requests per second:

![Output of duel.py: boha ahead in all five tests](docs/rounds.png)

## Results

Compared with oha 1.17.0, using its fastest official build (PGO) with both tools' live charts turned off.

### Speed (requests per second, higher is better)

| Test | boha | oha | Difference |
|---|---:|---:|---:|
| HTTP, 2-byte page, 1 million requests | **276,557** | 163,941 | +69% |
| HTTP, 2-byte page, 10 million requests | **214,778** | 175,273 | +23% |
| HTTP, 10 KB page | **142,895** | 131,361 | +9% |
| HTTP, new connection for every request | **60,381** | 47,416 | +27% |
| HTTPS, 2-byte page | **170,143** | 129,554 | +31% |
| HTTPS, 10 KB page | **108,377** | 70,254 | +54% |
| HTTPS, new connection every time, full handshakes | **5,960** | 4,003 | +49% |
| HTTPS, new connection every time, oha reusing sessions | **5,262** | 5,013 | +5% |
| Python asyncio server, 2-byte page | **134,780** | 71,450 | +89% |

The two closest results were run as head-to-head rounds: boha won 15 of 15 on the 10 KB page and 50 of 61
on the last HTTPS row. That row needs a note. oha reuses earlier HTTPS sessions, which skips most of the
handshake, on about 72% of its "new" connections. boha always does the full handshake, as a first-time
visitor would. With session reuse turned off on the server, both do the same work, and that is the row
above it.

### Memory (lower is better)

| Requests | boha | oha |
|---|---:|---:|
| 1 million, HTTP | **4.0 MB** | 290.5 MB |
| 10 million, HTTP | **4.2 MB** | 1,814.6 MB |
| 500,000, HTTPS | **4.5 MB** | 164.8 MB |

### Against other load testers

Requests per second with 50 connections, medians of 5 rounds (3 for HTTPS). Memory is from the first column.

| Tool | HTTP, 2-byte page | HTTP, 10 KB page | HTTPS, 2-byte page | Memory |
|---|---:|---:|---:|---:|
| **boha** | **311,258** | **148,531** | **187,952** | **4.0 MB** |
| wrk 4.1.0 | 251,234 | 134,225 | 180,908 | 5.7 MB |
| ab 2.3 | 189,044 | 123,085 | 103,849 | 65 MB |
| oha 1.17.0 | 181,148 | 140,036 | 160,475 | 258 MB |
| bombardier 1.2.6 | 175,804 | 133,826 | 165,863 | 9.1 MB |
| hey | 45,483 | 41,821 | 43,870 | 90 MB |
| k6 1.4.0 | 28,761 | 23,098 | 27,231 | 97 MB |

**boha and wrk are level on speed.** In longer head-to-head rounds the gap was small enough to be luck: boha won
10 of 25 on the 2-byte page and 10 of 15 on the 10 KB page. boha is ahead of the other five here and used the least
memory of all seven. k6 runs test scripts, so it does more work for each request. These runs are from a different
session than the oha tables, so the numbers differ a little.

### Response times

At a steady 20,000 requests per second, the typical range over three 4-second runs each:

| | boha | oha |
|---|---:|---:|
| Half of requests finish within | **0.036 to 0.038 ms** | 0.100 to 0.107 ms |
| 99% finish within | **0.09 to 0.10 ms** | 0.27 to 0.32 ms |

At full speed the slowest 1% is a mixed picture. boha was better in some tests (1.9 ms against 3.0 ms at
1 million requests) and worse in others (4.0 ms against 0.5 ms on the Python server). Many of the delays
are about 4 ms, this kernel's scheduler step, so the likely cause is busy threads sharing two CPU cores.

**How it was measured:** 2-core Linux VM (Intel Xeon 2.30 GHz), with the server on the same machine. The
server is nginx unless named. Runs alternate between the two tools and the numbers are medians of 7
or more, except the 10-million rows, which are one run each. There are 50 connections, or 20 for the Python server.
Speed on a shared VM moves around between runs, so please rerun it on your own hardware. Memory barely moves.

Live charts cost speed in both tools: about 12% for boha and 14% for oha in our test. Add `--no-tui` when you want
the highest numbers.

## The problem

Load testers answer one question: how much traffic can this server take?

oha is a great one, but it keeps a record of every successful request until the end of the run. That
makes its memory grow with the test: about 290 MB at 1 million requests, and 1.8 GB at 10 million. On
a small server or in CI, a long test can run out of memory before it finishes.

## How we fixed it, and why it works

**1. Count, don't remember.** A report needs percentiles, not every single time. boha drops each time into
a fixed table of 7,424 buckets per thread and forgets it. Percentiles come out within about 0.8% of the
exact value, and the fastest, slowest and average stay exact. The table is the same size after 10 requests
or 10 billion.

**2. Do almost nothing per request.** The request is built once and the same bytes are reused. Reply bodies
are counted and thrown away as they arrive. Every reply that is waiting is read and timed before the next
requests go out.

**3. Let one counter be the schedule.** With a rate limit, request number `i` is due at `i / rate` seconds.
Threads take the next number from a shared counter, so there is no queue to fill up.

**4. Know when to stay awake.** This was the hardest bug. The first versions made some servers look *half* as
fast as they really are.

- **First guess:** requests should go out in groups. We changed that, and it made no difference.
- **Real cause:** boha went to sleep between replies, so the server had to spend time waking it, over and
  over.
- **Fix:** keep looking for replies for a moment before sleeping. The wait grows up to 200 microseconds while
  replies come quickly, and shrinks to 4 when they don't. Between looks, boha offers its CPU core to anyone
  who needs it, which is often the server.

| Test | First version | Now |
|---|---:|---:|
| Python asyncio server | 49,757 | **134,780** |
| nginx, 10 KB page | 119,738 | **142,895** |

**5. Share warm buffers.** Each connection used to own its read buffer, and 50 of them spill out of the CPU's
fastest memory. Now each thread has one, and a connection keeps it only when a reply is half read.

**6. Don't redo identical HTTPS work.** boha used to lose at opening HTTPS connections. Profiling showed that
most of its own time went on checking signatures, so we changed Blood's `tls` package in two ways:

- **Remember a verified certificate chain.** If the server sends exactly the same bytes within an hour, only
  the search for a trusted issuer is skipped. The name, the dates and the server's proof that it holds the
  key are still checked on every connection.
- **Precompute for a repeated key.** After 64 connections, boha builds tables for the server's public key,
  and the rest of the signature checks take far fewer steps.

## Does it count correctly?

A fast tool that miscounts is useless, so each option was run beside oha against servers that count
requests, check every byte, and misbehave on purpose.

- The counts matched when servers sent replies in pieces, dropped connections, or closed after every reply.
- 5 MB uploads arrived intact over HTTP and HTTPS.
- When a server froze for a second, `--latency-correction` showed the stall just as oha does (a
  99th-percentile time of 967 ms against 965 ms).
- Untrusted, expired and wrong-name certificates are refused, even when a server swaps one in after 300 good
  connections.
- The changed TLS package passes all 564 of Blood's own TLS tests. The new signature check also gives the
  right answer on all 484 [Wycheproof](https://github.com/C2SP/wycheproof) P-256 cases, a collection built to
  break signature checkers.
- When a page forwards to another site, boha doesn't pass your login or cookies along.
- Pointed at a server that isn't really HTTPS, boha sent no part of the request in the clear.

## Use it

You need Blood 0.0.26 and Clang 16 or later. `boha-linux-x64` is a ready-made Linux program.

```sh
git clone https://github.com/SaddexRnx/Boha && cd Boha
blood test
blood build boha.main -o boha

./boha -n 10000 -c 50 https://localhost:3000/                      # 10,000 requests
./boha -z 30s -q 500 --latency-correction http://localhost:3000/   # 500 a second for 30 seconds
./boha -m POST -T application/json -d '{"a":1}' -H 'X-Key: abc' http://localhost:3000/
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
| `--disable-keepalive` | New connection for every request | off |
| `-r` | Follow up to this many redirects first, then test the page they lead to | 0 |
| `--no-tui` | No live charts, only the results at the end | off |
| `--output-format` | `text` or `json` | text |
| `--worker-threads` | Threads (0 means one per CPU) | 0 |

**Only test servers you own or have permission to test.**

## Good to know before you use it

**Safety first:** don't send real passwords or keys through boha. Its HTTPS code comes from Blood, which is
still experimental, and we changed parts of it. No security expert has checked either.

We also attacked boha with servers that send broken, random or endless replies: 135,000 of them, on a build that
checks every memory access. It never crashed, never lost count and had no memory errors. That covers bugs in reading
replies. It can't replace an expert review of the encryption.

| Not supported yet | What it means for you |
|---|---|
| Older HTTPS (TLS 1.2) | Sites that don't support the newer TLS 1.3 can't be tested |
| HTTP/2 and HTTP/3 | Sites are tested over HTTP/1.1, which nearly all of them accept |
| Bursts | You can set a steady rate, but not waves of traffic |
| Skipping certificate checks | For your own test server, pass its certificate with `--cacert` |
| Reusing HTTPS sessions | Every new connection does the full handshake, like a first-time visitor |
| Windows | Not tested. Speed has only been measured on Linux |

oha does more, so use it if you need these. That is also part of why boha's program is smaller (2.0 MB against
11.9 MB).

**Comparing numbers with oha's own output?** boha's `requestsPerSec` counts only finished requests, while oha's
also counts failed ones. boha's JSON has oha's main sections, not all of them.

## What we used

- **[Blood](https://github.com/anomalyco/blood) 0.0.26:** the language, its standard library and a changed
  copy of its `tls` package (MIT). No C code of our own, just one direct system call, `sched_yield`.
- **[oha](https://github.com/hatoo/oha) 1.17.0:** the original, and the yardstick.
- **nginx and Python:** the test servers.

| File | What's in it |
|---|---|
| `engine.blood` | Connections, threads, schedule and timeouts |
| `live.blood` | The live charts |
| `wire.blood` | Reads HTTP replies |
| `secure.blood` | HTTPS |
| `hist.blood` | The fixed-size table of times |
| `main.blood` | Options, requests and reports |
| `vendor/tls/` | Blood's TLS package with our changes, listed in `CHANGES.patch` |
| `docs/`, `site/` | The website |
| `bench/` | Everything needed to repeat the tests |

## Run the race yourself

You need nginx, Python 3, OpenSSL and GNU `time`. Get oha from its
[releases page](https://github.com/hatoo/oha/releases).

```sh
export BOHA=/path/to/boha OHA=/path/to/oha
cd bench && sh setup.sh        # makes test certificates and starts nginx on ports 9300 and 9443
python3 race.py '[[1000000,50,"http://127.0.0.1:9300/",7],[500000,50,"https://127.0.0.1:9443/",7]]'
python3 duel.py '[[300000,50,"http://127.0.0.1:9300/10k",15]]'   # head-to-head rounds
python3 check_options.py       # timed runs, rates, timeouts and frozen servers
python3 check_https.py         # HTTPS, headers and uploads
python3 check_swap.py          # certificates swapped mid-run
sh setup.sh stop
```

## Credit

oha is by [hatoo](https://github.com/hatoo) and contributors, under the MIT licence (see `LICENSE-oha`). Blood
is by Anomaly, also under the MIT licence (see `vendor/tls/LICENSE`).
The signature test cases in `vendor/tls/p256_wycheproof_tests.blood` come from
[Wycheproof](https://github.com/C2SP/wycheproof), under the Apache 2.0 licence.
boha is an independent rebuild and is not affiliated with oha or Blood. It exists because oha set the bar.

## Licence

MIT, see [LICENSE](LICENSE). The logo files are in [docs/logo](docs/logo).
