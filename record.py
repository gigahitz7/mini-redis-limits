"""저장소에 들어가는 항목 하나."""


class Record:
    """키, 값과 두 삭제 규칙에 필요한 정보를 한곳에 모은다.

    해시맵, 사용 순서 리스트, 만료 힙이 모두 같은 Record를 가리킨다.
    그래서 어느 한쪽에서 찾으면 나머지 정보까지 바로 닿는다.
    """

    __slots__ = ("key", "value", "node", "deadline", "hits")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.node = None  # 사용 순서 리스트 안의 내 노드
        self.deadline = None  # 만료 시각(밀리초). None이면 만료 없음
        self.hits = 0  # 사용 횟수(LFU용)

    @property
    def size(self):
        return pair_size(self.key, self.value)


def pair_size(key, value):
    """키와 값을 UTF-8로 적었을 때의 바이트 수."""
    return len(key.encode("utf-8", "surrogatepass")) + len(value.encode("utf-8", "surrogatepass"))
