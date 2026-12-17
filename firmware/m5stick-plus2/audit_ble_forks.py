#!/usr/bin/env python3
"""Read-only sample of newest upstream forks. No tokens or device access."""
import argparse
import concurrent.futures
import hashlib
import json
from urllib.request import urlopen
from urllib.error import HTTPError

UPSTREAM = "facebookincubator/muse-gadget-sdk"
PATHS = ("esp32/components/muse_gadget_ble/mg_proto.c",
         "esp32/devices/sdkconfig.muse-m5stack-stickc-plus2")
def read(item):
    repo, branch, path = item
    result = {"repo": repo, "branch": branch, "path": path}
    try:
        with urlopen(f"https://raw.githubusercontent.com/{repo}/{branch}/{path}", timeout=15) as response:
            data = response.read()
            result["status"] = response.status
        result["sha"] = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        result["lines"] = [s.strip() for s in data.decode("utf-8", "replace").splitlines()
                           if any(t in s for t in ("hands_free", "Hands-free isn't claimed",
                              "CONFIG_MUSE_GADGET_BLE_AUDIO=", "CONFIG_MUSE_GADGET_BLE_STANDALONE=",
                              "CONFIG_BTDM_CTRL_MODE_BTDM=y"))]
    except HTTPError as err:
        result["status"] = err.code
    except Exception as err:
        result["status"] = "error"
        result["error"] = str(err)
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=1, choices=range(1, 11))
    args = parser.parse_args()
    forks = []
    for page in range(1, args.pages + 1):
        with urlopen(f"https://api.github.com/repos/{UPSTREAM}/forks?per_page=100&sort=newest&page={page}", timeout=20) as response:
            batch = json.load(response)
        forks.extend(batch)
        if len(batch) < 100:
            break
    tasks = [(f["full_name"], f["default_branch"], p) for f in forks for p in PATHS]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(read, tasks))
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
