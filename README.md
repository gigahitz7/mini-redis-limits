# mini-redis-limits

앞서 만든 [mini-redis](https://github.com/gigahitz7/mini-redis)에 데이터를 알아서 비우는 규칙 두 가지를 더한 명령행 저장소입니다.

- **만료 시간(TTL):** 정한 시간이 지난 키를 지웁니다.
- **메모리 상한(LRU):** 상한을 넘으면 가장 오래 쓰지 않은 키부터 비웁니다.

## 실행

Python 3.10 이상이면 설치할 것이 없습니다.

```bash
python3 main.py                  # 저장소 실행
python3 -m unittest              # 자동 테스트 17개
python3 checks/check_limit.py    # 상한 유지 확인
python3 checks/check_policy.py   # 보너스: LRU와 LFU 비교
python3 checks/check_limit_size.py   # 상한 크기와 적중률
python3 checks/check_overhead.py     # 실제 메모리와 used_memory 비교
```

## 더한 명령어

| 명령어 | 결과 |
|---|---|
| `CONFIG SET maxmemory 바이트` | `OK`. 0은 무제한. 이미 넘었으면 바로 비움 |
| `INFO memory` | `used_memory`, `maxmemory`, `evicted_keys` |
| `EXPIRE key 초` | `(integer) 1`, 키가 없으면 `(integer) 0`. 0 이하는 즉시 삭제 |
| `TTL key` | 남은 초(올림), 만료 없음 `-1`, 키 없음 `-2` |
| `CONFIG SET maxmemory-policy lru` 또는 `lfu` | 비울 기준 변경(보너스) |

`SET`, `GET`, `DEL`, `EXISTS`, `DBSIZE`, `KEYS`는 그대로 쓰고, 만료된 키는 없는 키로 봅니다.

## 구조

```mermaid
flowchart TD
  M["main.py · Store"] --> H["hash_map.py<br>키로 찾기 O(1)"]
  M --> L["linked_list.py<br>최근에 쓴 순서 O(1)"]
  M --> X["expiry.py<br>가장 빠른 만료"] --> P["min_heap.py"]
  M --> V["eviction.py<br>비울 대상 고르기"]
  H & L & P --> R["record.py<br>모두 같은 Record를 가리킴"]
```

| 파일 | 역할 | 앞 미션에서 |
|---|---|---|
| `linked_list.py`, `hash_map.py`, `min_heap.py` | 자료구조 | 수정 없이 재사용 |
| `main.py` | 명령어와 두 규칙을 적용하는 순서 | 기능 추가 |
| `record.py` | 키, 값, 리스트 노드, 만료 시각을 묶은 항목 | 새 파일 |
| `expiry.py` | 만료 예약과 취소된 예약 정리 | 새 파일 |
| `eviction.py` | LRU, LFU 선택 함수 | 새 파일 |

## 설계에서 고른 것

- **삭제는 한 함수로:** `DEL`, 만료, 비우기가 모두 `_remove`를 거칩니다. 해시맵, 사용 순서, 사용량, 만료 예약 중 하나만 빠뜨리는 일을 막습니다.
- **거절은 먼저:** 상한보다 큰 값은 아무것도 바꾸기 전에 거절해 원래 값과 만료 시간을 지킵니다.
- **만료를 먼저, 비우기를 나중에:** 만료된 키가 자리를 차지한 탓에 멀쩡한 키가 비워지지 않습니다.
- **시각은 정수 밀리초로:** `time.monotonic()` 값을 그대로 빼면 소수 오차 때문에 5초가 5.0000001초로 나와 올림 결과가 6이 될 수 있습니다.

## 문서

- [설계 설명](docs/design.md): O(1) 갱신, 힙을 쓴 이유, 비우는 흐름, 명령 처리 순서, 상한을 바꿀 때의 득실, 실제 메모리
- [실행 화면](docs/run.md)
- [상한 유지 확인 기록](docs/verification-limit.md)
- [만료와 비우기 경계 규칙 확인 기록](docs/verification-expire.md)
- [보너스: LRU와 LFU 비교](docs/bonus.md)
