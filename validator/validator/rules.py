import json
from dataclasses import dataclass
from pathlib import Path

from .command_parser import ParsedCommand, parse_command


RULES_DIR = Path(__file__).resolve().parents[1] / "rules"
RULE_FIELDS = {"program", "args", "path_arg_indices", "reason"}


@dataclass(frozen=True)
class Rule:
    program: str
    args: tuple[str, ...] | None
    path_arg_indices: tuple[int, ...]
    reason: str


@dataclass(frozen=True)
class RuleSet:
    deny: tuple[Rule, ...]
    ask: tuple[Rule, ...]
    allow: tuple[Rule, ...]


def _read_rules(path: Path, *, args_optional: bool = False) -> tuple[Rule, ...]:
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("Ожидался список правил")

        rules = []
        for item in items:
            if not isinstance(item, dict) or item.keys() - RULE_FIELDS:
                raise ValueError("Некорректные поля правила")

            args = item.get("args", [])
            if not isinstance(args, list) or ("args" not in item and not args_optional):
                raise ValueError("Ожидался список args")

            parsed = parse_command([item.get("program"), *args])
            reason = item.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError("Обязательное поле reason")

            indices = item.get("path_arg_indices", [])
            if not isinstance(indices, list) or any(
                type(index) is not int or not 0 <= index < len(args)
                for index in indices
            ):
                raise ValueError("Некорректные индексы путей")

            rule_args = parsed.args if "args" in item else None
            rules.append(Rule(parsed.program, rule_args, tuple(indices), reason))

        return tuple(rules)
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error


def load_rules(directory: Path = RULES_DIR) -> RuleSet:
    return RuleSet(
        deny=_read_rules(directory / "denylist.json", args_optional=True),
        ask=_read_rules(directory / "asklist.json"),
        allow=_read_rules(directory / "allowlist.json"),
    )


def find_matching_rule(command: ParsedCommand, rules: tuple[Rule, ...]) -> Rule | None:
    for rule in rules:
        if rule.program == command.program and rule.args in (None, command.args):
            return rule
    return None