# 실행 화면 (산출물 1)

Python 3.13, Linux에서 `python3 main.py`를 실행해 얻은 출력 원문입니다. 제목마다 프로그램을 새로 실행했습니다.

## 상한 설정, 비우기, 메모리 초과 오류, 만료 시간

```text
$ python3 main.py
mini-redis> CONFIG SET maxmemory 20
OK
mini-redis> SET color red
OK
mini-redis> SET fruit apple
OK
mini-redis> SET city seoul
OK
mini-redis> GET color
(nil)
mini-redis> KEYS
1. "fruit"
2. "city"
mini-redis> INFO memory
used_memory:19
maxmemory:20
evicted_keys:1
mini-redis> SET note this-value-is-longer-than-the-cap
(error) OOM command not allowed when used_memory > 'maxmemory'
mini-redis> SET city this-value-is-longer-than-the-cap
(error) OOM command not allowed when used_memory > 'maxmemory'
mini-redis> GET city
"seoul"
mini-redis> EXPIRE fruit 3
(integer) 1
mini-redis> TTL fruit
(integer) 3
mini-redis> TTL city
(integer) -1
mini-redis> TTL none
(integer) -2
(4초 기다린 뒤)
mini-redis> GET fruit
(nil)
mini-redis> TTL fruit
(integer) -2
mini-redis> INFO memory
used_memory:9
maxmemory:20
evicted_keys:1
mini-redis> exit
```

- `city`를 저장하면 합이 27이 되어 20을 넘으므로 가장 오래 쓰지 않은 `color`(8바이트)가 사라지고, `fruit`와 `city`가 남아 19가 됩니다.
- 상한보다 큰 값은 거절됩니다. 이미 있던 `city`를 바꾸려다 실패해도 원래 값 `"seoul"`이 남습니다.
- `fruit`가 만료되어 사라져도 `evicted_keys`는 1 그대로입니다. 만료는 비우기로 세지 않습니다.

## 조회한 키는 살아남는다

```text
$ python3 main.py
mini-redis> CONFIG SET maxmemory 20
OK
mini-redis> SET color red
OK
mini-redis> SET fruit apple
OK
mini-redis> GET color
"red"
mini-redis> SET city seoul
OK
mini-redis> KEYS
1. "color"
2. "city"
mini-redis> exit
```

같은 상한과 같은 키인데 `color`를 한 번 조회했더니 이번에는 `fruit`가 사라졌습니다.

## 잘못된 값

```text
$ python3 main.py
mini-redis> CONFIG SET maxmemory -1
(error) ERR value is not an integer or out of range
mini-redis> CONFIG SET maxmemory many
(error) ERR value is not an integer or out of range
mini-redis> CONFIG SET maxmemory
(error) ERR wrong number of arguments for 'CONFIG' command
mini-redis> SET a 1
OK
mini-redis> EXPIRE a soon
(error) ERR value is not an integer or out of range
mini-redis> EXPIRE a 0
(integer) 1
mini-redis> GET a
(nil)
mini-redis> EXPIRE none 10
(integer) 0
mini-redis> exit
```
