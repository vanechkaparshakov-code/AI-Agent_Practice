# Ershov AI для OpenCode V2

Папка содержит воспроизводимый patch интеграции Ershov AI с OpenCode, собранный относительно upstream-коммита `ba9db8e75524c7f8fa9306582dc3ca1805aec6fa`.

## Состав

- `patches/opencode-v2.patch.gz` — исходный код Ershov UI и OpenCode Runtime: Orchestrator, Local Agent, Script Agent и External Agent, JSON handoff, инструменты, подтверждения операций, отображение вызванных агентов и их последних инструментов, desktop branding и проверки.
- `apply.sh` — проверяет точный базовый commit и чистоту checkout, затем проверяет и применяет patch.
- `LICENSE.OpenCode-MIT` и `NOTICE.md` — лицензия и уведомления об исходном OpenCode.

Размер сжатого patch: 2 247 119 байт. SHA-256: `0b7b88193b41ad0d91798f3248d0bfbc9d26ff5c5da94e78142cfab24a771de3`.

Все инструкции агентов хранятся в Markdown-файлах. Для HTTP API нужно задать `OPENCODE_EXTERNAL_API_HOSTS` со списком HTTPS-хостов. Учётные данные через HTTP URL и заголовки не принимаются; авторизованные интеграции подключайте через MCP. Script Agent выполняет скрипты в Runtime с запросом подтверждения, без sandbox.

Отдельного Ershov-аудита задач нет. Экран «Логи» показывает историю сессии, а файловые логи пишет стандартная система OpenCode в logfmt под каталогом данных OpenCode.

## Получение и применение

Из корня командного репозитория:

```sh
git clone --branch main https://github.com/vanechkaparshakov-code/AI-Agent_Practice.git AI-Agent_Practice
git clone https://github.com/anomalyco/opencode.git opencode-v2
git -C opencode-v2 checkout --detach ba9db8e75524c7f8fa9306582dc3ca1805aec6fa
./AI-Agent_Practice/ershov-ai/apply.sh ./opencode-v2
cd opencode-v2
bun install --frozen-lockfile
bun run dev:desktop
```

Скрипт откажется работать, если OpenCode не на требуемом commit или checkout имеет локальные изменения. Сначала запускается `git apply --check`.

## Проверки

После применения patch:

```sh
cd packages/core && bun typecheck
cd ../app && bun typecheck
cd ../.. && bun run lint:changed
```

Полноценные E2E и интеграционные тесты, запросы к реальному LLM и внешним API требуют отдельного запуска и не считаются подтверждёнными только на основании typecheck или lint.

### LLM TeamoRouter

Конфигурация регистрирует provider `teamorouter` и модели `deepseek-v4-flash-free` и `deepseek-v4-pro`; платная модель не выбирается автоматически. Ключ в проект не включён. Задайте `TEAMOROUTER_API_KEY` для процесса OpenCode или подключите provider штатной авторизацией OpenCode.
