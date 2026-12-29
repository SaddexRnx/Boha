#!/bin/sh
# Makes throwaway test certificates and starts nginx for the races. `sh setup.sh stop` stops it.
set -e
cd "$(dirname "$0")"
D="$PWD/ng"
if [ "$1" = stop ]; then nginx -p "$D/" -c nginx.conf -s stop; exit; fi
mkdir -p "$D/www" "$D/logs" "$D/tls"
cp nginx.conf "$D/"
head -c 10240 /dev/zero | tr '\0' x > "$D/www/10k"
cd "$D/tls"
if [ ! -f good.pem ]; then
    EC="-newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes"
    openssl req -x509 $EC -keyout ca.key -out ca.pem -days 30 -subj "/CN=boha test CA" \
        -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign" 2>/dev/null
    openssl req $EC -keyout good.key -out good.csr -subj "/CN=localhost" 2>/dev/null
    printf 'subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n' > good.ext
    openssl x509 -req -in good.csr -CA ca.pem -CAkey ca.key -CAcreateserial -out good.pem -extfile good.ext -days 20 2>/dev/null
fi
nginx -p "$D/" -c nginx.conf
echo "ready: http://127.0.0.1:9300/ and https://127.0.0.1:9443/ (add 10k for the larger page)"
