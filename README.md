# Payton Smyth Fleet — YaJarvis Plugin (`paytonsmyth-fleet`)

Lua-плагин (`api: 1`, `min_core: 0.11.0`) для [YaJarvis](https://github.com/newfpv/YaJarvis), превращающий Яндекс Станцию в голосовой оркестратор парка машин **[Payton Smyth Fleet](https://fleet.paytonsmyth.com/)** (Linux, macOS, Windows за NAT без SSH и VPN).

Работает на **`arm64` и `armv7`** без кросс-компиляции — один архив `jarvis-plugin.zip`.

> **Важно:**
> - Режим работы — **TLS-in-Transit** (E2EE `ps-e2ee-v1` недоступен в песочнице Lua; для сквозного шифрования требуется нативный Rust-плагин).
> - В настройке `mcp_token` указывайте **только `PaytonSmyth_mcp_...`** (роль `operator`), **не** `admin_token`!
> - По умолчанию включён `require_dry_run: true`: перед запуском команды без явного `confirmed: true` плагин сначала делает `dry_run: true` и просит голосовое подтверждение.
> - Статус: рабочий прототип (`v0.1.0`), валидированный статически по спецификации `PLUGIN-AGENT.md` (требуется полевой тест на колонке).

## Установка на колонку

1. Скачайте [`jarvis-plugin.zip` из последнего релиза](https://github.com/mnemonicadmin/yajarvis-paytonsmyth-fleet/releases/latest/download/jarvis-plugin.zip).
2. Откройте веб-панель YaJarvis (`http://<IP-колонки>:8080`) → **Плагины** → **Установить из файла** → выберите `jarvis-plugin.zip`.
3. В настройках плагина укажите:
   - **URL брокера Fleet:** `https://fleet.paytonsmyth.com` (без завершающего слэша);
   - **MCP токен:** ваш `PaytonSmyth_mcp_...` (роль `operator`).
4. Нажмите **«Проверить связь»**.

*(Для self-hosted брокера: добавьте свой домен или CIDR-подсеть в `network_allow` внутри `plugin.json` и пересоберите архив через `python3 test_plugin.py --pack`.)*

## Примеры голосовых команд

- **Мгновенные команды (без LLM, `fast_commands: true`):**
  - *«Джарвис, статус флота»*
  - *«Джарвис, кто онлайн во флоте»*
  - *«Джарвис, последний батч»*
- **Через нейросеть (`tools`):**
  - *«Джарвис, проверь аптайм на всех Linux-серверах во флоте»*
  - *«Джарвис, сколько свободного диска на prod-серверах»*
  - *«Джарвис, отмени последний батч во флоте»*

После запуска батча фоновый таймер сам опрашивает статус и озвучивает короткую сводку по завершении (`announce_done: true`).

## Инструменты LLM (`tools`)

| Инструмент | Описание |
|---|---|
| `fleet_list_nodes` | Список машин (онлайн/офлайн, ОС, предупреждения `DUP_VM!`) |
| `fleet_submit_batch` | Запуск `exec` / `agent` с защитой `dry_run` + `confirmed` |
| `fleet_get_batch` | Статус батча и краткий кластер ошибок |
| `fleet_get_node_output` | Фрагмент вывода узла (`[untrusted output]`) |
| `fleet_cancel_batch` | Отмена активного батча |

## Локальная проверка и сборка архива

```bash
python3 test_plugin.py --pack
```

## Лицензия

[Microsoft Reciprocal License (MS-RL)](LICENSE) — © 2026 Payton Smyth (`https://paytonsmyth.com`).
