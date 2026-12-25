"""체이닝 방식 해시맵. 버킷 하나가 이중 연결 리스트 하나다."""

from linked_list import LinkedList

INITIAL_BUCKETS = 8
MAX_LOAD_FACTOR = 0.75

FNV_OFFSET = 0x811C9DC5
FNV_PRIME = 0x01000193
MASK_32 = 0xFFFFFFFF


def hash_key(key):
    """문자열을 32비트 정수로 바꾼다(FNV-1a + 마무리 섞기). O(키 길이)

    1. 바이트마다 XOR 후 큰 홀수를 곱해, 글자가 같아도 순서가 다르면 값이 달라진다.
    2. 버킷 수가 2의 거듭제곱이라 나머지 연산은 아래쪽 비트만 본다.
       마지막에 위쪽 비트를 아래로 내려 섞어, 아래쪽 비트가 전체 비트를 반영하게 한다.
    """
    value = FNV_OFFSET
    for byte in key.encode("utf-8", "surrogatepass"):
        value ^= byte
        value = (value * FNV_PRIME) & MASK_32
    value ^= value >> 16
    return value


class Entry:
    """버킷 안에 저장되는 키와 값 한 쌍."""

    __slots__ = ("key", "value")

    def __init__(self, key, value):
        self.key = key
        self.value = value


class HashMap:
    """문자열 키로 값을 찾는 해시맵. 저장·조회·삭제 평균 O(1)."""

    def __init__(self):
        self._buckets = self._new_buckets(INITIAL_BUCKETS)
        self._size = 0

    def __len__(self):
        return self._size

    @property
    def bucket_count(self):
        return len(self._buckets)

    @property
    def load_factor(self):
        """키 수 / 버킷 수. 버킷 하나에 평균 몇 개가 들어 있는지를 뜻한다."""
        return self._size / len(self._buckets)

    def bucket_index(self, key):
        """키가 들어갈 버킷 번호."""
        return hash_key(key) % len(self._buckets)

    def put(self, key, value):
        """저장한다. 이미 있는 키면 값만 바꾼다. 새 키면 True."""
        node = self._find(key)
        if node is not None:
            node.value.value = value
            return False
        self._buckets[self.bucket_index(key)].push_back(Entry(key, value))
        self._size += 1
        if self.load_factor > MAX_LOAD_FACTOR:  # 저장한 "뒤" 판단
            self._resize(len(self._buckets) * 2)
        return True

    def get(self, key, default=None):
        """값을 돌려준다. 없으면 default."""
        node = self._find(key)
        return default if node is None else node.value.value

    def remove(self, key):
        """키를 지운다. 지웠으면 True, 없었으면 False."""
        node = self._find(key)
        if node is None:
            return False
        self._buckets[self.bucket_index(key)].remove(node)
        self._size -= 1
        return True

    def contains(self, key):
        return self._find(key) is not None

    def keys(self):
        """모든 키를 하나씩 내놓는다. 모든 버킷을 훑으므로 O(버킷 수 + 키 수)"""
        for index in range(len(self._buckets)):
            for entry in self._buckets[index]:
                yield entry.key

    def _find(self, key):
        """키가 있는 노드를 찾는다. 자기 버킷 안만 비교한다."""
        node = self._buckets[self.bucket_index(key)].first
        while node is not None and node.value is not None:
            if node.value.key == key:
                return node
            node = node.next
        return None

    def _resize(self, new_count):
        """버킷을 새 배열로 만들고 모든 키를 새 번호로 옮긴다. O(n)

        옛 배열은 모든 항목을 옮긴 뒤에야 놓으므로 도중에 값을 잃지 않는다.
        """
        fresh = self._new_buckets(new_count)
        for index in range(len(self._buckets)):
            for entry in self._buckets[index]:
                fresh[hash_key(entry.key) % new_count].push_back(entry)
        self._buckets = fresh

    @staticmethod
    def _new_buckets(count):
        buckets = [None] * count
        for index in range(count):
            buckets[index] = LinkedList()
        return buckets
