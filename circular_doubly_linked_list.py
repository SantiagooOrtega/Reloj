"""Circular doubly linked list implementation."""

from __future__ import annotations
from typing import Any, Optional


class Node:
    """A node in a circular doubly linked list.

    Attributes:
        data: The value stored in the node.
        prev: Reference to the previous node.
        next: Reference to the next node.
    """

    def __init__(self, data: Any) -> None:
        self.data = data
        self.prev: Optional[Node] = None
        self.next: Optional[Node] = None

    def __repr__(self) -> str:
        return f"Node({self.data!r})"


class CircularDoublyLinkedList:
    """A circular doubly linked list.

    Each node's `next` points to the following node and `prev` to the
    preceding one. The tail's `next` wraps back to the head, and the
    head's `prev` wraps back to the tail, forming a closed ring.
    """

    def __init__(self) -> None:
        self._head: Optional[Node] = None
        self._size: int = 0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def insert_at_end(self, data: Any) -> Node:
        """Append a new node with *data* at the end of the list.

        Args:
            data: Value to store in the new node.

        Returns:
            The newly created node.
        """
        new_node = Node(data)

        if self._head is None:
            # Single-node ring: points to itself in both directions.
            new_node.next = new_node
            new_node.prev = new_node
            self._head = new_node
        else:
            tail = self._head.prev  # type: ignore[assignment]
            tail.next = new_node
            new_node.prev = tail
            new_node.next = self._head
            self._head.prev = new_node

        self._size += 1
        return new_node

    def find_node(self, data: Any) -> Optional[Node]:
        """Return the first node whose *data* matches, or ``None``.

        Args:
            data: Value to search for.

        Returns:
            The matching node, or ``None`` if not found.
        """
        if self._head is None:
            return None

        current = self._head
        for _ in range(self._size):
            if current.data == data:
                return current
            current = current.next  # type: ignore[assignment]

        return None

    def next_value(self, data: Any) -> Any:
        """Return the value that follows the node containing *data*.

        Because the list is circular, the successor of the last node is
        the first node.

        Args:
            data: Value whose successor is requested.

        Returns:
            The data stored in the next node.

        Raises:
            ValueError: If no node with *data* exists in the list.
        """
        node = self._require_node(data)
        return node.next.data  # type: ignore[union-attr]

    def prev_value(self, data: Any) -> Any:
        """Return the value that precedes the node containing *data*.

        Because the list is circular, the predecessor of the first node
        is the last node.

        Args:
            data: Value whose predecessor is requested.

        Returns:
            The data stored in the previous node.

        Raises:
            ValueError: If no node with *data* exists in the list.
        """
        node = self._require_node(data)
        return node.prev.data  # type: ignore[union-attr]

    # ------------------------------------------------------------------
    # Class method
    # ------------------------------------------------------------------

    @classmethod
    def build_range(cls, start: int, end_exclusive: int) -> "CircularDoublyLinkedList":
        """Build a list pre-populated with integers in [*start*, *end_exclusive*).

        Args:
            start: First integer to insert (inclusive).
            end_exclusive: Upper bound (exclusive), mirroring ``range`` semantics.

        Returns:
            A new :class:`CircularDoublyLinkedList` containing the integers.

        Raises:
            ValueError: If *start* >= *end_exclusive*.

        Example::

            cdll = CircularDoublyLinkedList.build_range(1, 6)
            # Contains: 1 → 2 → 3 → 4 → 5 (circular)
        """
        if start >= end_exclusive:
            raise ValueError(
                f"start ({start}) must be less than end_exclusive ({end_exclusive})"
            )

        instance = cls()
        for value in range(start, end_exclusive):
            instance.insert_at_end(value)
        return instance

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _require_node(self, data: Any) -> Node:
        """Return the node for *data*, raising ``ValueError`` if absent."""
        node = self.find_node(data)
        if node is None:
            raise ValueError(f"No node with data={data!r} found in the list.")
        return node

    @property
    def head(self) -> Optional[Node]:
        """First node of the list, or ``None`` if empty."""
        return self._head

    def __len__(self) -> int:
        return self._size

    def __repr__(self) -> str:
        if self._head is None:
            return "CircularDoublyLinkedList([])"

        values: list[Any] = []
        current = self._head
        for _ in range(self._size):
            values.append(current.data)
            current = current.next  # type: ignore[assignment]

        return f"CircularDoublyLinkedList({values!r})"
