"""mini-redis: 메모리 상한과 만료 시간이 있는 명령행 키-값 저장소."""

import time

from eviction import least_frequent, least_recent
from expiry import ExpiryQueue
from hash_map import HashMap
from linked_list import LinkedList
from record import Record, pair_size

PROMPT = "mini-redis> "
NOT_INTEGER = "(error) ERR value is not an integer or out of range"
OUT_OF_MEMORY = "(error) OOM command not allowed when used_memory > 'maxmemory'"
INT64_MAX = 2**63 - 1


def parse(line):
    """입력 한 줄을 명령어와 인자로 나눈다.

    공백으로 나누되 큰따옴표 안의 공백은 값의 일부로 둔다.
    따옴표 안에서는 \\" 와 \\\\ 만 특수하게 읽는다.
    닫히지 않은 따옴표는 줄 끝까지를 값으로 본다.
    """
    words, current = [], ""
    started = quoted = escaped = False
    for char in line:
        if escaped:
            current += char if char == '"' or char == "\\" else "\\" + char
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted, started = not quoted, True
        elif char.isspace() and not quoted:
            if started:
                words.append(current)
            current, started = "", False
        else:
            current += char
            started = True
    if escaped:
        current += "\\"
    if started:
        words.append(current)
    return words


def parse_integer(text):
    """부호 있는 64비트 정수만 받는다. 아니면 None."""
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()) or len(digits) > 19:
        return None
    number = int(text)
    return number if -INT64_MAX - 1 <= number <= INT64_MAX else None


class Store:
    """명령어를 실행하고, 만료(TTL)와 메모리 상한(LRU/LFU) 규칙을 적용한다.

    _data     키 → Record      어떤 키든 O(1)에 찾는다
    _recency  최근에 쓴 순서    맨 뒤가 비울 후보다
    _expiry   만료가 빠른 순서  맨 위만 보면 만료된 키를 안다
    """

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._now = 0
        self._data = HashMap()
        self._recency = LinkedList()
        self._expiry = ExpiryQueue()
        self._choose_victim = least_recent
        self.used_memory = 0
        self.maxmemory = 0  # 0은 무제한
        self.evicted_keys = 0

    def execute(self, words):
        """만료된 키를 먼저 비운 뒤 명령어 하나를 실행한다.

        시각은 명령어마다 한 번만 읽는다. 한 명령 안에서 "아직 있음"과 "만료됨"이
        엇갈리지 않게 하기 위해서다. 소수 오차를 피하려고 정수 밀리초로 바꾼다.
        """
        self._now = int(self._clock() * 1000)
        self._remove_expired()
        typed, args = words[0], words[1:]
        name = typed.upper()
        if name == "SET":
            arity, handler = 2, self._set
        elif name == "GET":
            arity, handler = 1, self._get
        elif name == "DEL":
            arity, handler = 1, self._del
        elif name == "EXISTS":
            arity, handler = 1, self._exists
        elif name == "DBSIZE":
            arity, handler = 0, self._dbsize
        elif name == "KEYS":
            arity, handler = 0, self._keys
        elif name == "EXPIRE":
            arity, handler = 2, self._expire
        elif name == "TTL":
            arity, handler = 1, self._ttl
        elif name == "CONFIG":
            arity, handler = 3, self._config
        elif name == "INFO":
            arity, handler = 1, self._info
        else:
            return f"(error) ERR unknown command '{typed}'"
        if len(args) != arity:
            return f"(error) ERR wrong number of arguments for '{typed}' command"
        return handler(*args)

    # ---- 명령어 ----

    def _set(self, key, value):
        """저장한다. 덮어쓰면 만료가 풀리고, 상한을 넘으면 다른 키를 비운다."""
        if self.maxmemory and pair_size(key, value) > self.maxmemory:
            return OUT_OF_MEMORY  # 아무것도 바꾸기 전에 거절해 원래 값을 지킨다
        record = self._data.get(key)
        if record is None:
            record = Record(key, value)
            record.node = self._recency.push_front(record)
            self._data.put(key, record)
        else:
            self.used_memory -= record.size
            record.value = value
            record.deadline = None
        self.used_memory += record.size
        self._touch(record)
        self._evict(protected=record)
        return "OK"

    def _get(self, key):
        record = self._data.get(key)
        if record is None:
            return "(nil)"
        self._touch(record)
        return f'"{record.value}"'

    def _del(self, key):
        record = self._data.get(key)
        if record is None:
            return "(integer) 0"
        self._remove(record)
        return "(integer) 1"

    def _exists(self, key):
        return f"(integer) {int(self._data.contains(key))}"

    def _dbsize(self):
        return f"(integer) {len(self._data)}"

    def _keys(self):
        lines = [f'{number}. "{key}"' for number, key in enumerate(self._data.keys(), 1)]
        return "\n".join(lines) if lines else "(empty array)"

    def _expire(self, key, seconds):
        """만료 시간을 정한다. 0 이하면 바로 지운다."""
        amount = parse_integer(seconds)
        if amount is None:
            return NOT_INTEGER
        record = self._data.get(key)
        if record is None:
            return "(integer) 0"
        if amount <= 0:
            self._remove(record)
        else:
            self._expiry.schedule(record, self._now + amount * 1000)
            self._expiry.compact(self._recency, len(self._recency))
        return "(integer) 1"

    def _ttl(self, key):
        """남은 시간을 초 단위로 올림해 돌려준다."""
        record = self._data.get(key)
        if record is None:
            return "(integer) -2"
        if record.deadline is None:
            return "(integer) -1"
        return f"(integer) {-((self._now - record.deadline) // 1000)}"

    def _config(self, action, option, value):
        """CONFIG SET maxmemory <바이트>, CONFIG SET maxmemory-policy <lru|lfu>"""
        option = option.lower()
        if action.upper() != "SET":
            return f"(error) ERR unknown command 'CONFIG {action}'"
        if option == "maxmemory":
            limit = parse_integer(value)
            if limit is None or limit < 0:
                return NOT_INTEGER
            self.maxmemory = limit
            self._evict(protected=None)
            return "OK"
        if option == "maxmemory-policy" and value.lower() == "lru":
            self._choose_victim = least_recent
            return "OK"
        if option == "maxmemory-policy" and value.lower() == "lfu":
            self._choose_victim = least_frequent
            return "OK"
        return f"(error) ERR unknown command 'CONFIG SET {option} {value}'"

    def _info(self, section):
        if section.lower() != "memory":
            return f"(error) ERR unknown command 'INFO {section}'"
        return (
            f"used_memory:{self.used_memory}\n"
            f"maxmemory:{self.maxmemory}\n"
            f"evicted_keys:{self.evicted_keys}"
        )

    # ---- 삭제 규칙 ----

    def _touch(self, record):
        """방금 썼다고 기록한다. 노드를 이미 알고 있으므로 O(1)."""
        record.hits += 1
        self._recency.move_to_front(record.node)

    def _remove(self, record):
        """해시맵, 사용 순서, 사용량, 만료 예약에서 한 번에 뺀다.

        삭제, 만료, 비우기가 모두 이 함수를 거치므로 한 곳만 빠뜨리는 일이 없다.
        """
        self._data.remove(record.key)
        self._recency.remove(record.node)
        self.used_memory -= record.size
        record.deadline = None  # 힙에 남은 예약을 무효로 만든다

    def _remove_expired(self):
        """만료된 키를 모두 비운다. 제거 수(evicted_keys)에는 넣지 않는다."""
        record = self._expiry.pop_due(self._now)
        while record is not None:
            self._remove(record)
            record = self._expiry.pop_due(self._now)

    def _evict(self, protected):
        """사용량이 상한 이하가 될 때까지 정책이 고른 키를 비운다."""
        while self.maxmemory and self.used_memory > self.maxmemory:
            self._remove(self._choose_victim(self._recency, protected))
            self.evicted_keys += 1


def main():
    """프롬프트를 띄우고 exit, quit 또는 입력 끝(Ctrl+D)까지 반복한다."""
    store = Store()
    while True:
        try:
            words = parse(input(PROMPT))
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not words:
            continue
        if len(words) == 1 and words[0].lower() in ("exit", "quit"):
            return
        print(store.execute(words))


if __name__ == "__main__":
    main()
