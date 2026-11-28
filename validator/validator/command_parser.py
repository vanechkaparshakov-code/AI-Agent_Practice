import re
import shlex
from typing import NamedTuple


CommandInput = str | list[str] | tuple[str, ...]
PROGRAM_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*")
SHELL_OPERATORS = "&|;<>$`(){}*?[]~#!\\\r\n"


class CommandParseError(ValueError):
    pass


class ParsedCommand(NamedTuple):
    program: str
    args: tuple[str, ...]
    original: str | tuple[str, ...]

    @property
    def argv(self) -> tuple[str, ...]:
        return (self.program, *self.args)


def parse_command(command: CommandInput) -> ParsedCommand:
    if isinstance(command, str):
        if any(operator in command for operator in SHELL_OPERATORS):
            raise CommandParseError("Конструкции оболочки не поддерживаются")
        try:
            argv = tuple(shlex.split(command))
        except ValueError as error:
            raise CommandParseError("Некорректные кавычки") from error
        original = command
    elif isinstance(command, (list, tuple)):
        argv = original = tuple(command)
    else:
        raise CommandParseError("Ожидалась строка или список аргументов")

    if not argv or any(not isinstance(arg, str) or "\x00" in arg for arg in argv):
        raise CommandParseError("Некорректная команда")

    program, *args = argv
    if not PROGRAM_NAME.fullmatch(program):
        raise CommandParseError("Некорректное имя программы")

    return ParsedCommand(program, tuple(args), original)