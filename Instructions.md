# Запуск и проверка

Каждый этап начинается в корне репозитория. Для первого нужен Python 3.10,
для второго и третьего — Docker; для третьего также нужен Docker Compose.
Пример запроса находится в `services/example.json`.

## 1. Python

```bash
cd services
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn ml_service.app:app --host 127.0.0.1 --port 18000
```

Во втором терминале из корня репозитория:

```bash
curl -sS -H 'Content-Type: application/json' --data-binary @services/example.json http://127.0.0.1:18000/predict
```

Ожидаемый ответ во всех трёх вариантах запуска:
`{"user_id":"student-1","prediction":24970956.93015873}`.
Swagger с примером запроса доступен на `/docs`. Запрос с `total_area: 0` возвращает HTTP 422.

## 2. Отдельный Docker-контейнер

```bash
cd services
sudo docker image build -f Dockerfile_ml_service -t housing-api:sprint3-final .
sudo docker container run -d --name housing-api-check --env-file .env -p 127.0.0.1:18001:8000 housing-api:sprint3-final
```

После запуска Uvicorn:

```bash
curl -sS -H 'Content-Type: application/json' --data-binary @example.json http://127.0.0.1:18001/predict
```

Чтобы остановить и удалить этот контейнер: `sudo docker container rm -f housing-api-check`.

## 3. Docker Compose

При первом запуске создайте персональную копию настроек с паролем Grafana:

```bash
cd services
config="$HOME/sprint3-compose.env"
if [ ! -f "$config" ]; then
  (umask 077 && sed "s/^GRAFANA_PASS=$/GRAFANA_PASS=$(openssl rand -hex 16)/" .env > "$config")
fi
sudo docker compose --env-file "$config" -p housing-release up -d --build
sudo docker compose --env-file "$config" -p housing-release ps
```

Проверка прогноза и сбора метрик:

```bash
curl -sS -H 'Content-Type: application/json' --data-binary @example.json http://127.0.0.1:18002/predict
curl -sS http://127.0.0.1:18002/metrics
curl -sS -G http://127.0.0.1:19090/api/v1/query --data-urlencode 'query=up{job="housing"}'
```

API доступен на `127.0.0.1:18002`, Prometheus — на `127.0.0.1:19090`,
Grafana — на `127.0.0.1:13000`. Значение `1` для `up{job="housing"}`
подтверждает, что Prometheus получает метрики API. При работе с удалённой ВМ
пробросьте порт Grafana по SSH: `-L 13000:127.0.0.1:13000`.

## 4. Дашборд и нагрузка

Войдите в Grafana с учётными данными из `$HOME/sprint3-compose.env`.
Откройте Dashboards → New → Import, загрузите `dashboard.json` из корня
репозитория и нажмите Import. Источник Prometheus настраивается при запуске Compose.

В каталоге `services` выполните:

```bash
python3 simulate.py http://127.0.0.1:18002/predict
```

Скрипт отправляет 120 запросов. Выберите последние 10 минут и обновление
каждые 5 секунд. Во время нагрузки растёт счётчик прогнозов, на графике
появляется поток запросов и отображается средний прогноз за минуту.
Результат сохранён в `dashboard.jpg`.
