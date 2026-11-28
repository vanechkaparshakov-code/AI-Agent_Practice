from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from threading import Lock
from uuid import uuid4

from .command_validator import CommandRequest


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CONSUMED = "consumed"


@dataclass(frozen=True)
class ApprovalRequest:
    id: str
    command: CommandRequest
    created_at: datetime
    expires_at: datetime
    status: ApprovalStatus


class ApprovalManager:
    def __init__(self, ttl: timedelta = timedelta(minutes=5)):
        self._ttl = ttl
        self._requests: dict[str, ApprovalRequest] = {}
        self._lock = Lock()

    def request_approval(self, command: CommandRequest) -> str:
        now = datetime.now(timezone.utc)
        approval = ApprovalRequest(
            uuid4().hex, command, now, now + self._ttl, ApprovalStatus.PENDING
        )
        with self._lock:
            self._requests[approval.id] = approval
        return approval.id

    def _get(self, approval_id: str) -> ApprovalRequest | None:
        approval = self._requests.get(approval_id)
        if (
            approval is not None
            and approval.status in (ApprovalStatus.PENDING, ApprovalStatus.APPROVED)
            and datetime.now(timezone.utc) >= approval.expires_at
        ):
            approval = replace(approval, status=ApprovalStatus.EXPIRED)
            self._requests[approval_id] = approval
        return approval

    def get_request(self, approval_id: str) -> ApprovalRequest | None:
        with self._lock:
            return self._get(approval_id)

    def get_status(self, approval_id: str) -> ApprovalStatus | None:
        approval = self.get_request(approval_id)
        return approval.status if approval is not None else None

    def _change_status(
        self,
        approval_id: str,
        expected: ApprovalStatus,
        new: ApprovalStatus,
        command: CommandRequest | None = None,
    ) -> bool:
        with self._lock:
            approval = self._get(approval_id)
            if approval is None or approval.status != expected:
                return False
            if command is not None and approval.command != command:
                return False
            self._requests[approval_id] = replace(approval, status=new)
            return True

    def approve(self, approval_id: str) -> bool:
        return self._change_status(
            approval_id, ApprovalStatus.PENDING, ApprovalStatus.APPROVED
        )

    def reject(self, approval_id: str) -> bool:
        return self._change_status(
            approval_id, ApprovalStatus.PENDING, ApprovalStatus.REJECTED
        )

    def consume_approval(self, approval_id: str, command: CommandRequest) -> bool:
        return self._change_status(
            approval_id, ApprovalStatus.APPROVED, ApprovalStatus.CONSUMED, command
        )