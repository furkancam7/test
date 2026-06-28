"""Optional JSON replay recorder (frames of agent+world state)."""
import json


class ReplayRecorder:
    def __init__(self, path: str):
        self.path = path
        self.frames: list[dict] = []

    def record(self, frame_data: dict) -> None:
        self.frames.append(frame_data)

    def save(self) -> None:
        with open(self.path, "w") as f:
            json.dump(self.frames, f)