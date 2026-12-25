"""used_memory(글자 바이트)와 파이썬이 실제로 쓰는 메모리를 비교한다."""

import gc
import os
import sys
import tracemalloc

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import Store

COUNT = 10000


def measure(with_expiry):
    """키 10,000개를 저장하며 늘어난 실제 메모리를 잰다."""
    tracemalloc.start()
    store = Store()
    for number in range(COUNT):
        key = f"key{number:05d}"
        store.execute(["SET", key, f"value{number:05d}"])
        if with_expiry:
            store.execute(["EXPIRE", key, "1000"])
    gc.collect()  # 버킷을 넓히며 버린 옛 배열이 섞이지 않게 정리한 뒤 잰다
    actual, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return store.used_memory, actual


for title, with_expiry in (("만료 없음", False), ("모든 키에 만료 설정", True)):
    counted, actual = measure(with_expiry)
    print(
        f"{title}: used_memory {counted:,}바이트(키당 {counted / COUNT:.0f}) · "
        f"실제 {actual:,}바이트(키당 {actual / COUNT:.0f}) · {actual / counted:.0f}배"
    )
