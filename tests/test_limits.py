"""자동 테스트. 실행: python3 -m unittest"""

import os
import random
import re
import unittest

from main import Store, parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOT_INTEGER = "(error) ERR value is not an integer or out of range"


class FakeClock:
    """기다리지 않고 시간을 넘기기 위한 가짜 시계."""

    def __init__(self):
        self.time = 1000.0

    def __call__(self):
        return self.time


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(self.clock)

    def run_all(self, *pairs):
        for line, expected in pairs:
            self.assertEqual(self.store.execute(parse(line)), expected, line)

    def do(self, line):
        return self.store.execute(parse(line))

    def keys(self):
        return sorted(re.findall(r'"(.*)"', self.do("KEYS")))


class MemoryTest(StoreCase):
    def test_example_from_mission(self):
        self.run_all(
            ("CONFIG SET maxmemory 20", "OK"), ("SET color red", "OK"),
            ("SET fruit apple", "OK"), ("SET city seoul", "OK"), ("GET color", "(nil)"),
            ("SET note this-value-is-longer-than-the-cap",
             "(error) OOM command not allowed when used_memory > 'maxmemory'"),
            ("INFO memory", "used_memory:19\nmaxmemory:20\nevicted_keys:1"),
        )

    def test_get_changes_victim(self):
        for line in ("CONFIG SET maxmemory 20", "SET color red", "SET fruit apple", "GET color", "SET city seoul"):
            self.do(line)
        self.assertEqual(self.keys(), ["city", "color"])

    def test_only_set_and_get_touch(self):
        for line in ("CONFIG SET maxmemory 4", "SET a 1", "SET b 1", "EXISTS a", "TTL a", "EXPIRE a 9", "KEYS", "INFO memory", "SET c 1"):
            self.do(line)
        self.assertEqual(self.keys(), ["b", "c"])

    def test_failed_overwrite_keeps_everything(self):
        for line in ("CONFIG SET maxmemory 6", "SET a 1", "EXPIRE a 50", "SET a 1234567"):
            self.do(line)
        self.run_all(("TTL a", "(integer) 50"), ("GET a", '"1"'),
                     ("INFO memory", "used_memory:2\nmaxmemory:6\nevicted_keys:0"))

    def test_exact_limit_and_utf8(self):
        self.run_all(("CONFIG SET maxmemory 12", "OK"), ("SET 이름 하늘", "OK"),
                     ("INFO memory", "used_memory:12\nmaxmemory:12\nevicted_keys:0"))

    def test_lowering_limit_evicts_now(self):
        for line in ("SET a 1", "SET b 1", "SET c 1", "CONFIG SET maxmemory 3"):
            self.do(line)
        self.assertEqual(self.keys(), ["c"])
        self.run_all(("INFO memory", "used_memory:2\nmaxmemory:3\nevicted_keys:2"), ("CONFIG SET maxmemory 0", "OK"))

    def test_bad_limits(self):
        for value in ("-1", "1.5", "abc", "+3", '""', "99999999999999999999", "٣"):
            self.assertEqual(self.do(f"CONFIG SET maxmemory {value}"), NOT_INTEGER, value)


class ExpiryTest(StoreCase):
    def test_ttl_three_answers_and_ceiling(self):
        self.run_all(("SET a 1", "OK"), ("TTL a", "(integer) -1"), ("TTL none", "(integer) -2"),
                     ("EXPIRE none 5", "(integer) 0"), ("EXPIRE a 5", "(integer) 1"), ("TTL a", "(integer) 5"))
        self.clock.time += 0.2
        self.run_all(("TTL a", "(integer) 5"))
        self.clock.time += 4.79
        self.run_all(("TTL a", "(integer) 1"))
        self.clock.time += 0.011
        self.run_all(("TTL a", "(integer) -2"))

    def test_every_command_sees_expired_key_as_missing(self):
        for line, expected in (
            ("GET a", "(nil)"), ("DEL a", "(integer) 0"), ("EXISTS a", "(integer) 0"), ("DBSIZE", "(integer) 0"),
            ("KEYS", "(empty array)"), ("EXPIRE a 5", "(integer) 0"), ("TTL a", "(integer) -2"),
            ("INFO memory", "used_memory:0\nmaxmemory:0\nevicted_keys:0"),
        ):
            self.setUp()
            self.do("SET a 1")
            self.do("EXPIRE a 1")
            self.clock.time += 1
            self.run_all((line, expected))

    def test_overwrite_clears_ttl(self):
        self.run_all(("SET a 1", "OK"), ("EXPIRE a 5", "(integer) 1"), ("SET a 2", "OK"), ("TTL a", "(integer) -1"))
        self.clock.time += 10
        self.run_all(("GET a", '"2"'))

    def test_old_notes_do_not_delete_new_data(self):
        self.do("SET a 1")
        self.do("EXPIRE a 5")
        self.do("EXPIRE a 100")
        self.clock.time += 10
        self.run_all(("GET a", '"1"'), ("EXPIRE a 5", "(integer) 1"), ("DEL a", "(integer) 1"), ("SET a new", "OK"))
        self.clock.time += 500
        self.run_all(("GET a", '"new"'))

    def test_zero_negative_and_bad_seconds(self):
        self.run_all(("SET a 1", "OK"), ("EXPIRE a x", NOT_INTEGER), ("EXPIRE a 0", "(integer) 1"), ("GET a", "(nil)"),
                     ("SET a 1", "OK"), ("EXPIRE a -3", "(integer) 1"), ("DBSIZE", "(integer) 0"))

    def test_expired_space_is_reused_before_eviction(self):
        for line in ("CONFIG SET maxmemory 4", "SET a 1", "SET b 1", "EXPIRE b 1"):
            self.do(line)
        self.clock.time += 2
        self.do("SET c 1")
        self.assertEqual((self.keys(), self.store.evicted_keys), (["a", "c"], 0))

    def test_heap_does_not_grow_forever(self):
        self.do("SET a 1")
        for _ in range(5000):
            self.do("EXPIRE a 1000")
        self.assertLess(len(self.store._expiry), 100)
        self.run_all(("TTL a", "(integer) 1000"))


class PolicyTest(StoreCase):
    def test_lfu_keeps_frequent_key(self):
        for line in ("CONFIG SET maxmemory-policy lfu", "CONFIG SET maxmemory 4", "SET a 1", "GET a", "GET a", "SET b 1", "SET c 1"):
            self.assertNotIn("error", self.do(line))
        self.assertEqual(self.keys(), ["a", "c"])


class RandomTest(StoreCase):
    def test_against_simple_model(self):
        """느리지만 단순한 모형과 무작위 명령 20,000개를 비교한다."""
        rng, model, evicted, limit = random.Random(11), [], 0, 60  # model: 오래된 순 [키, 값, 만료]
        self.do(f"CONFIG SET maxmemory {limit}")
        for _ in range(20000):
            self.clock.time += rng.choice((0, 0, 0.5, 1))
            now = self.clock.time
            model = [item for item in model if item[2] is None or item[2] > now]
            key = f"k{rng.randrange(15)}"
            found = next((item for item in model if item[0] == key), None)
            action = rng.random()
            if action < 0.4:
                value = "v" * rng.randrange(0, 12)
                self.do(f'SET {key} "{value}"')
                model = [item for item in model if item[0] != key] + [[key, value, None]]
                while sum(len(item[0]) + len(item[1]) for item in model) > limit:
                    model.pop(0)
                    evicted += 1
            elif action < 0.7:
                self.assertEqual(self.do(f"GET {key}"), f'"{found[1]}"' if found else "(nil)")
                if found:
                    model.remove(found)
                    model.append(found)
            elif action < 0.9:
                seconds = rng.randrange(1, 8)
                self.assertEqual(self.do(f"EXPIRE {key} {seconds}"), f"(integer) {int(found is not None)}")
                if found:
                    found[2] = now + seconds
            else:
                self.assertEqual(self.do(f"DEL {key}"), f"(integer) {int(found is not None)}")
                model = [item for item in model if item[0] != key]
            self.assertEqual(self.keys(), sorted(item[0] for item in model))
            used = sum(len(item[0]) + len(item[1]) for item in model)
            self.assertEqual((self.store.used_memory, self.store.evicted_keys), (used, evicted))


class RuleTest(unittest.TestCase):
    def test_forbidden_builtins_are_absent(self):
        for name in ("main.py", "record.py", "expiry.py", "eviction.py", "linked_list.py", "hash_map.py", "min_heap.py"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as file:
                source = file.read()
            self.assertIsNone(re.search(r"(?<![\w.])(dict|set|hash|frozenset)\(|collections", source), name)


if __name__ == "__main__":
    unittest.main()
