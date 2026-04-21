# Brief Maestro del Proyecto — Plataforma Multi-Sucursal para Clínicas Dentales (base adaptable a otros verticales)

Hola Claude. Vas a ayudarme a construir una plataforma web desde cero. Este documento es el brief maestro del proyecto: contiene la visión, las reglas arquitectónicas, el stack, el orden de construcción y las fases con entregables. **Lee todo antes de empezar** y refiérete a él durante todo el desarrollo.

---

## 1. Visión del producto

Plataforma web de gestión multi-sucursal diseñada para **cadenas de clínicas dentales con 5-30 sucursales**. El dolor principal que resuelve es la **falta de visibilidad centralizada** del dueño sobre lo que ocurre en cada sede: citas, pacientes, ingresos, ocupación.

El sistema debe estar diseñado como **base adaptable a otros verticales** (veterinarias, talleres, estéticas, etc.) en el futuro, sin reescribir el core. Por eso la arquitectura de 3 capas es obligatoria (ver sección 3).

**Modelo de monetización:** implementación a medida (proyecto cerrado) + mantenimiento mensual. Esto significa que cada cliente tendrá su propia instancia desplegada; no es SaaS multi-cliente por ahora, pero el código debe permitir serlo después.

---

## 2. Stack técnico obligatorio

- **Backend:** Django 5.x + Django REST Framework (solo donde sea necesario; preferir vistas Django clásicas para lo administrativo)
- **Base de datos:** PostgreSQL 16 (no SQLite, ni siquiera en desarrollo)
- **Frontend:** Django Templates + HTMX + Alpine.js + Tailwind CSS. **No usar React, Vue ni SPAs**. HTMX es suficiente para toda la interactividad que necesitamos.
- **Autenticación:** `django.contrib.auth` con modelo `Usuario` custom heredando de `AbstractUser`
- **Permisos:** `django.contrib.auth` nativo + sistema custom de "scopes" por sucursal (explicado en sección 3)
- **Contenedores:** Docker + docker-compose desde el día uno
- **Gestión de dependencias:** `uv` o `pip-tools` con `requirements.in` + `requirements.txt`
- **Variables de entorno:** `django-environ` con archivos `.env` separados (dev, prod)
- **Tareas asíncronas:** Celery + Redis (solo se configura desde el inicio; se usará cuando aparezca la primera tarea pesada como envío de emails de recordatorio)
- **Tests:** `pytest` + `pytest-django` + `factory-boy` para fixtures
- **Linting/formato:** `ruff` + `black` + `mypy` (opcional pero recomendado)
- **Librerías frontend específicas:** FullCalendar.js para el calendario de citas, DataTables.js o `django-tables2` para tablas con filtros

**No instales librerías no mencionadas sin consultarme primero.** Si necesitas algo, propónmelo y justifica por qué.

---

## 3. Arquitectura obligatoria — Separación en 3 capas

El código se organiza en tres grupos de apps Django. **Esta separación es innegociable** porque es la que permite adaptar el sistema a otros verticales sin reescribir el core.

### Capa 1 — Core (infraestructura, nunca cambia por vertical)
- `apps/core` — modelos Organizacion, Sucursal, auditoría genérica
- `apps/accounts` — Usuario custom, autenticación, perfiles
- `apps/permissions` — sistema RBAC + scopes por sucursal
- `apps/common` — utilidades compartidas (mixins, managers base, abstractos)

### Capa 2 — Dominio común (útil a casi cualquier vertical)
- `apps/clients` — Clientes/Pacientes (ficha genérica + campos custom por vertical)
- `apps/catalog` — Productos, servicios, tratamientos
- `apps/scheduling` — Citas y calendario
- `apps/sales` — Ventas, tickets, cobros
- `apps/reporting` — Dashboards consolidados multi-sucursal

### Capa 3 — Vertical (específico de industria, intercambiable)
- `apps/dental` — odontograma, historial clínico, planes de tratamiento dental

### Reglas arquitectónicas innegociables

1. **Un módulo vertical NUNCA modifica código del core ni del dominio común.** Solo los extiende con sus propias tablas, vistas y templates. Si encuentras que necesitas modificar el core por un vertical, detente y consúltame — probablemente debe volverse una feature configurable del core.

2. **Todo modelo relacionado con datos de negocio DEBE tener `organizacion_id` y (cuando aplique) `sucursal_id`.** Esto es para aislamiento multi-tenant lógico. Debe existir un abstracto `OrganizacionScopedModel` en `apps/common` que fuerce esto.

3. **Toda query de datos de negocio DEBE filtrar automáticamente por las sucursales visibles al usuario.** Esto se implementa con un Manager custom y un middleware que inyecta el contexto del usuario. NUNCA escribas vistas que hagan `Modelo.objects.all()` directamente sobre tablas con datos de sucursal; usa siempre el manager con scope.

4. **Los tests son obligatorios para los filtros de permisos/scope.** Cada vez que crees un modelo nuevo con `sucursal_id`, escribe al menos un test que verifique que un usuario de la sucursal A no puede ver/modificar datos de la sucursal B.

5. **Usa Django Admin al máximo para las pantallas administrativas internas.** No construyas pantallas custom para CRUD que el admin puede resolver. Solo construye UI custom para las pantallas cara a usuario final (operativos, dueño, gerentes).

---

## 4. Modelo de permisos

Sistema RBAC con scopes:

- **Roles** (qué puede hacer): `DUEÑO`, `GERENTE_REGIONAL`, `ADMIN_SUCURSAL`, `OPERATIVO`, `RECEPCIONISTA`
- **Scope** (sobre qué datos): 
  - Dueño → toda la organización
  - Gerente Regional → conjunto de sucursales asignadas
  - Admin Sucursal → una sucursal específica
  - Operativo / Recepcionista → una sucursal específica
- **Permisos granulares** de Django (`view_`, `add_`, `change_`, `delete_`) se asignan por rol vía grupos

Implementa esto con una relación `Usuario ↔ Sucursal` (ManyToMany con campo extra `rol`), NO como un campo `rol` plano en Usuario. Un usuario puede tener roles distintos en sucursales distintas.

---

## 5. Plan de construcción por fases

**Muy importante:** no ejecutes todas las fases de corrido. Al final de cada fase **para, resume lo hecho, y espera mi OK** antes de seguir a la siguiente. Si una fase es muy grande, divídela en subfases y pausa también entre subfases. Prefiero revisar 200 líneas 5 veces que 3000 líneas una vez.

### Fase 0 — Setup del proyecto (Semana 1)

Entregable: proyecto Django arrancable en Docker, con estructura de carpetas lista pero mayoría vacía.

- Estructura de carpetas con las apps de la sección 3 creadas (vacías, solo con `apps.py` y `__init__.py`)
- `docker-compose.yml` con servicios: `web` (Django), `db` (Postgres), `redis`
- `Dockerfile` para el servicio web usando Python 3.12 slim
- Settings divididos: `config/settings/base.py`, `dev.py`, `prod.py`
- `.env.example` con todas las variables necesarias
- `requirements.in` con las dependencias base, compilado a `requirements.txt`
- README con instrucciones para levantar el proyecto (`docker compose up`, migraciones, crear superuser)
- `.gitignore`, `.editorconfig`, `pyproject.toml` con config de ruff/black
- Configurar `pytest-django` y un test tonto (`test_ping`) que pase

**Pausa aquí. Yo reviso, levanto el proyecto localmente, y te doy OK.**

### Fase 1 — Core mínimo + primer usuario funcional (Semana 1-2)

Entregable: sistema donde puedo entrar al Django Admin, crear una organización, sucursales y usuarios.

- `apps/core`: modelos `Organizacion` (nombre, slug, datos fiscales, logo) y `Sucursal` (organizacion, nombre, dirección, teléfono, horarios, activa)
- `apps/accounts`: modelo `Usuario` custom (AbstractUser + organizacion + sucursales M2M a través de tabla `UsuarioSucursal` con campo `rol`)
- `apps/common`: clase abstracta `OrganizacionScopedModel` con `organizacion` FK + manager custom
- Registrar todos en Django Admin con configuración decente
- Migraciones iniciales
- Tests: creación de modelos, constraints básicos

**Pausa aquí. Reviso el modelo de datos, te doy OK o te pido ajustes.**

### Fase 2 — Autenticación + middleware de scope (Semana 2)

Entregable: login funcional, middleware que inyecta contexto del usuario en cada request.

- Login/logout con templates propios (simples, sin diseño aún)
- Reset de password por email (consola en dev)
- Middleware `OrganizacionScopeMiddleware` que añade a `request` la organización y sucursales visibles del usuario
- Manager `ScopedManager` en `apps/common` que filtra automáticamente por esas sucursales
- Decorador `@rol_requerido('DUEÑO', 'ADMIN_SUCURSAL')` para vistas
- Tests: un usuario de sucursal A NO puede ver datos de sucursal B (aunque aún no haya "datos" reales; el test valida el mecanismo con un modelo de prueba)

**Pausa aquí.**

### Fase 3 — Módulo Clients (Pacientes) con filtrado por scope (Semana 3)

Entregable: gestión de pacientes funcionando, filtrada por sucursal.

- `apps/clients`: modelo `Cliente` (datos básicos: nombre, apellidos, teléfono, email, fecha_nacimiento, género, dirección, sucursal_origen, organizacion, activo, notas)
- Campo `datos_extra` tipo JSONField para que cada vertical guarde información específica sin modificar el modelo
- Vistas CRUD con Django Views + HTMX para búsqueda/filtrado en vivo
- Templates con Tailwind (simples pero limpios)
- Integración con Django Admin
- Tests de permisos: usuarios solo ven pacientes de sus sucursales; dueño ve todos

**Pausa aquí.**

### Fase 4 — Módulo Scheduling (Citas) + vista calendario (Semana 4)

Entregable: calendario de citas funcionando por sucursal y consolidado para el dueño.

- `apps/scheduling`: modelos `Profesional` (FK a Usuario, especialidad, sucursales donde atiende), `Cita` (cliente, profesional, sucursal, inicio, fin, estado, notas, motivo)
- Estados de cita: `PROGRAMADA`, `CONFIRMADA`, `EN_CURSO`, `COMPLETADA`, `CANCELADA`, `NO_ASISTIO`
- Vista calendario por sucursal con FullCalendar.js (drag and drop para reagendar)
- Vista consolidada multi-sucursal para el dueño (filtros por sucursal, profesional)
- Validaciones: no solapar citas de un profesional, no agendar fuera de horarios de sucursal
- Tests: crear cita, validar conflictos, filtrado por scope

**Pausa aquí.**

### Fase 5 — Dashboard del dueño (Semana 5)

Entregable: pantalla principal del dueño con métricas consolidadas en tiempo real.

- `apps/reporting`: vistas y templates para dashboard
- Métricas: citas del día por sucursal, citas completadas vs canceladas, pacientes nuevos esta semana por sucursal, top 5 profesionales por citas
- Gráficas simples con Chart.js (no Plotly ni librerías pesadas)
- Permisos: solo DUEÑO y GERENTE_REGIONAL acceden; el dashboard respeta scope (un gerente regional solo ve sus sucursales asignadas)
- Tests de permisos y agregaciones

**Pausa aquí. Al final de esta fase ya tenemos MVP demostrable a un prospecto.**

### Fase 6 — Módulo Dental (primer vertical) (Semanas 6-8)

Entregable: funcionalidad específica de clínica dental encima del core.

- `apps/dental`: modelos `Tratamiento` (catálogo por organización), `PlanTratamiento` (paciente, tratamientos planificados, presupuesto), `HistorialClinico` (entradas por consulta), `Odontograma` (estructura JSON del estado dental del paciente)
- Odontograma interactivo (SVG + Alpine.js) para marcar piezas dentales
- Vincular citas con tratamientos (al completar cita, registrar qué tratamiento se hizo)
- Tests de integración entre módulos

**Pausa aquí.**

### Fase 7 — Catálogo + Ventas básicas (Semanas 9-10)

Entregable: registro de cobros por consulta/tratamiento y reportería de ingresos.

- `apps/catalog`: `Servicio` (genérico, no dental-específico), `Producto` (si hay venta de productos)
- `apps/sales`: `Venta` (cliente, sucursal, items, total, método de pago, estado), `ItemVenta`
- Flujo: al completar cita o tratamiento, generar venta asociada
- Reportes de ingresos por sucursal, por profesional, por tratamiento
- **No implementes CFDI/facturación fiscal mexicana todavía**. Eso es una fase aparte grande cuando haya un cliente real que lo exija.

**Pausa aquí.**

### Fases posteriores (las definimos cuando lleguemos):
- Notificaciones (email/SMS/WhatsApp) de recordatorio de cita
- Gestión de inventario (insumos dentales)
- Facturación CFDI (integrar con PAC mexicano)
- Portal del paciente (self-service)
- Reportes avanzados y exportación
- Despliegue en producción real

---

## 6. Reglas de trabajo conmigo

1. **Pausa al final de cada fase y subfase importante.** Dame un resumen de lo hecho, cualquier decisión que hayas tomado, archivos creados/modificados, y espera mi OK antes de continuar.

2. **Si tienes una duda de diseño, PREGÚNTAME.** No asumas. Ejemplos de cosas que debes preguntar: nombres de campos ambiguos, qué hacer cuando un caso de uso no está claro, si un dato debe ser único o no, cómo modelar una relación poco obvia.

3. **Escribe código idiomático Django.** Nada de reinventar ruedas. Usa `get_object_or_404`, `LoginRequiredMixin`, `CreateView/UpdateView/ListView` cuando tengan sentido, `ModelForm` para formularios, signals cuando corresponda (con moderación), etc.

4. **Comenta solo lo no obvio.** No pongas comentarios tipo `# Crear usuario`. Sí comenta decisiones arquitectónicas, reglas de negocio sutiles, o por qué elegiste un approach raro.

5. **Los migrations son sagrados.** Una vez creada una migración, no la modifiques. Si te equivocaste, crea una nueva migración que corrija. Nunca edites migraciones ya aplicadas.

6. **Tests obligatorios para:** filtros de permisos/scope, reglas de negocio críticas (ej: no solapar citas), signals que modifican datos. No pido 100% coverage, pido cobertura en lo que puede romper silenciosamente.

7. **Antes de crear cualquier archivo, dime qué vas a crear.** En una lista corta. Luego procedes. Esto me permite detenerte si hay algo mal.

8. **Respeta las 3 capas de arquitectura (sección 3) a rajatabla.** Si sientes la tentación de que un módulo vertical toque el core, para y consúltame.

9. **Español en el dominio, inglés en el código.** Los nombres de modelos, campos y textos visibles al usuario son en español (es un sistema para usuarios hispanohablantes). Los nombres de variables internas, funciones técnicas, tests, commits pueden ser en inglés siguiendo convenciones Python. Ejemplo: modelo `Cita` con campo `fecha_inicio`, pero método interno `get_overlapping_appointments()`.

10. **Si algo no está claro en este brief, pregúntame antes de programar.** Prefiero aclarar 5 minutos que desperdiciar 2 horas de código mal orientado.

---

## 7. Primera acción

Empieza por la **Fase 0 — Setup del proyecto**. Antes de escribir ningún archivo, dame:

1. Lista de archivos que vas a crear
2. Versiones exactas de dependencias principales que vas a fijar (Django, DRF, Postgres driver, etc.)
3. Cualquier duda o decisión que necesites que confirme

Espera mi OK y procede.
