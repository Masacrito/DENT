# DENT — Plataforma Multi-Sucursal para Clínicas Dentales

Django 5.2 · PostgreSQL 16 · Redis 7 · Docker

---

## Levantar el proyecto

### 1. Clonar y configurar variables de entorno

```bash
cp .env.example .env
```

Edita `.env` si necesitas cambiar credenciales. Los valores de ejemplo funcionan directamente en Docker.

### 2. Construir e iniciar los servicios

```bash
docker compose up --build
```

Esto levanta tres servicios: `web` (Django en puerto 8000), `db` (PostgreSQL 16) y `redis`.

### 3. Ejecutar migraciones

```bash
docker compose exec web python manage.py migrate
```

### 4. Crear superusuario

```bash
docker compose exec web python manage.py createsuperuser
```

### 5. Acceder

- App: http://localhost:8000
- Admin: http://localhost:8000/admin/

---

## Desarrollo local (sin Docker)

Requiere Python 3.12 y PostgreSQL 16 corriendo localmente.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # ajusta DATABASE_URL a tu PG local
python manage.py migrate
python manage.py runserver
```

---

## Tests

```bash
# Con Docker
docker compose exec web pytest

# Local
pytest
```

---

## Dependencias

Gestionadas con `pip-tools`.

```bash
# Editar requirements.in, luego compilar:
pip-compile requirements.in -o requirements.txt

# Para dev:
pip-compile requirements-dev.in -o requirements-dev.txt
```

---

## Estructura del proyecto

```
apps/
  core/         Organización, Sucursal, auditoría
  accounts/     Usuario custom, autenticación
  permissions/  RBAC + scopes por sucursal
  common/       Mixins, managers, abstractos compartidos
  clients/      Clientes / Pacientes
  catalog/      Servicios, productos
  scheduling/   Citas y calendario
  sales/        Ventas y cobros
  reporting/    Dashboards consolidados
  dental/       Vertical: odontograma, historial clínico
config/
  settings/
    base.py     Configuración común
    dev.py      Sobreescrituras para desarrollo
    prod.py     Sobreescrituras para producción
```
