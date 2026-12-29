#!/bin/sh
# Sends 4,000 requests to a server that answers with a mix of codes, and compares both counts.
set -e
cd "$(dirname "$0")/.."
python3 bench/count.py mix 9500 &
trap "kill $!" EXIT
sleep 2
./boha -n 4000 -c 20 --output-format json http://127.0.0.1:9500/ > /tmp/boha.json
curl -s http://127.0.0.1:9500/stats > /tmp/server.json
python3 - << 'END'
import json

boha, server = json.load(open("/tmp/boha.json")), json.load(open("/tmp/server.json"))
assert boha["statusCodeDistribution"] == {"200": 2000, "404": 1000, "500": 1000}, boha
assert server["requests"] == 4000 and not boha["errorDistribution"], (server, boha)
print("every request accounted for")
END
