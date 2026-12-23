# Сборка фирменного стиля iiRest

Готовый комплект находится в [iiRest-Fold](iiRest-Fold/README.md). Исходные векторные файлы в 01-logo/svg и макеты home.html, audit.html и buyer.png в 05-web хранятся вместе с производными материалами. Сохраните их при пересборке. Шрифты берутся из assets/fonts в корне проекта.

Для сборки нужны Python, Playwright с Chromium, fonttools с Brotli, PyMuPDF, Pillow и утилита pdftoppm из Poppler. Выполните из корня проекта по порядку.

```sh
python docs/brand/src/assets.py
python docs/brand/src/templates.py
python docs/brand/src/manual.py
python docs/brand/src/pack.py
```

manual.py обновляет также страницу brandbook/index.html. Проверьте миниатюры в proof/check.png. Папка proof и архив iiRest-Fold.zip остаются локально.
