# Хронолит / Hronolit

Литературные часы на электронных чернилах: вместо обычного циферблата — строка,
которая называет время суток. Этот пакет содержит автономное демо, генератор
карточек для e‑ink, адаптированную конфигурацию ESPHome и параметрический корпус.

Literary clock for e-paper. The demo uses **original sample text, not literary quotations**.
No account, cloud, microphone, or personal data is needed. Python's standard library
is enough for the browser demo; Pillow is only needed for PNG output.

## Demo / Быстрый старт

```sh
python3 demo.py
```

Откройте <http://127.0.0.1:8000>. Попробуйте 07:30 (точное совпадение),
14:00 (точное) и 20:05 (приблизительное совпадение ±7 минут). Если подходящей
строки нет, выбирается текст для части суток, затем запасная карточка. При
режиме «Сейчас» сервер берёт своё локальное время. `GET /api/card?at=14:00`
возвращает время, категорию, текст и источник в JSON.

## 7.5″ e-paper / Карточка для экрана

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py --font "/path/to/your/Cyrillic-font.ttf"
```

<http://127.0.0.1:8000/now.png?at=14:00> — монохромная карточка 800×480.
Шрифт не включён. Подойдёт собственный DejaVu Sans или другой TTF с кириллицей.
Для ESPHome привяжите сервер к конкретному адресу доверенной локальной сети
(`--host LAN_IP`), не публикуйте этот демонстрационный сервер в интернет.

- `firmware/trmnl.yaml`: пример для TRMNL 7.5″ DIY Kit, XIAO ESP32‑S3, 800×480.
  Не предназначен для ESP32‑C6 или всех вариантов TRMNL. Перед любой прошивкой
  сверьте разъёмы, контроллер и GPIO со своей ревизией платы и сохраните способ
  возврата к заводской прошивке.
- Скопируйте `firmware/secrets.yaml.example` в локальный `firmware/secrets.yaml`,
  задайте Wi‑Fi, отдельный пароль OTA и URL своего `/now.png`. Не коммитьте
  рабочий файл. Для локальной проверки конфигурации: `esphome config firmware/trmnl.yaml`.
  В демо прошивка не обязательна. Прошивка этого пакета на устройстве не проверялась.
- `case/hronolit.scad`: параметрический OpenSCAD-корпус. Проверьте размеры панели,
  платы и разъёмов. Геометрия по умолчанию относится к эталонной голой Waveshare
  7.5″ V2, а не гарантированно к корпусу TRMNL. Для вывода рамки:
  `openscad -D 'part="front"' -o front.stl case/hronolit.scad`.
  Остальные детали: `back`, `stand`; `assembly` предназначен для просмотра.
  Не обещаем посадку без примерки на вашем железе.

## Tests / Проверка

```sh
python3 -m unittest discover -s tests -v
HRONOLIT_TEST_FONT="/path/to/your/Cyrillic-font.ttf" python3 -m unittest discover -s tests -v
```

Это независимая демонстрационная сборка, не экспорт домашней установки.
Личная коллекция цитат, журналы, адреса, учётные данные, готовая прошивка
и сторонние художественные материалы не включены.

### Своя подборка / Custom corpus

`python3 demo.py --corpus examples/custom-corpus.json`

JSON в UTF‑8: список объектов, по одному на карточку. Нужны поля `kind`,
`text`, `author`, `work`, `source` (издание, страница или другая точная ссылка).
Для `exact` и `approximate` добавьте `at` формата `HH:MM`, для `period` —
`ночь`, `утро`, `день` или `вечер`; хотя бы одна карточка `fallback`
без `at` обязательна. При равном приоритете выбирается первая запись.
На домашнем устройстве держите свою подборку отдельно от репозитория;
публично распространяйте только разрешённые материалы. Короткие строки
предпочтительны для e‑ink; браузерный отчёт сохраняет полный текст и ссылку.

## License

Original project files: [MIT](LICENSE). Dependencies retain their own licenses.
