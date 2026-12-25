"""만료 시각을 최소 힙으로 관리한다."""

from min_heap import MinHeap

SPARE_NOTES = 64


class ExpiryQueue:
    """만료 시각이 가장 빠른 항목을 맨 위에 둔다.

    힙 가운데에 있는 옛 예약을 찾아 지우려면 O(n)이 든다. 그래서 지우지 않고 두었다가
    맨 위로 올라왔을 때 버린다. 예약은 "그때의 시각"과 항목을 함께 들고 있고, 항목의
    현재 만료 시각과 다르면 이미 취소됐거나 바뀐 예약이다.
    """

    def __init__(self):
        self._heap = MinHeap()

    def __len__(self):
        """취소된 예약까지 포함한 개수."""
        return len(self._heap)

    def schedule(self, record, deadline):
        """만료를 예약한다. 이전 예약은 저절로 무효가 된다. O(log n)"""
        record.deadline = deadline
        self._heap.push(deadline, record)

    def pop_due(self, now):
        """지금까지 만료된 항목 하나를 꺼낸다. 없으면 None."""
        while True:
            top = self._heap.peek()
            if top is None:
                return None
            deadline, record = top
            if record.deadline != deadline:
                self._heap.pop()  # 취소되었거나 바뀐 예약
            elif deadline > now:
                return None  # 맨 위가 아직이면 나머지도 모두 아직이다
            else:
                self._heap.pop()
                return record

    def compact(self, records, count):
        """취소된 예약이 너무 쌓이면 살아 있는 것만으로 힙을 다시 만든다.

        records는 현재 항목 전체, count는 그 개수다.
        같은 키에 EXPIRE를 끝없이 반복해도 힙이 무한히 커지지 않게 한다.
        """
        if len(self._heap) <= 2 * count + SPARE_NOTES:
            return
        fresh = MinHeap()
        for record in records:
            if record.deadline is not None:
                fresh.push(record.deadline, record)
        self._heap = fresh
