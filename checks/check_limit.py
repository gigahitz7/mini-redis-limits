"""상한보다 훨씬 많이 저장해도 사용량이 상한 이하인지, 제거 수가 맞는지 확인한다."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import Store, parse

LIMIT = 40
store = Store()


def run(line):
    return store.execute(parse(line))


run(f"CONFIG SET maxmemory {LIMIT}")
pairs = [
    ("city", "seoul"), ("fruit", "apple"), ("color", "red"), ("이름", "하늘"),
    ("drink", "tea"), ("note", "short memo"), ("animal", "cat"), ("season", "winter"),
]
print(f"상한 {LIMIT}바이트")
over_limit = 0
for number, (key, value) in enumerate(pairs, 1):
    before = store.evicted_keys
    run(f'SET {key} "{value}"')
    over_limit += store.used_memory > LIMIT
    print(
        f"{number}. SET {key} {value} → 사용량 {store.used_memory:>2}"
        f" · 이번에 비움 {store.evicted_keys - before} · 제거 수 {store.evicted_keys}"
    )

print("-- 하나씩 조회 --")
gone = 0
for key, _ in pairs:
    exists = run(f"EXISTS {key}") == "(integer) 1"
    gone += not exists
    print(f"{key}: {'남음' if exists else '사라짐'}")
print("-- 결과 --")
print(f"저장 시도 {len(pairs)}건, 사라진 키 {gone}개, evicted_keys {store.evicted_keys} → 일치 {gone == store.evicted_keys}")
print(f"상한을 넘은 채 끝난 저장 {over_limit}건")
