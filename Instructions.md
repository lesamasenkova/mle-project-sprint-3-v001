# Запуск сервиса оценки квартир

Начинайте каждый этап из корня репозитория. Команды предназначены для Linux на учебной ВМ. Используется Python 3.10. В примере модель обучена на четырёх искусственных примерах. Её прогноз для 54 м² около 8 100 000 рублей служит проверкой передачи данных.

## 1. Запуск в Python
```bash
cd services
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python create_demo.py
uvicorn ml_service.app:app --host 127.0.0.1 --port 8000
```
Оставьте процесс работающим. Во втором терминале из корня репозитория:
```bash
curl -sS -X POST http://localhost:8000/predict -H 'Content-Type: application/json' --data-binary @services/example.json
```
Ответ содержит user_id и prediction. Схема и пример доступны в /docs. При неверном теле запроса ожидается HTTP 422. Перед этапом 2 остановите Uvicorn нажатием Ctrl+C.

## 2. Запуск одного контейнера
Из корня репозитория:
```bash
cd services
docker image build -t housing-api:sprint3 -f Dockerfile_ml_service .
docker container run -d --name housing-sprint3 --env-file .env -p 127.0.0.1:8000:8000 housing-api:sprint3
curl -sS http://localhost:8000/predict -H 'Content-Type: application/json' --data-binary @example.json
```
Если контейнер ещё запускается, повторите запрос после появления Application startup complete в docker logs housing-sprint3. Перед этапом 3 освободите порт с помощью docker container rm -f housing-sprint3.

## 3. API, Prometheus и Grafana
```bash
cd services
docker compose up -d --build
docker compose ps
curl -sS http://localhost:8000/predict -H 'Content-Type: application/json' --data-binary @example.json
curl -sS http://localhost:8000/metrics
```
На ВМ API доступен на localhost:8000, Prometheus на localhost:9090, Grafana на localhost:3000. Для браузера на Windows пробросьте нужные порты через SSH по инструкции кабинета. В Grafana войдите с GRAFANA_USER и GRAFANA_PASS из services/.env. Источник Housing Prometheus настраивается автоматически. В Dashboards → New → Import загрузите корневой dashboard.json. При повторном импорте подтвердите обновление этого дашборда.

## 4. Нагрузка и результаты
```bash
python3 services/simulate.py
```
Скрипт отправляет 120 запросов с секундной паузой. Выберите последние 10 минут в Grafana. Проверьте панели после первой минуты нагрузки. Сохраните снимок своего дашборда с графиками в dashboard.jpg вместо изображения из шаблона. После просмотра выполните из services команду docker compose down.

## Переход на модель второго проекта
Экспортируйте доверенный обученный sklearn-пайплайн вместе с преобразованиями, с входными именами колонок feature_names_in_. Сохраните его как services/models/final.joblib. Зафиксируйте версии библиотек из среды обучения и добавьте библиотеки кастомных трансформеров, если они есть. Проверьте входные колонки, типы и предсказание на одном примере из проекта 2 против прямого вызова pipeline.predict. Если модель ждёт иные поля, обновите FlatRequest, example.json и пример Swagger. Укажите MODEL_PATH=models/final.joblib в services/.env для контейнеров. Для этапа 1 запустите из services команду MODEL_PATH=models/final.joblib uvicorn ml_service.app:app. Пересоберите образ и повторите все четыре проверки. В README впишите имя своего бакета.
