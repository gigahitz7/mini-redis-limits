"""상한을 바꿔 가며 같은 조회를 실행해, 찾은 비율(적중률)과 비운 횟수를 비교한다."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import Store

KEYS, READS = 200, 5000

print(f"키 {KEYS}개를 {READS}번 조회. 앞 번호일수록 자주 찾고, 없으면 다시 저장한다. 한 쌍은 10바이트")
for limit in (250, 500, 1000, 2000, 4000):
    rng, store, hits = random.Random(5), Store(), 0
    store.execute(["CONFIG", "SET", "maxmemory", str(limit)])
    for _ in range(READS):
        key = f"k{int(KEYS * rng.random() ** 3):04d}"
        if store.execute(["GET", key]) != "(nil)":
            hits += 1
        else:
            store.execute(["SET", key, "value"])
    print(f"상한 {limit:>5}바이트: 적중률 {hits / READS:.0%} · 비운 키 {store.evicted_keys}개 · 남은 키 {store.used_memory // 10}개")
