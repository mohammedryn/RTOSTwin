"""Conservative schedule intervals from explicit schema-2 observations."""


class ScheduleReconstruction:
    def __init__(self, limit=1024):
        self.limit = limit
        self.intervals = []
        self.reset()

    def reset(self):
        self.intervals.clear()
        self.invalidate()

    def invalidate(self):
        self.tasks = {}
        self.running = None
        self.irqs = []
        self.unknown = True

    def _interval(self, kind, ident, start, end):
        if start is not None and end >= start:
            self.intervals.append((kind, ident, start, end))
            if len(self.intervals) > self.limit:
                del self.intervals[0]

    def apply(self, event):
        stamp, _, ident, _, a, b = event
        if ident in (0x1000, 0x1003, 0x1004):
            if self.irqs and ident != 0x1004:
                self.invalidate(); return
            key = (a, b)
            previous = self.tasks.get(key)
            if ident == 0x1000:
                if self.running is not None and self.running != key:
                    other = self.tasks.get(self.running)
                    if other and other[0] == 'run':
                        self._interval('run', self.running[0], other[1], stamp)
                    self.tasks.pop(self.running, None)  # switched out: cause unknown
                if previous and previous[0] == 'ready':
                    self._interval('ready', a, previous[1], stamp)
                elif previous and previous[0] == 'run':
                    return
                self.tasks[key] = ('run', stamp); self.running = key
                self.unknown = False
            elif ident == 0x1003:
                if previous and previous[0] == 'run':
                    self._interval('run', a, previous[1], stamp)
                self.tasks[key] = ('blocked', stamp)
                if self.running == key: self.running = None
            elif previous and previous[0] in ('run', 'ready'):
                return  # ready-list reordering does not restart an interval
            else:
                if previous and previous[0] == 'blocked':
                    self._interval('blocked', a, previous[1], stamp)
                self.tasks[key] = ('ready', stamp)
        elif ident == 0x1002:
            self.tasks.pop((a, b), None)
            if self.running == (a, b): self.running = None
        elif ident == 0x2000:
            if b != len(self.irqs) + 1:
                self.invalidate(); return
            if self.irqs:
                irq, start = self.irqs[-1]; self._interval('irq', irq, start, stamp)
            elif self.running is not None:
                state = self.tasks.get(self.running)
                if state and state[0] == 'run':
                    self._interval('run', self.running[0], state[1], stamp)
                    self.tasks[self.running] = ('run', None)
            self.irqs.append((a, stamp))
        elif ident == 0x2001:
            if not self.irqs or b != len(self.irqs) or self.irqs[-1][0] != a:
                self.invalidate(); return
            irq, start = self.irqs.pop(); self._interval('irq', irq, start, stamp)
            if self.irqs:
                self.irqs[-1] = (self.irqs[-1][0], stamp)
            elif self.running is not None:
                self.tasks[self.running] = ('run', stamp)
