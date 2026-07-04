"""Browser UI for running tests and viewing the dataset report."""

from __future__ import annotations

import html
import subprocess
import sys

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse

APP_TITLE = "DS Credit Agent"
COMMAND_TIMEOUT_SECONDS = 60

app = FastAPI(title=APP_TITLE)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """Render the local browser UI."""

    return """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DS Credit Agent</title>
  <style>
    body { margin: 0; font-family: Arial, sans-serif; background: #f3f4f6; color: #111827; }
    main { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }
    h1 { margin-bottom: 8px; }
    .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 14px; padding: 20px; margin: 18px 0; box-shadow: 0 1px 3px rgba(0,0,0,.06); }
    button { border: 0; border-radius: 10px; background: #2563eb; color: #fff; padding: 11px 16px; margin-right: 8px; cursor: pointer; font-weight: 700; }
    button.secondary { background: #16a34a; }
    button:disabled { background: #9ca3af; cursor: wait; }
    pre { white-space: pre-wrap; overflow-x: auto; background: #111827; color: #e5e7eb; border-radius: 10px; padding: 16px; min-height: 220px; }
    .muted { color: #6b7280; }
    .status { font-weight: 700; }
  </style>
</head>
<body>
<main>
  <h1>AI-агент проверки документов</h1>
  <p class="muted">Локальный UI для запуска pytest и просмотра отчёта по dataset.</p>

  <section class="card">
    <h2>Запуск проверок</h2>
    <button id="tests" onclick="runCommand('/run-tests', 'tests')">Запустить тесты</button>
    <button class="secondary" id="report" onclick="runCommand('/run-report', 'report')">Показать отчёт</button>
    <p>Статус: <span id="status" class="status">ожидание</span></p>
  </section>

  <section class="card">
    <h2>Вывод</h2>
    <pre id="output">Нажмите кнопку выше, чтобы запустить команду.</pre>
  </section>
</main>
<script>
async function runCommand(url, buttonId) {
  const buttons = document.querySelectorAll('button');
  const status = document.getElementById('status');
  const output = document.getElementById('output');
  buttons.forEach(button => button.disabled = true);
  status.textContent = 'выполняется...';
  output.textContent = 'Команда запущена, ожидаю результат...';
  try {
    const response = await fetch(url, { method: 'POST' });
    const text = await response.text();
    status.textContent = response.ok ? 'готово' : 'ошибка';
    output.textContent = text;
  } catch (error) {
    status.textContent = 'ошибка';
    output.textContent = String(error);
  } finally {
    buttons.forEach(button => button.disabled = false);
  }
}
</script>
</body>
</html>"""


@app.post("/run-tests", response_class=PlainTextResponse)
def run_tests() -> str:
    """Run pytest and return terminal output."""

    return _run_command([sys.executable, "-m", "pytest"])


@app.post("/run-report", response_class=PlainTextResponse)
def run_report() -> str:
    """Run the dataset report CLI and return terminal output."""

    return _run_command([sys.executable, "-m", "ds_credit.cli", "--dataset", "dataset"])


@app.get("/health", response_class=PlainTextResponse)
def health() -> str:
    """Return a simple readiness response for Docker checks."""

    return "ok"


def _run_command(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        return f"Command timed out after {COMMAND_TIMEOUT_SECONDS}s\n{exc}"

    output = result.stdout
    if result.stderr:
        output += "\n[stderr]\n" + result.stderr

    escaped = html.unescape(output)
    return f"$ {' '.join(command)}\nexit_code={result.returncode}\n\n{escaped}"
