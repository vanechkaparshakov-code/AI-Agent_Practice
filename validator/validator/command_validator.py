from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

from .command_parser import CommandInput, ParsedCommand, parse_command
from .rules import Rule, RuleSet, find_matching_rule


class CommandStatus(IntEnum):
    APPROVED = 1
    REQUIRES_APPROVAL = 2
    DENIED = 3


@dataclass(frozen=True)
class ExecutionContext:
    task_id: str
    sandbox_root: Path
    cwd: Path = Path(".")
    tool: str = "command"


@dataclass(frozen=True)
class CommandRequest:
    parsed: ParsedCommand
    context: ExecutionContext
    sandbox_root: Path
    cwd: Path


@dataclass(frozen=True)
class ValidationResult:
    status: CommandStatus
    reason: str
    request: CommandRequest | None = None


def _check_paths(
    parsed: ParsedCommand, context: ExecutionContext, rule: Rule
) -> CommandRequest:
    if not context.sandbox_root.is_absolute() or context.cwd.is_absolute():
        raise ValueError("Ожидаются абсолютный sandbox_root и относительный cwd")

    root = context.sandbox_root.resolve(strict=True)
    cwd = (root / context.cwd).resolve(strict=True)
    if not cwd.is_dir() or not cwd.is_relative_to(root):
        raise ValueError("Недопустимый рабочий каталог")

    for index in rule.path_arg_indices:
        arg = parsed.args[index]
        path = Path(arg)
        if (
            not arg
            or path.is_absolute()
            or not (cwd / path).resolve().is_relative_to(root)
        ):
            raise ValueError("Недопустимый путь в аргументах")

    return CommandRequest(parsed, context, root, cwd)


class CommandValidator:
    def __init__(self, rules: RuleSet):
        self.rules = rules

    def validate_command(
        self, command: CommandInput, context: ExecutionContext
    ) -> ValidationResult:
        if context.tool != "command":
            return ValidationResult(CommandStatus.DENIED, "Неподдерживаемый инструмент")

        rules = self.rules
        try:
            parsed = parse_command(command)
            for status, group in (
                (CommandStatus.DENIED, rules.deny),
                (CommandStatus.REQUIRES_APPROVAL, rules.ask),
                (CommandStatus.APPROVED, rules.allow),
            ):
                rule = find_matching_rule(parsed, group)
                if rule is None:
                    continue
                if status == CommandStatus.DENIED:
                    return ValidationResult(status, rule.reason)

                request = _check_paths(parsed, context, rule)
                return ValidationResult(status, rule.reason, request)
        except ValueError as error:
            return ValidationResult(CommandStatus.DENIED, str(error))
        except (OSError, RuntimeError):
            return ValidationResult(CommandStatus.DENIED, "Не удалось проверить пути")

        return ValidationResult(CommandStatus.DENIED, "Нет подходящего правила")