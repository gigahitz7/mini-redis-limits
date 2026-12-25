# 보너스 과제: LRU와 LFU 비교

`CONFIG SET maxmemory-policy lfu`를 입력하면 비울 대상을 고르는 함수만 바뀝니다. 사용량 계산, 반복해서 비우기, 제거 수 세기는 그대로입니다(`eviction.py`).

```text
$ python3 checks/check_policy.py
[자주 쓰던 키를 잠시 안 쓴 경우] SET hot 1 / GET hot / GET hot / GET hot / SET b 1 / SET c 1 / SET d 1 / SET e 1
  LRU: 남은 키 b c d e (비운 키 1개)
  LFU: 남은 키 c d e hot (비운 키 1개)
[예전에만 인기 있던 키가 있는 경우] SET old 1 / GET old / GET old / GET old / SET now 1 / GET now / SET x 1 / GET x / SET y 1 / SET z 1 / GET now
  LRU: 남은 키 now x y z (비운 키 1개)
  LFU: 남은 키 old x y z (비운 키 1개)
```

상한은 10바이트입니다. `hot 1`, `old 1`, `now 1`은 4바이트, `b 1`처럼 한 글자 키는 2바이트입니다.

| 상황 | LRU가 비운 키 | LFU가 비운 키 | 나은 쪽 |
|---|---|---|---|
| 자주 쓰던 키를 잠시 안 쓴 경우 | `hot` | `b` | LFU. 인기 있는 키를 지킴 |
| 예전에만 인기 있던 키가 있는 경우 | `old` | `now` | LRU. 이제 안 쓰는 키를 비움 |

- **LRU가 나은 때:** 최근에 본 것을 곧 다시 보는 경우. 로그인 상태, 최근 대화 기록.
- **LFU가 나은 때:** 꾸준히 인기 있는 것이 정해진 경우. 메인 상품, 공지.
- **이 LFU의 한계:** 횟수가 줄어들지 않아 옛 인기 키가 계속 남습니다. 실제 Redis는 시간이 지나면 횟수를 깎습니다. 또 비울 때마다 모든 키를 살피므로 O(n)입니다. LRU는 맨 뒤만 보면 되어 O(1)입니다.

두 정책을 견줄 때는 상한, 키의 크기, 조회 순서를 모두 같게 두어야 합니다. 위 실험은 정책만 바꾸고 나머지를 같게 했습니다. 추가 메모리는 두 정책이 같습니다. 항목마다 사용 횟수(`hits`) 하나와 사용 순서 노드 하나를 함께 들고 있기 때문입니다.
