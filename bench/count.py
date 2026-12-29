import asyncio
import sys
import json

mode = sys.argv[1]
port = int(sys.argv[2])
n = 0
conns = 0


async def h(r, w):
    global n, conns
    conns += 1
    k = 0
    try:
        while True:
            head = await r.readuntil(b"\r\n\r\n")
            if head.startswith(b"GET /stats"):
                b = json.dumps({"requests": n, "connections": conns}).encode()
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % len(b) + b)
                await w.drain()
                break
            n += 1
            k += 1
            m = n
            if mode == "mix":
                if m % 4 == 0:
                    w.write(b"HTTP/1.1 500 Oops\r\nContent-Length: 3\r\n\r\nbad")
                elif m % 4 == 1:
                    w.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhel")
                    await w.drain()
                    await asyncio.sleep(0.001)
                    w.write(b"lo\r\n0\r\n\r\n")
                elif m % 4 == 2:
                    w.write(b"HTTP/1.1 404 No\r\nContent-Length: 0\r\n\r\n")
                else:
                    w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 100000\r\n\r\n" + b"x" * 100000)
            elif mode == "close":
                w.write(b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 2\r\n\r\nok")
                await w.drain()
                break
            elif mode == "drop":
                if m % 10 == 0:
                    break
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            elif mode == "ok":
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            elif mode == "slow":
                await asyncio.sleep(0.05 if m % 10 else 0.2)
                w.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            await w.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        w.close()


async def main():
    s = await asyncio.start_server(h, "127.0.0.1", port, backlog=2000)
    await s.serve_forever()


asyncio.run(main())
