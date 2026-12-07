# Проєкт моніторингу обладнання (ЛР 15–18)

## Профіль проєкту (Варіант 2)
- **Ситуація:** Теплиця розсади
- **Пристрої (Device):** Теплиця скло; Теплиця плівка; Двір
- **Параметри пошуку та порогу:** запит `q = "Теплиця"`, поріг температури `30 °C`
- **План даних (наступні етапи ЛР 16–18):** 3 пристрої (`Device`), 2 паспорти (`DevicePassport`), 3 мітки (`Tag`), зв'язки міток, 10 вимірювань (`Measurement`) у форматі ISO 8601 UTC (`+00:00`) із точністю `Decimal`.

## Середовище та запуск
- **Python:** 3.13.14
- **Django:** 6.1.2

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000