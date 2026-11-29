import json
from pathlib import Path
import random
import sys
import time
from urllib.request import Request, urlopen

base = json.loads(Path(__file__).with_name("example.json").read_text())
url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/predict"
for i in range(120):
    payload = dict(base, user_id=f"load-{i}", total_area=random.uniform(45, 110))
    req = Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=10) as response:
        print(i + 1, json.load(response)["prediction"], flush=True)
    time.sleep(1)
