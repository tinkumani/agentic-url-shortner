from dataclasses import dataclass
from enum import Enum


class State(str, Enum):
    PENDING = "PENDING"
    READY = "READY"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    VALIDATING = "VALIDATING"
    FAILED = "FAILED"
    RETRYING = "RETRYING"
    INVALIDATED = "INVALIDATED"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    APPROVED = "APPROVED"
    COMPLETED = "COMPLETED"
    ROLLED_BACK = "ROLLED_BACK"
    SAFE_STOP = "SAFE_STOP"


ALLOWED = {
    State.PENDING: {State.READY, State.APPROVAL_REQUIRED, State.BLOCKED, State.SAFE_STOP},
    State.READY: {State.RUNNING, State.FAILED, State.BLOCKED, State.SAFE_STOP},
    State.RUNNING: {State.VALIDATING, State.FAILED, State.SAFE_STOP},
    State.VALIDATING: {State.COMPLETED, State.FAILED, State.APPROVAL_REQUIRED},
    State.BLOCKED: {State.PENDING, State.READY, State.SAFE_STOP},
    State.FAILED: {State.RETRYING, State.ROLLED_BACK, State.SAFE_STOP},
    State.RETRYING: {State.READY, State.SAFE_STOP},
    State.APPROVAL_REQUIRED: {State.APPROVED, State.BLOCKED, State.SAFE_STOP},
    State.APPROVED: {State.READY, State.COMPLETED},
    State.INVALIDATED: {State.PENDING, State.BLOCKED},
    State.COMPLETED: {State.INVALIDATED},
    State.ROLLED_BACK: {State.PENDING},
    State.SAFE_STOP: {State.APPROVED, State.BLOCKED},
}


def transition(current: State, target: State) -> State:
    if target not in ALLOWED.get(current, set()):
        raise ValueError(f"illegal transition {current.value}->{target.value}")
    return target


@dataclass(frozen=True)
class Task:
    id: str
    depends_on: tuple[str, ...] = ()
    requires_approval: bool = False
