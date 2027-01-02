"""CP170 finite diagnostic wrapper for the exact CP169 orchestration.
No live entrypoint. Only ordinal, kind, counts and known enum can be logged.
"""
from dataclasses import dataclass
import expanded_transport as tr

@dataclass
class Progress:
    calls_started: int = 0
    bodies_returned: int = 0
    pairs_verified: int = 0

    def _failure(self, ordinal, kind, stage, emit):
        assert 1 <= ordinal <= 132
        assert kind in ("CHECKSUM","ZIP","PAIR")
        assert stage in {x.name for x in tr.Failure} | {"PAIR_CONTRACT"}
        emit(f"FAIL pair={ordinal}/132 kind={kind} stage={stage} "
             f"calls_started={self.calls_started} bodies_returned={self.bodies_returned} pairs_verified={self.pairs_verified}")

    def get(self, ordinal, kind, url, cap, *, deadline, fetch=tr.bounded_get_candidate, emit=print):
        # Count adapter invocations, not observed outgoing HTTP requests.
        assert 1 <= ordinal <= 132 and kind in ("CHECKSUM","ZIP")
        assert ordinal == self.pairs_verified+1
        assert self.calls_started == 2*(ordinal-1)+(kind=="ZIP")
        self.calls_started += 1
        try: body=fetch(url,cap,deadline=deadline)
        except Exception as exc:
            self._failure(ordinal,kind,tr.failure_code(exc).name,emit)
            raise
        self.bodies_returned += 1
        return body

    def verify(self, ordinal, r, zip_body, checksum_body, *, verify, emit=print):
        assert ordinal==self.pairs_verified+1 and self.bodies_returned==2*ordinal
        try: result=verify(r,zip_body,checksum_body)
        except Exception:
            self._failure(ordinal,"PAIR","PAIR_CONTRACT",emit)
            raise
        self.pairs_verified += 1
        return result
