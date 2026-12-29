import http.client
import sys

conn = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=3)
conn.putrequest("GET", "/health")
conn.endheaders()
sys.exit(0 if conn.getresponse().status == 200 else 1)
