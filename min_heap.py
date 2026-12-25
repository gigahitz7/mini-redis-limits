"""최소 힙. 완전 이진 트리를 배열 하나에 담는다.

i번 칸의 부모는 (i - 1) // 2, 자식은 2i + 1과 2i + 2다.
"""


class MinHeap:
    """(우선순위, 값) 쌍을 저장하고 우선순위가 가장 작은 쌍부터 꺼낸다.

    우선순위가 같으면 먼저 넣은 쌍이 먼저 나온다. 넣은 순번을 함께 비교하므로
    값끼리는 비교하지 않고, 비교할 수 없는 값도 담을 수 있다.
    """

    def __init__(self):
        self._items = []
        self._sequence = 0

    def __len__(self):
        return len(self._items)

    def push(self, priority, value):
        """맨 끝에 넣고 제자리까지 올린다. O(log n)"""
        self._items.append((priority, self._sequence, value))
        self._sequence += 1
        self._sift_up(len(self._items) - 1)

    def peek(self):
        """가장 작은 쌍을 꺼내지 않고 본다. 비어 있으면 None. O(1)"""
        if not self._items:
            return None
        priority, _, value = self._items[0]
        return priority, value

    def pop(self):
        """가장 작은 쌍을 꺼낸다. 비어 있으면 None. O(log n)

        맨 끝 항목을 뿌리로 옮긴 뒤 내려보내면 배열 중간에 빈칸이 생기지 않는다.
        """
        if not self._items:
            return None
        priority, _, value = self._items[0]
        tail = self._items.pop()
        if self._items:
            self._items[0] = tail
            self._sift_down(0)
        return priority, value

    def _less(self, a, b):
        left, right = self._items[a], self._items[b]
        if left[0] != right[0]:
            return left[0] < right[0]
        return left[1] < right[1]

    def _swap(self, a, b):
        self._items[a], self._items[b] = self._items[b], self._items[a]

    def _sift_up(self, index):
        """부모보다 작으면 부모와 바꾸며 올라간다(상향 조정)."""
        while index > 0:
            parent = (index - 1) // 2
            if not self._less(index, parent):
                return
            self._swap(index, parent)
            index = parent

    def _sift_down(self, index):
        """두 자식 중 더 작은 쪽과 바꾸며 내려간다(하향 조정)."""
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < len(self._items) and self._less(child, smallest):
                    smallest = child
            if smallest == index:
                return
            self._swap(index, smallest)
            index = smallest
