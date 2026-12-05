# Ershov AI для OpenCode V2

Папка содержит воспроизводимый patch текущей интеграции Ershov AI с OpenCode, а не второй независимый Runtime. Patch создан относительно чистого upstream-коммита OpenCode `ba9db8e75524c7f8fa9306582dc3ca1805aec6fa`; локальная ветка проекта на момент упаковки включала пять коммитов Ershov и дополнительные отслеживаемые правки.

## Состав

- `patches/opencode-v2.patch.gz` — полный бинарно-безопасный patch относительно закреплённого upstream SHA. Включает Ershov UI и desktop branding, OpenCode Sessions/Runtime, Orchestrator и Local Agent, handoff schema, `ershov_text_stats`, ограниченный Sandbox adapter и журналирование, TeamoRouter-конфигурацию, тесты, иконки и отчёт MVP.
- `apply.sh` — проверяет точный базовый commit и чистоту checkout, затем проверяет и применяет patch.
- `LICENSE.OpenCode-MIT` и `NOTICE.md` — лицензия и уведомления об исходном OpenCode.

В комплект не входят `.git`, `node_modules`, сборки, кеши, локальные базы, `.env`, API-ключи и резервные файлы. TeamoRouter API key отсутствует.

SHA-256 архива patch: `51c7b0883797ecc16ffcea7347427d4de9e1ff1676396a187ba1a9c8a50a54b6`.

## Получение и применение

Из корня командного репозитория:

```sh
git clone --branch feature/ershov-ai-integration git@ssh.github.com:vanechkaparshakov-code/AI-Agent_Practice.git AI-Agent_Practice
git clone https://github.com/anomalyco/opencode.git opencode-v2
git -C opencode-v2 checkout --detach ba9db8e75524c7f8fa9306582dc3ca1805aec6fa
./AI-Agent_Practice/ershov-ai/apply.sh ./opencode-v2
cd opencode-v2
bun install --frozen-lockfile
bun run dev:desktop
```

Скрипт откажется работать, если OpenCode не на требуемом commit или checkout имеет локальные изменения. Он сначала запускает `git apply --check`.

## Запуск и проверки

В локальной/dev-сборке `ershov_agents` включён по умолчанию. Откройте Ershov AI, выберите проект и создайте задачу. Для проверки делегации попросите посчитать статистику переданного текста.

```sh
cd packages/core
bun run test -- ershov-runtime.test.ts
bun run test -- subagent-idle-e2e.test.ts --test-name-pattern 'Ershov orchestrator delegates'
cd ../..
bun run check
bun run lint:changed
```

Автоматическая цепочка использует TestLLM и не подтверждает доступ к платному или реальному провайдеру. Запрос к провайдеру в проверках не отправляется.

### LLM TeamoRouter

Конфигурация регистрирует provider `teamorouter` и модели `deepseek-v4-flash-free` и `deepseek-v4-pro`; платная модель не выбирается автоматически. Ключ не хранится в проекте. Задайте `TEAMOROUTER_API_KEY` для процесса OpenCode или подключите provider штатной авторизацией OpenCode. Затем выберите модель в настройке модели Ershov AI. Проверьте стоимость и tool calling у провайдера до реального использования.

### Sandbox: передача ответственному

Подключён адаптер для строго ограниченной read-only операции `git status`: при недоступном Docker/образе он возвращает `blocked`, не запуская команду на хосте. Без Docker фактическое выполнение Sandbox не подтверждено. `ershov_text_stats` обрабатывает только переданный текст и не требует файлов, сети или shell. Архивный командный `sandbox_executor.py` не подключён: он допускает произвольный shell и перенос данных проекта.

Перед включением Sandbox ответственный должен проверить Docker daemon и образ, запуск контейнера без privileged и без Docker socket, файловую область `/workspace`, отсутствие сетевого доступа для локальной операции, лимиты ресурсов/времени, корректное состояние `blocked` при отказе и тесты против выхода за разрешённые границы. Не ослабляйте штатные разрешения OpenCode.

## Известные ограничения проверки

В исходном checkout прошли `bun run check`, `bun run lint:changed`, тесты Ershov runtime и целевой тест делегации с TestLLM. Полный `subagent-idle-e2e.test.ts` ранее показывал два timeout в сценариях удаления сессий (`native.subscribe` file watcher). Реальный LLM API и Docker-backed операция не проверялись. Смотрите `ERSHOV_MVP_TEST_REPORT.md` в применённом OpenCode checkout.
