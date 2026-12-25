# 만료와 비우기 경계 규칙 확인 기록 (산출물 3)

## 1. 만료된 키 조회, 덮어쓰면 만료 해제

```text
$ python3 main.py
mini-redis> SET city seoul
OK
mini-redis> EXPIRE city 60
(integer) 1
mini-redis> TTL city
(integer) 60
mini-redis> SET city busan
OK
mini-redis> TTL city
(integer) -1
mini-redis> SET fruit apple
OK
mini-redis> EXPIRE fruit 2
(integer) 1
mini-redis> GET fruit
"apple"
(3초 기다린 뒤)
mini-redis> GET fruit
(nil)
mini-redis> EXISTS fruit
(integer) 0
mini-redis> DEL fruit
(integer) 0
mini-redis> EXPIRE fruit 10
(integer) 0
mini-redis> TTL fruit
(integer) -2
mini-redis> DBSIZE
(integer) 1
mini-redis> KEYS
1. "city"
mini-redis> exit
```

- `city`는 값을 덮어쓴 순간 만료가 풀려 `TTL`이 60에서 -1로 바뀌었습니다.
- `fruit`는 2초가 지난 뒤 모든 명령어에서 "없는 키"로 보입니다.

## 2. 만료된 키를 언제, 어떻게 정리하는가

**정한 방식**

1. 모든 명령을 실행하기 전에 힙의 맨 위를 봅니다. 만료됐으면 지우고, 아직 만료되지 않은 항목이 나올 때까지 반복합니다.
2. 만료가 취소되거나 바뀌어도 힙 안의 옛 예약은 바로 지우지 않습니다. 맨 위로 올라왔을 때 버립니다.
3. 옛 예약이 `키 수 × 2 + 64`개를 넘으면 살아 있는 예약만으로 힙을 다시 만듭니다.
4. 시각은 명령 하나에 한 번만 읽습니다.

**이렇게 정한 이유**

| 다른 방법 | 쓰지 않은 이유 |
|---|---|
| 조회할 때 그 키만 확인 | 아무도 찾지 않는 만료된 키가 메모리를 계속 차지함. `DBSIZE`, `KEYS`, `INFO memory`도 틀림 |
| 맨 위 하나만 정리 | 여러 키가 함께 만료되면 일부가 남아 위와 같은 문제가 생김 |
| 뒤에서 도는 타이머 | 명령과 동시에 자료구조를 건드리므로 잠금이 필요함. 이번 범위에서 동시성은 제외 |
| 취소할 때 힙에서 바로 제거 | 힙 가운데의 항목은 위치를 몰라 전체를 뒤져야 함(O(n)) |

**최소 힙이 만료에 맞는 이유:** 필요한 것은 "전체 정렬"이 아니라 "가장 먼저 만료될 하나"입니다. 맨 위가 아직이면 나머지도 모두 아직이므로 하나만 보고 멈출 수 있습니다. 평소 비용은 O(1), 만료된 키 하나를 정리하는 비용은 O(log n)입니다.

**옛 예약이 새 데이터를 지우지 않는 이유:** 예약에는 정했던 시각과 `Record`가 들어 있고, 꺼낼 때 `Record`의 현재 만료 시각과 비교합니다. 덮어쓰거나 지우면 현재 값이 `None`이 되고, 만료를 바꾸면 다른 값이 되어 옛 예약은 버려집니다. 키를 지웠다가 다시 만들면 새 `Record`라서 옛 예약과 아예 이어지지 않습니다.

**한계:** 명령이 하나도 들어오지 않는 동안에는 만료된 키도 메모리에 남아 있습니다. 다음 명령이 들어오는 순간 정리됩니다.

## 3. 만료와 사용 순서가 만나는 경계

| 상황 | 결과 | 확인한 테스트 |
|---|---|---|
| 만료된 키와 상한이 동시에 걸림 | 만료부터 정리하므로 멀쩡한 키를 비우지 않음 | `test_expired_space_is_reused_before_eviction` |
| `EXISTS`, `TTL`, `EXPIRE`, `KEYS`, `INFO` | 사용 순서가 바뀌지 않음 | `test_only_set_and_get_touch` |
| 상한보다 큰 값으로 덮어쓰기 실패 | 값과 남은 만료 시간이 모두 그대로 | `test_failed_overwrite_keeps_everything` |
| `EXPIRE`를 5초에서 100초로 변경 | 5초가 지나도 살아 있음 | `test_old_notes_do_not_delete_new_data` |
| 남은 시간 4.8초 | 올림해서 5 | `test_ttl_three_answers_and_ceiling` |
| `EXPIRE`를 5,000번 반복 | 힙이 100개를 넘지 않음 | `test_heap_does_not_grow_forever` |

```text
$ python3 -m unittest -v 2>&1 | grep -E "ok$|FAIL|ERROR|^OK" | sed -E 's/ \(tests[^)]*\)//'
test_every_command_sees_expired_key_as_missing ... ok
test_expired_space_is_reused_before_eviction ... ok
test_heap_does_not_grow_forever ... ok
test_old_notes_do_not_delete_new_data ... ok
test_overwrite_clears_ttl ... ok
test_ttl_three_answers_and_ceiling ... ok
test_zero_negative_and_bad_seconds ... ok
test_bad_limits ... ok
test_exact_limit_and_utf8 ... ok
test_example_from_mission ... ok
test_failed_overwrite_keeps_everything ... ok
test_get_changes_victim ... ok
test_lowering_limit_evicts_now ... ok
test_only_set_and_get_touch ... ok
test_lfu_keeps_frequent_key ... ok
느리지만 단순한 모형과 무작위 명령 20,000개를 비교한다. ... ok
test_forbidden_builtins_are_absent ... ok
OK
```

시간이 걸린 테스트는 진짜로 기다리지 않고 가짜 시계를 넣어 확인했습니다. 무작위 테스트는 느리지만 단순한 모형과 명령 20,000개의 결과를 한 번씩 비교합니다.

## 4. 자료구조 모듈의 수정 여부

`linked_list.py`, `hash_map.py`, `min_heap.py`는 앞 미션([mini-redis](https://github.com/gigahitz7/mini-redis))의 파일을 한 글자도 바꾸지 않고 가져왔습니다. 고칠 결함을 찾지 못했습니다.

## 5. AI의 도움을 받은 부분

코드, 테스트, 이 문서의 초안을 AI(Claude)와 함께 작성했고, 실행 결과는 모두 실제로 실행해 얻은 출력입니다.
