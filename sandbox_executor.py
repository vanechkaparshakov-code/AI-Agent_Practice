
import subprocess
import time
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone


@dataclass
class ExecutionResult:
    command: str
    success: bool
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: int
    timestamp: str


class SandboxExecutor:
    def __init__(self, workspace_path: str, image: str = "agent-sandbox",
                 timeout: int = 30):

        if not os.path.isdir(workspace_path):
            raise ValueError(f"Workspace does not exist: {workspace_path}")

        self.workspace_path = os.path.abspath(workspace_path)
        self.image = image
        self.timeout = timeout

        self.container_name = "agent_sandbox_session"

    def start_session(self, local_workspace: str):

        check_cmd = [
            "docker", "ps", "-a", "-q",
            "-f", f"name=^{self.container_name}$"
        ]

        container_id = subprocess.run(
            check_cmd,
            capture_output=True,
            text=True
        ).stdout.strip()

        if container_id:
            print(f"[Sandbox] Будим существующий контейнер {self.container_name}...")

            subprocess.run(
                ["docker", "start", self.container_name],
                check=True,
                capture_output=True
            )

            subprocess.run([
                "docker", "exec", self.container_name,
                "bash", "-c",
                "rm -rf /workspace/* /workspace/.* 2>/dev/null || true"
            ], capture_output=True)

        else:
            print(f"[Sandbox] Создаем новый контейнер {self.container_name}...")

            docker_cmd = [
                "docker", "run", "-d",
                "--name", self.container_name,
                "--network", "none",
                "--cap-drop=ALL",
                "--memory", "512m",
                "--cpus", "1.0",
                self.image,
                "tail", "-f", "/dev/null"
            ]

            subprocess.run(
                docker_cmd,
                check=True,
                capture_output=True
            )

        print(f"[Sandbox] Копируем файлы в песочницу: {local_workspace} -> /workspace")

        copy_in_cmd = [
            "docker", "cp",
            f"{local_workspace}/.",
            f"{self.container_name}:/workspace"
        ]

        subprocess.run(copy_in_cmd, check=True, capture_output=True)

    def end_session(self):

        print("[Sandbox] Завершение сессии. Копируем результаты обратно...")

        copy_out_cmd = [
            "docker", "cp",
            f"{self.container_name}:/workspace/.",
            self.workspace_path
        ]

        subprocess.run(copy_out_cmd, capture_output=True)

        print("[Sandbox] Очищаем рабочую директорию внутри контейнера...")

        subprocess.run([
            "docker", "exec", self.container_name,
            "bash", "-c",
            "rm -rf /workspace/* /workspace/.* 2>/dev/null || true"
        ], capture_output=True)

        print(f"[Sandbox] Контейнер {self.container_name} усыплен и готов к следующей сессии.")

        subprocess.run(
            ["docker", "stop", self.container_name],
            capture_output=True
        )

    def run(self, command: str) -> dict:

        start_time = time.monotonic()
        timestamp = datetime.now(timezone.utc).isoformat()

        if command.strip().lower() in ["exit", "stop", "завершить"]:
            self.end_session()

            return asdict(ExecutionResult(
                command=command,
                success=True,
                stdout="Session ended. Container stopped.",
                stderr="",
                exit_code=0,
                duration_ms=0,
                timestamp=timestamp
            ))

        docker_cmd = [
            "docker", "exec", "-w", "/workspace",
            self.container_name,
            "bash", "-c", command
        ]

        try:
            result = subprocess.run(
                docker_cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )

            duration = int((time.monotonic() - start_time) * 1000)

            return asdict(ExecutionResult(
                command=command,
                success=result.returncode == 0,
                stdout=(result.stdout or "")[:10000],
                stderr=(result.stderr or "")[:10000],
                exit_code=result.returncode,
                duration_ms=duration,
                timestamp=timestamp
            ))

        except subprocess.TimeoutExpired:

            duration = int((time.monotonic() - start_time) * 1000)

            return asdict(ExecutionResult(
                command=command,
                success=False,
                stdout="",
                stderr=f"Timeout after {self.timeout}s",
                exit_code=-1,
                duration_ms=duration,
                timestamp=timestamp
            ))
