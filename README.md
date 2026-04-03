# SEIIDA Evaluacion Docente

Aplicacion web formal para consulta de resultados docentes con backend en Flask, autenticacion de usuarios, base de datos SQL e importacion desde Excel.

## Estructura

- `seiida_app/`: backend, rutas y modelos
- `templates/`: vistas HTML del login, docente y administrador
- `static/`: estilos
- `scripts/import_excel.py`: importa el Excel y crea usuarios docentes
- `render.yaml`: blueprint para desplegar en Render con Postgres
- `wsgi.py`: punto de entrada para despliegue

## Puesta en marcha local

1. Crear un entorno virtual e instalar dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r /Users/adfurlong/Documents/Codex/requirements.txt
```

2. Configurar variables de entorno con base en:

`/Users/adfurlong/Documents/Codex/.env.example`

3. Importar la base de docentes y generar accesos:

```bash
PYTHONPATH=/Users/adfurlong/Documents/Codex python3 /Users/adfurlong/Documents/Codex/scripts/import_excel.py
```

4. Levantar la aplicacion:

```bash
cd /Users/adfurlong/Documents/Codex
flask --app wsgi:app run --debug
```

La primera importacion puede tardar varios minutos si se generan miles de hashes de contrasena. Puedes ajustar el costo con `PASSWORD_HASH_METHOD` segun tu entorno.

## Despliegue en Render

1. Sube este repositorio a GitHub.
2. En Render, crea el stack desde `render.yaml`.
3. Completa `ADMIN_EMAIL` y `ADMIN_PASSWORD` al crear el servicio.
4. Una vez desplegado, entra con el admin y usa la seccion `Importar Excel`.
5. Descarga el CSV de contrasenas temporales desde el panel admin despues de cada importacion.

La app ya no depende de una ruta local de Excel para funcionar en web: en Render la carga se hace desde el navegador del administrador.

## Accesos iniciales

- Admin:
  Usa `ADMIN_EMAIL` y `ADMIN_PASSWORD` de tus variables de entorno.
- Docentes:
  El script genera contrasenas temporales para usuarios nuevos en:
  `/Users/adfurlong/Documents/Codex/data/teacher_passwords.csv`

## Despliegue web alterno

Fuera de Render, esta app tambien puede desplegarse con Gunicorn:

```bash
gunicorn --bind 0.0.0.0:8000 wsgi:app
```

Puedes usarla en Railway, Fly.io o en un servidor Linux con Nginx como proxy inverso.

## Alcance actual

- Login por usuario con sesion de servidor
- Vista privada para cada docente
- Panel administrativo con resumen y reseteo de contrasenas
- Persistencia en SQLite
- Importacion desde el Excel institucional

## Siguiente mejora recomendada

Antes de publicarla a produccion para uso masivo, conviene agregar recuperacion de contrasena por correo, limite de intentos de acceso y almacenamiento duradero para archivos exportados.
