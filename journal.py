"""
Чтобы снять с агентов ответственность за журналирование, journal запускается и управляется через Runtime.
Код подготовлен в виде отдельного Python-модуля для импорта и дальнейшего использования.
Runtime вызывает функции journal автоматически, а агенты сосредоточены исключительно на выполнении своих задач.
Дополнительные функции предусмотрены для удобства разработчиков.
"""

import argparse
import json
import os
import secrets
import threading
from datetime import datetime
from typing import Callable, Optional, Any

JOURNAL_PATH = os.environ.get(
    "AGENT_JOURNAL",
    ".agent/journal/events.jsonl"
)

_LOCK = threading.Lock()
VALID_STATUSES = {"success", "partial", "failed", "blocked"}


def new_id(prefix: str) -> str:
    # Создаёт уникальный ID.
    timestamp = datetime.now().strftime("%d_%m_%y_%H%M%S")
    return f"{prefix}_{timestamp}_{secrets.token_hex(3)}"


def _write_event(
    event_type: str,
    run_id: Optional[str],
    task_id: str,
    agent: str,
    **payload: Any,
) -> None:
    # Внутренняя запись события в JSONL.
    event = {
        "ts": datetime.now().isoformat(timespec="milliseconds"),
        "run_id": run_id,
        "task_id": task_id,
        "agent": agent,
        "type": event_type,
        "payload": payload,
    }

    folder = os.path.dirname(JOURNAL_PATH)
    with _LOCK:
        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(JOURNAL_PATH, "a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")


def log_task(
    task_name: str,
    task_num: str,
    agent: str,
    task_function: Callable[[], dict],
    run_id: Optional[str] = None,
) -> dict:
    """
    Единственная публичная функция для Runtime.
    Journal записывает начало, запускает task_function,
    записывает завершение и возвращает результат агента.
    """
    if not task_name:
        raise ValueError("task_name не может быть пустым.")
    if not task_num:
        raise ValueError("task_num не может быть пустым.")
    if not agent:
        raise ValueError("agent не может быть пустым.")
    if not callable(task_function):
        raise TypeError("task_function должна быть вызываемой функцией.")

    _write_event(
        "task_start",
        run_id,
        task_num,
        agent,
        task=task_name,
    )

    try:
        result = task_function()

        if not isinstance(result, dict):
            raise TypeError("Агент должен вернуть result в формате dict.")

        status = result.get("status")
        if status not in VALID_STATUSES:
            raise ValueError(
                "Результат агента должен содержать status: "
                "success, partial, failed или blocked."
            )

        _write_event(
            "task_end",
            run_id,
            task_num,
            agent,
            status=status,
            summary=result.get("summary"),
            error=result.get("error"),
        )

        return result

    except Exception as error:
        _write_event(
            "task_end",
            run_id,
            task_num,
            agent,
            status="failed",
            summary=None,
            error=str(error),
        )
        raise


def print_report() -> None:
    # Показывает отчёт по задачам из журнала.
    if not os.path.exists(JOURNAL_PATH):
        print("Журнал пока пуст.")
        return

    tasks = {}

    with open(JOURNAL_PATH, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                print(f"Пропущена повреждённая строка: {line_number}")
                continue

            task_id = event.get("task_id")
            event_type = event.get("type")
            payload = event.get("payload") or {}

            if not task_id:
                continue

            if event_type == "task_start":
                try:
                    start = datetime.fromisoformat(event["ts"])
                except (KeyError, TypeError, ValueError):
                    continue

                tasks[task_id] = {
                    "run_id": event.get("run_id"),
                    "agent": event.get("agent"),
                    "task": payload.get("task"),
                    "start": start,
                    "duration": None,
                    "status": "в процессе",
                    "summary": None,
                    "error": None,
                }

            elif event_type == "task_end" and task_id in tasks:
                try:
                    end = datetime.fromisoformat(event["ts"])
                except (KeyError, TypeError, ValueError):
                    continue

                item = tasks[task_id]
                item["duration"] = (end - item["start"]).total_seconds()
                item["status"] = payload.get("status", "не указан")
                item["summary"] = payload.get("summary")
                item["error"] = payload.get("error")

    if not tasks:
        print("Записей о задачах пока нет.")
        return

    print(f"{'АГЕНТ':<16} | {'ВРЕМЯ':<12} | {'СТАТУС':<12} | ЗАДАЧА")
    print("-" * 85)

    for item in tasks.values():
        duration = (
            f"{item['duration']:.2f} сек"
            if item["duration"] is not None
            else "..."
        )
        print(
            f"{str(item['agent']):<16} | "
            f"{duration:<12} | "
            f"{str(item['status']):<12} | "
            f"{item['task']}"
        )
        if item["summary"]:
            print(f"  Результат: {item['summary']}")
        if item["error"]:
            print(f"  Ошибка: {item['error']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Журналирование задач Runtime"
    )
    parser.add_argument(
        "--new-id",
        action="store_true",
        help="Сгенерировать новый task_id",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Показать отчёт",
    )

    args = parser.parse_args()

    if args.new_id:
        print(new_id("task"))
    elif args.report:
        print_report()
    else:
        parser.print_help()
