"""이중 연결 리스트.

각 노드가 앞(prev)과 뒤(next)를 모두 알고 있어서, 노드를 이미 손에 쥐고 있으면
삽입·삭제·이동이 이웃 연결 몇 개만 바꾸고 끝난다(O(1)).
"""


class Node:
    """리스트의 한 칸. owner는 이 노드가 지금 어느 리스트에 속하는지 기록한다."""

    __slots__ = ("value", "prev", "next", "owner")

    def __init__(self, value):
        self.value = value
        self.prev = None
        self.next = None
        self.owner = None


class LinkedList:
    """앞뒤 양쪽에서 다룰 수 있는 이중 연결 리스트.

    head와 tail에 값이 없는 보초(sentinel) 노드를 둔다. 실제 노드의 양옆에는 항상
    노드가 있으므로 "맨 앞이면", "비어 있으면" 같은 예외 분기가 사라진다.
    """

    def __init__(self):
        self._head = Node(None)
        self._tail = Node(None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0

    def __len__(self):
        return self._size

    @property
    def first(self):
        """맨 앞 노드. 비어 있으면 None."""
        return self._head.next if self._size else None

    @property
    def last(self):
        """맨 뒤 노드. 비어 있으면 None."""
        return self._tail.prev if self._size else None

    def push_front(self, value):
        """값을 맨 앞에 넣고 그 노드를 돌려준다. O(1)"""
        return self._link_after(self._head, Node(value))

    def push_back(self, value):
        """값을 맨 뒤에 넣고 그 노드를 돌려준다. O(1)"""
        return self._link_after(self._tail.prev, Node(value))

    def pop_front(self):
        """맨 앞 값을 꺼낸다. 비어 있으면 IndexError. O(1)"""
        if not self._size:
            raise IndexError("pop from empty list")
        return self.remove(self._head.next)

    def pop_back(self):
        """맨 뒤 값을 꺼낸다. 비어 있으면 IndexError. O(1)"""
        if not self._size:
            raise IndexError("pop from empty list")
        return self.remove(self._tail.prev)

    def remove(self, node):
        """노드를 떼어 내고 값을 돌려준다. 이웃 연결 2개만 바꾸므로 O(1)"""
        self._check_owner(node)
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = node.owner = None
        self._size -= 1
        return node.value

    def move_to_front(self, node):
        """노드를 맨 앞으로 옮긴다. 노드를 새로 만들지 않으므로 O(1)"""
        self._check_owner(node)
        if self._head.next is node:
            return
        self.remove(node)
        self._link_after(self._head, node)

    def __iter__(self):
        """앞에서부터 값을 하나씩 내놓는다. O(n)"""
        node = self._head.next
        while node is not self._tail:
            following = node.next  # 순회 중 현재 노드를 지워도 이어 갈 수 있게 먼저 기억
            yield node.value
            node = following

    def __reversed__(self):
        """뒤에서부터 값을 하나씩 내놓는다. O(n)"""
        node = self._tail.prev
        while node is not self._head:
            following = node.prev
            yield node.value
            node = following

    def _link_after(self, left, node):
        """left 바로 뒤에 node를 끼운다."""
        right = left.next
        node.prev, node.next = left, right
        left.next = right.prev = node
        node.owner = self
        self._size += 1
        return node

    def _check_owner(self, node):
        """이미 지웠거나 다른 리스트의 노드를 넘기면 조용히 망가지기 전에 알린다."""
        if node.owner is not self:
            raise ValueError("node does not belong to this list")
