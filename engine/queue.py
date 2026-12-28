"""共享队列 · fila compartilhada：多个窗口从同一份名单领活，做完一批领下一批（同一员工的几行算一个单位，不拆开）。"""
import threading
from collections import deque


class Queue:
    def __init__(self, units, size=5):
        self.size, self._lock = size, threading.Lock()
        self.units = deque(list(u) for u in units if u)
        self.assigned, self.requeued, self.dropped = {}, set(), []

    def take(self, k):
        """给窗口 k 一批行号；队列空了返回 None。"""
        with self._lock:
            chunk = []
            while self.units and len(chunk) < self.size:
                chunk += self.units.popleft()
            if not chunk:
                return None
            self.assigned[k] = chunk
            return list(chunk)

    def _back(self, k, fin, once):
        left = [r for r in self.assigned.pop(k, []) if r not in fin]
        if once:
            self.dropped += [r for r in left if r in self.requeued]
            left = [r for r in left if r not in self.requeued]
            self.requeued.update(left)
        if left:
            self.units.appendleft(left)

    def finish(self, k, fin):
        """这批跑完：没完成的（被跳过的）退回队首再给一次；第二次还不行就留给人工。"""
        with self._lock:
            self._back(k, set(fin), True)

    def release(self, k, fin):
        """窗口掉线 / 关了：没做完的全部退回队首。"""
        with self._lock:
            self._back(k, set(fin), False)

    def left(self):
        with self._lock:
            return sum(map(len, self.units)) + sum(map(len, self.assigned.values()))

    def state(self):
        with self._lock:
            return {'size': self.size, 'units': [*self.assigned.values(), *self.units], 'requeued': sorted(self.requeued), 'dropped': self.dropped}

    @classmethod
    def load(cls, d):
        q = cls(d['units'], d.get('size', 5))
        q.requeued, q.dropped = set(d.get('requeued', [])), list(d.get('dropped', []))
        return q
