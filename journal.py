import json
import os
import secrets
from datetime import datetime
import threading
import argparse
import time

JOURNAL_PATH = os.environ.get("AGENT_JOURNAL", ".agent/journal/events.jsonl")
_LOCK = threading.Lock()

def new_id (prefix) -> str:
    timestamp = datetime.now().strftime("%d_%m_%y_%H%M%S")
    random_tail = secrets.token_hex(3)
    return f'{prefix}_{timestamp}_{random_tail}'


def log (event_type, run_id = None, task_id = None, agent = None, **payload):
    event = {
        "ts": datetime.now().isoformat(timespec="milliseconds"),
        "run_id": run_id,
        "task_id": task_id,
        "agent": agent,
        "type": event_type,
        "payload": payload,
    }

    with _LOCK:
        folder = os.path.dirname(JOURNAL_PATH)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(JOURNAL_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

def start_task(run_id, agent, task) -> str:
    task_id = new_id("task")
    log("task_start", run_id=run_id, task_id=task_id, agent=agent, task=task)
    return task_id



def end_task(run_id, task_id, agent, result):
    log(
        "task_end",
        run_id=run_id,
        task_id=task_id,
        agent=agent,
        status=result.get("status"),
        summary=result.get("summary"),
        error=result.get("error"),
    )


def print_report():
    if not os.path.exists(JOURNAL_PATH):
        print("Журнал пока пуст.")
        return

    tasks = {}
    with open(JOURNAL_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            event = json.loads(line)
            t_id = event.get("task_id")
            ev_type = event.get("type")

            if ev_type == "task_start":
                tasks[t_id] = {
                    "agent": event.get("agent"),
                    "task": event["payload"].get("task"),
                    "start": datetime.fromisoformat(event["ts"]),
                    "duration": None,
                    "status": "в процессе",
                }
            elif ev_type == "task_end" and t_id in tasks:
                end_time = datetime.fromisoformat(event["ts"])
                tasks[t_id]["duration"] = (end_time - tasks[t_id]["start"]).total_seconds()
                tasks[t_id]["status"] = event["payload"].get("status")

    if not tasks:
        print("Записей о задачах пока нет.")
        return

    print(f"{'АГЕНТ':<16} | {'ВРЕМЯ':<10} | {'СТАТУС':<12} | ЗАДАЧА")
    print("-" * 70)
    for t_id, info in tasks.items():
        dur_str = f"{info['duration']:.2f} сек" if info["duration"] is not None else "..."
        print(f"{str(info['agent']):<16} | {dur_str:<10} | {str(info['status']):<12} | {info['task']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Система логирования и генерации ID для агентов")
    parser.add_argument("--new-id", action="store_true", help="Сгенерировать новый task_id")
    parser.add_argument("--report", action="store_true", help="Показать отчёт: кто, над чем и сколько работал")
    # parser.add_argument("--demo", action="store_true", help="Создать тестовую запись для проверки")

    args = parser.parse_args()

    if args.new_id:
        print(new_id("task"))
    elif args.report:
        print_report()
    # elif args.demo:
    #     r_id = new_id("run")
    #     t_id = start_task(r_id, "local_agent", "Тестовая задача проверки журнала")
    #     time.sleep(1.2)
    #     end_task(r_id, t_id, "local_agent", {"status": "success", "summary": "Ок", "error": None})
    #     print("Тестовая запись добавлена. Теперь запусти: python journal.py --report")
    else:
        parser.print_help()