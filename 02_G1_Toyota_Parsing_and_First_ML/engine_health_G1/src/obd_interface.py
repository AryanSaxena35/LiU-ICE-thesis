"""Research-only hardware boundary. No physical vehicle accessed by this package.

Only a read-only data adapter contract. Future hardware integration must be tested
separately with approved, compatible OBD adapters and vehicles.
"""
from dataclasses import dataclass
from typing import Protocol,Iterator
@dataclass(frozen=True)
class SensorSample:
    monotonic_timestamp_seconds:float
    pid:str
    value:float
    unit:str
class ReadOnlyOBDSource(Protocol):
    def supported_pids(self)->set[str]:...
    def observations(self)->Iterator[SensorSample]:...
class ReplayOnlyOBDSource:
    """Functional mock source for tests. Sends no data to any actual vehicle."""
    def __init__(self,observations:list[SensorSample]):self._obs=tuple(observations)
    def supported_pids(self):return {s.pid for s in self._obs}
    def observations(self):yield from self._obs
