"""메모리 상한을 넘었을 때 비울 항목을 고르는 기준.

두 함수 모두 (사용 순서 리스트, 방금 저장한 항목)을 받아 비울 항목을 돌려준다.
리스트의 맨 앞이 가장 최근, 맨 뒤가 가장 오래전에 쓴 항목이다.
"""


def least_recent(recency, protected):
    """LRU: 가장 오래 쓰지 않은 항목. 맨 뒤를 보면 되므로 O(1).

    방금 저장한 항목은 맨 앞에 있고 혼자서는 상한을 넘지 않으므로 고를 일이 없다.
    """
    return recency.last.value


def least_frequent(recency, protected):
    """LFU: 가장 적게 쓴 항목. 횟수가 같으면 더 오래 쓰지 않은 쪽. 모두 살펴 O(n).

    방금 저장한 새 항목은 횟수가 가장 적어 곧바로 지워질 수 있으므로 건너뛴다.
    """
    chosen = None
    for record in reversed(recency):
        if record is protected:
            continue
        if chosen is None or record.hits < chosen.hits:
            chosen = record
    return chosen
