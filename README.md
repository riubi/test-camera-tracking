# Трекинг людей и подсчёт входов/выходов

Ruslan Papina, группа М25-555

Домашнее задание №1. Есть шумные детекции людей с пропусками, нужно вести людей с одними и теми же ID и считать, сколько вошло и вышло через линию. Калман, трекер и счётчик написаны сами, из scipy взят только `linear_sum_assignment`.

Отчёт: [REPORT.md](REPORT.md)

## Что где

- `starter_kit/src/kalman.py` - фильтр Калмана
- `starter_kit/src/tracker.py` - трекер
- `starter_kit/src/counter.py` - счётчик пересечений линии
- `starter_kit/src/main.py` - запуск на сцене
- `starter_kit/configs/` - готовые конфиги, не менял
- `starter_kit/analysis/` - скрипты для эксперимента с пропусками и разбора ошибок
- `starter_kit/results/` - результаты по сценам и эксперимент `gaps/`
- `starter_kit/interactive/` - просмотр в браузере
- `data/` - видео и детекции

## Результаты

| сцена | вход / выход | надо | ошибка |
|---|---|---|---|
| debug | 2 / 1 | 2 / 1 | 0 |
| development | 5 / 5 | 3 / 3 | 4 |
| challenge | 8 / 8 | неизвестно | - |

## Как запустить

Из папки `starter_kit`:

```bash
pip install -r requirements.txt

python -m src.main --data ../data/debug --output results/debug --config configs/easy.yaml
python -m src.evaluate --data ../data/debug --results results/debug
python -m src.main --data ../data/development --output results/development --config configs/medium.yaml
python -m src.evaluate --data ../data/development --results results/development
python -m src.main --data ../data/challenge --output results/challenge --config configs/hard.yaml

python -m src.prepare_gaps --data ../data/debug --output ../data/gap_experiment
python -m analysis.run_gaps
```

Просмотр в браузере:

```bash
python -m src.export_dashboard --project .. --results-root results --output interactive/data.js
cd .. && python -m http.server 8000
```

и открыть http://localhost:8000/starter_kit/interactive/
