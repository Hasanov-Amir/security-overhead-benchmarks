# Экспериментальный стенд

## «Анализ влияния мер безопасности на производительность веб-приложения»

---

## Структура проекта

```text
diploma-experiment/
├── app/
│   ├── index.js          ← Express.js приложение (все 4 конфигурации)
│   ├── package.json
│   └── Dockerfile
├── nginx/
│   ├── nginx-baseline.conf   ← Nginx без WAF
│   └── nginx-waf.conf        ← Nginx с ModSecurity
├── modsecurity/
│   ├── modsecurity-detection.conf  ← CRS Level 1
│   └── modsecurity-blocking.conf   ← CRS Level 3
├── k6-scripts/
│   └── k6-test.js        ← Сценарий нагрузочного тестирования
├── results/              ← Сюда сохраняются результаты
├── docker-compose.stage1-baseline.yml
├── docker-compose.stage2-waf-detection.yml
├── docker-compose.stage3-waf-blocking.yml
├── docker-compose.stage4-full.yml
├── run_experiment.sh     ← Запуск всех 4 этапов подряд
└── analyze_results.py    ← Построение графиков для диплома
```

---

## Установка зависимостей

### 1. Docker Desktop (Windows)

Скачать: https://www.docker.com/products/docker-desktop/
После установки убедиться, что Docker запущен (иконка в трее).

### 2. k6 (инструмент нагрузочного тестирования)

**Windows (через winget):**

```powershell
winget install k6 --source winget
```

**Windows (через Chocolatey):**

```powershell
choco install k6
```

**macOS:**

```bash
brew install k6
```

**Ubuntu/Debian:**

```bash
sudo gpg -k
sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update && sudo apt-get install k6
```

### 3. Python + matplotlib (для графиков)

```bash
pip install matplotlib numpy
```

---

## Запуск эксперимента

#### Этап 1 — Baseline (без защиты)

```bash
docker compose -f docker-compose.stage1-baseline.yml up -d --build
# Подождать 15 секунд
k6 run -e BASE_URL=http://localhost:80 -e STAGE=baseline k6-scripts/k6-test.js
```

#### Этап 2 — WAF Detection (CRS Level 1)

```bash
docker compose -f docker-compose.stage1-baseline.yml down
docker compose -f docker-compose.stage2-waf-detection.yml up -d
# Подождать 20 секунд (WAF-образ скачивается при первом запуске)
k6 run -e BASE_URL=http://localhost:80 -e STAGE=waf_detection k6-scripts/k6-test.js
```

#### Этап 3 — WAF Blocking (CRS Level 3)

```bash
docker compose -f docker-compose.stage2-waf-detection.yml down
docker compose -f docker-compose.stage3-waf-blocking.yml up -d
# Подождать 15 секунд
k6 run -e BASE_URL=http://localhost:80 -e STAGE=waf_blocking k6-scripts/k6-test.js
```

#### Этап 4 — Полная защита

```bash
docker compose -f docker-compose.stage3-waf-blocking.yml down
docker compose -f docker-compose.stage4-full.yml up -d
# Подождать 15 секунд
k6 run -e BASE_URL=http://localhost:80 -e STAGE=full_protection k6-scripts/k6-test.js
```

---

## Построение графиков для диплома

После завершения всех этапов:

```bash
python3 analyze_results.py
```

Графики сохранятся в `results/charts/`:

- `fig4_1_latency.png`   → Рисунок 4.1 (P50/P95/P99 grouped bar)
- `fig4_2_rps.png`       → Рисунок 4.2 (пропускная способность)
- `fig4_3_errors.png`    → Рисунок 4.3 (процент ошибок)
- `fig4_4_normalized.png`→ Рисунок 4.4 (нормализованное сравнение)

---

## Просмотр логов WAF в реальном времени

```bash
# Логи ModSecurity (срабатывания правил)
docker exec diploma_nginx_waf tail -f /var/log/modsecurity/audit.log

# Логи Nginx
docker logs -f diploma_nginx_waf

# Логи приложения
docker logs -f diploma_app
```

---

## Проверка работы приложения вручную

```bash
# Health check
curl http://localhost:80/health

# Получить пользователей
curl http://localhost:80/api/users

# Получить товары
curl http://localhost:80/api/products?page=1&limit=5

# Аутентификация
curl -X POST http://localhost:80/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"securepass123"}'

# Создать пользователя
curl -X POST http://localhost:80/api/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice","email":"alice@test.com","age":28}'
```

---

## Тест на атаки (для демонстрации WAF)

Следующие запросы должны блокироваться WAF на этапах 3 и 4:

```bash
# SQL Injection
curl "http://localhost:80/api/users?id=1' OR '1'='1"

# XSS
curl "http://localhost:80/api/users?name=<script>alert(1)</script>"

# Path Traversal
curl "http://localhost:80/api/users?file=../../../etc/passwd"
```

На Baseline и WAF Detection эти запросы пройдут (или будут залогированы), на WAF Blocking — заблокированы с HTTP 403.

---

## Остановка всех контейнеров

```bash
docker compose -f docker-compose.stage4-full.yml down
docker system prune -f  # очистка неиспользуемых образов
```
