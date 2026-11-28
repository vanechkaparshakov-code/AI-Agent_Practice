from validator.approval_manager import ApprovalManager, ApprovalStatus
from validator.command_parser import CommandInput
from validator.command_validator import (
    CommandRequest,
    CommandStatus,
    CommandValidator,
    ExecutionContext,
)


class ExecutionManager:
    def __init__(
        self, validator: CommandValidator, approvals: ApprovalManager, sandbox_manager
    ):
        self.validator = validator
        self.approvals = approvals
        self.sandbox_manager = sandbox_manager

    def execute_command(self, command: CommandInput, context: ExecutionContext):
        decision = self.validator.validate_command(command, context)
        request = decision.request

        if decision.status == CommandStatus.APPROVED and request is not None:
            return self._execute(request)
        if decision.status == CommandStatus.REQUIRES_APPROVAL and request is not None:
            return {
                "status": "waiting_for_user",
                "approval_id": self.approvals.request_approval(request),
                "reason": decision.reason,
            }
        return {"status": "blocked", "reason": decision.reason}

    def resume_command(self, approval_id: str):
        approval = self.approvals.get_request(approval_id)
        if approval is None or approval.status != ApprovalStatus.APPROVED:
            return {"status": "blocked", "reason": "Нет действующего подтверждения"}

        saved = approval.command
        decision = self.validator.validate_command(saved.parsed.original, saved.context)
        if decision.status == CommandStatus.DENIED or decision.request is None:
            return {"status": "blocked", "reason": decision.reason}
        if not self.approvals.consume_approval(approval_id, decision.request):
            return {"status": "blocked", "reason": "Подтверждение недействительно"}

        return self._execute(decision.request)

    def _execute(self, request: CommandRequest):
        result = self.sandbox_manager.execute(
            argv=request.parsed.argv,
            cwd=request.cwd,
            sandbox_root=request.sandbox_root,
        )
        return {"status": "executed", "result": result}