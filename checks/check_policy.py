"""같은 키, 같은 조회, 같은 상한에서 LRU와 LFU가 무엇을 다르게 비우는지 비교한다."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import Store, parse

SCRIPTS = (
    ("자주 쓰던 키를 잠시 안 쓴 경우", ("SET hot 1", "GET hot", "GET hot", "GET hot", "SET b 1", "SET c 1", "SET d 1", "SET e 1")),
    ("예전에만 인기 있던 키가 있는 경우", ("SET old 1", "GET old", "GET old", "GET old", "SET now 1", "GET now", "SET x 1", "GET x", "SET y 1", "SET z 1", "GET now")),
)

for title, script in SCRIPTS:
    print(f"[{title}] {' / '.join(script)}")
    for policy in ("lru", "lfu"):
        store = Store()
        store.execute(parse(f"CONFIG SET maxmemory-policy {policy}"))
        store.execute(parse("CONFIG SET maxmemory 10"))
        for line in script:
            store.execute(parse(line))
        keys = store.execute(["KEYS"]).split("\n")
        names = sorted(line.split('"')[1] for line in keys)
        print(f"  {policy.upper()}: 남은 키 {' '.join(names)} (비운 키 {store.evicted_keys}개)")
