"""Tests 2 and 3: ask for a board's notes every 2 seconds, like an open page, and log the answers.

Start it just before stopping or terminating a server:
    python tests/live/watch_site.py http://SITE-ADDRESS BOARD-CODE MINUTES

Each line shows the UTC time, the status code, the server that answered and the number of notes.
It prints a summary after that many minutes, or when Ctrl+C is pressed. Six minutes covers a
full server replacement.
"""
import collections
import datetime
import sys
import time

import requests

if len(sys.argv) != 4:
    sys.exit(__doc__)
url = f"{sys.argv[1].rstrip('/')}/api/boards/{sys.argv[2]}/notes"
summary = collections.Counter()
end = time.monotonic() + float(sys.argv[3]) * 60

try:
    while time.monotonic() < end:
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
        try:
            reply = requests.get(url, timeout=5)
            if reply.status_code == 200:
                data = reply.json()
                result = f"200 {data['instance_id']} notes={len(data['notes'])}"
            else:
                result = f"{reply.status_code} failed"
        except requests.RequestException as error:
            result = f"{type(error).__name__} failed"
        summary[result] += 1
        print(now, result, flush=True)
        time.sleep(2)
except KeyboardInterrupt:
    pass

print("Summary:")
for result, count in summary.items():
    print(f"  {count} x {result}")
