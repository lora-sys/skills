from __future__ import annotations

Color = tuple[int, int, int]


class ChromaKey:
    def __init__(self, key: Color) -> None:
        self.peak = max(key)
        threshold = max(128, self.peak - 16)
        self.primary = tuple(i for i, value in enumerate(key) if value >= threshold)
        self.other = tuple(i for i in range(3) if i not in self.primary)

    def dominance_and_neutral(self, color: Color) -> tuple[int, int]:
        if not self.primary:
            return 0, 0
        primary = min(color[i] for i in self.primary)
        neutral = max((color[i] for i in self.other), default=0)
        return primary - neutral, neutral
