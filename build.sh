#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

# Cria superusuário na primeira vez (ignora erro se já existir).
# Defina DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD no painel do Render.
python manage.py createsuperuser --noinput || true
