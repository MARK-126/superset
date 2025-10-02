# 🗃️ Configuración de Base de Datos PostgreSQL para Superset

## 📋 Resumen General

Este documento explica la configuración completa de PostgreSQL como **metadatabase** para Apache Superset, incluyendo la solución a problemas de entorno virtual y la configuración de usuario administrador.

---

## 🎯 ¿Qué es una Metadatabase?

La **metadatabase** es la base de datos que Superset usa para almacenar su propia información interna:

- 👥 **Usuarios y roles**
- 📊 **Definiciones de dashboards**
- 📈 **Configuraciones de gráficos**
- 🔌 **Conexiones a fuentes de datos**
- 📝 **Historial de consultas SQL**
- ⚙️ **Configuraciones del sistema**

### Arquitectura de Dos Bases de Datos

En nuestra configuración usamos **dos bases de datos PostgreSQL separadas**:

| Base de Datos | Propósito | Puerto | Contenido |
|---------------|-----------|--------|-----------|
| **metadata** | Metadatabase de Superset | 5433 | Usuarios, dashboards, configuraciones |
| **postgres** | Fuente de datos para análisis | 5432 | Datos de negocio (users, content, views, etc.) |

### SQLite vs PostgreSQL

| Aspecto | SQLite (Default) | PostgreSQL (Recomendado) |
|---------|------------------|--------------------------|
| **Escalabilidad** | Limitada | Alta |
| **Concurrencia** | Baja | Excelente |
| **Producción** | ❌ No recomendado | ✅ Ideal |
| **Backup/Recovery** | Complicado | Robusto |
| **Multi-usuario** | Problemático | Optimizado |

---

## 🏗️ Arquitectura de la Configuración

```
┌─────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   Superset      │────│   Metadata DB    │    │   Postgres DB    │
│   Container     │    │   Port: 5433     │    │   Port: 5432     │
│   Port: 8088    │    │  (Metadatabase)  │    │  (Data Source)   │
└─────────────────┘    └──────────────────┘    └──────────────────┘
         │                      │                        │
         │             ┌────────────────┐      ┌────────────────┐
         │             │ metadata_data  │      │    pgdata      │
         │             │   (Superset)   │      │  (Datos de     │
         │             └────────────────┘      │   negocio)     │
         │                                     └────────────────┘
         │                                              ↑
         │                                              │
         │                                     ┌────────────────┐
         └─────────────────────────────────────│ Data Generator │
                                               └────────────────┘
```

### Componentes Principales:

1. **Metadata PostgreSQL 13**: Base de datos de configuración de Superset
2. **Postgres PostgreSQL 13**: Base de datos fuente de datos para análisis
3. **psycopg2-binary**: Driver Python para conectar con PostgreSQL
4. **Superset**: Configurado para usar metadata como metadatabase
5. **Data Generator**: Genera datos de prueba en postgres
6. **Usuario Admin**: Usuario administrador para acceso inicial

---

## 🔧 Configuración de PostgreSQL como Metadatabase

### 1. Configuración en `superset_config.py`

```python
import os

# Configuración de la metadatabase (apunta a metadata, no a postgres)
SQLALCHEMY_DATABASE_URI = os.environ.get(
    'DATABASE_URL',
    'postgresql://superset:superset@metadata:5432/superset'
)

# Clave secreta para sesiones
SECRET_KEY = os.environ.get(
    'SUPERSET_SECRET_KEY',
    'tlR5WLxYi6UEYhxzF6tgaGJw4Go4djY4qVxjFTq2sy6vIigCiT5LzGIl'
)
```

**¿Por qué esta configuración?**
- `postgresql://`: Especifica el driver PostgreSQL
- `superset:superset`: Usuario y contraseña de la base de datos
- `@metadata`: Hostname del servicio Metadata PostgreSQL en Docker
- `:5432`: Puerto interno de PostgreSQL (expuesto como 5433 externamente)
- `/superset`: Nombre de la base de datos

**Nota importante:**
- **metadata**: Almacena la configuración interna de Superset
- **postgres**: Almacena los datos de negocio que se analizarán (se conecta desde la UI)

### 2. Variables de Entorno en Docker Compose

```yaml
environment:
  - DATABASE_URL=postgresql://superset:superset@postgres:5432/superset
  - SUPERSET_SECRET_KEY=tlR5WLxYi6UEYhxzF6tgaGJw4Go4djY4qVxjFTq2sy6vIigCiT5LzGIl
```

---

## 🐍 Driver psycopg2-binary: Conexión Python-PostgreSQL

### ¿Qué es psycopg2-binary?

**psycopg2-binary** es el adaptador de base de datos PostgreSQL más popular para Python:

- � **Conector nativo**: Interfaz eficiente entre Python y PostgreSQL
- 📦 **Versión precompilada**: No requiere compilación local
- ⚡ **Alto rendimiento**: Optimizado para operaciones de base de datos
- 🛡️ **Thread-safe**: Seguro para aplicaciones multi-hilo

### Problema del Entorno Virtual

**El problema original:**
```
ModuleNotFoundError: No module named 'psycopg2'
```

**¿Por qué ocurrió?**
- Superset `latest-dev` usa un entorno virtual interno
- Los paquetes se instalaban globalmente, no en el entorno virtual
- Superset no podía encontrar `psycopg2` en su entorno

**Solución aplicada:**
```dockerfile
# Instalar en el entorno virtual correcto
RUN pip install --user psycopg2-binary pymssql Authlib openpyxl Pillow
```

### Paquetes Adicionales Instalados

| Paquete | Propósito |
|---------|-----------|
| `psycopg2-binary` | 🐘 Conexión con PostgreSQL |
| `pymssql` | 🗄️ Conexión con SQL Server |
| `Authlib` | 🔐 Autenticación SSO |
| `openpyxl` | 📊 Soporte para archivos Excel |
| `Pillow` | 🖼️ Procesamiento de imágenes para PDFs |

---

## 👤 Usuario Administrador: Configuración y Acceso

### Creación del Usuario Admin

El usuario administrador se crea automáticamente durante la inicialización:

```bash
# Comando ejecutado automáticamente
superset fab create-admin \
  --username admin \
  --firstname Admin \
  --lastname User \
  --email admin@superset.com \
  --password admin
```

### Credenciales de Acceso

| Campo | Valor |
|-------|-------|
| **URL** | http://localhost:8088 |
| **Usuario** | `admin` |
| **Contraseña** | `admin` |
| **Email** | `admin@superset.com` |
| **Rol** | `Admin` (Todos los permisos) |

### Roles y Permisos del Sistema

```
Admin (Administrador)
├── 🔧 Gestión de usuarios
├── ⚙️ Configuración del sistema
├── 📊 Crear/editar dashboards
├── 🗄️ Gestionar fuentes de datos
├── 👥 Administrar roles
└── 📝 Acceso completo a SQL Lab

Alpha (Usuario Avanzado)
├── 📊 Crear/editar dashboards
├── 📈 Crear visualizaciones
├── 📝 Usar SQL Lab
└── 🔍 Explorar datos

Gamma (Usuario Básico)
├── 👀 Ver dashboards compartidos
├── 🔍 Explorar datos permitidos
└── 📊 Interactuar con filtros
```
```
---

## 🚀 Proceso de Inicialización Automática

### Script de Inicialización (`init-superset.sh`)

El contenedor ejecuta automáticamente estos pasos:

```bash
#!/bin/bash

# 1. Esperar a que Metadata DB esté listo
while ! pg_isready -h metadata -p 5432 -U superset; do
  sleep 1
done

# 2. Inicializar esquema de base de datos en metadata
superset db upgrade

# 3. Crear usuario administrador
superset fab create-admin \
  --username admin \
  --firstname Admin \
  --lastname User \
  --email admin@superset.com \
  --password admin

# 4. Cargar datos de ejemplo
superset load_examples

# 5. Inicializar roles y permisos
superset init

# 6. Iniciar servidor web
superset run -p 8088 --with-threads --reload --debugger --host 0.0.0.0
```

### ¿Qué hace cada paso?

#### 1. **Verificación de Metadata DB**
```bash
pg_isready -h metadata -p 5432 -U superset
```
- Espera hasta que Metadata DB esté listo para recibir conexiones
- Evita errores de conexión durante el arranque
- Se conecta al servicio `metadata`, no a `postgres`

#### 2. **Migración de Esquema (`superset db upgrade`)**
- Crea **todas las tablas** necesarias para Superset en **metadata**
- Ejecuta **+200 migraciones** de Alembic automáticamente
- Establece el **esquema completo** de la metadatabase

**Tablas principales creadas en metadata:**
```sql
-- Usuarios y autenticación
ab_user, ab_role, ab_user_role

-- Dashboards y visualizaciones
dashboards, slices, dashboard_slices

-- Fuentes de datos (conexiones, no los datos en sí)
dbs, tables, table_columns, datasources

-- Consultas y logs
query, logs

-- Configuración y cache
key_value, cache_keys
```

**Nota:** Los datos de negocio (users, content, views, etc.) se crean en la base de datos **postgres**, no en metadata.

#### 3. **Creación del Usuario Admin**
- Crea el usuario en la tabla `ab_user`
- Asigna automáticamente el rol "Admin"
- Permite el primer acceso al sistema

#### 4. **Carga de Ejemplos (`superset load_examples`)**
- Descarga datasets de ejemplo desde GitHub
- Crea dashboards demostrativos
- Configura conexiones de ejemplo
- Proporciona datos para empezar a explorar

#### 5. **Inicialización de Permisos (`superset init`)**
- Sincroniza definiciones de roles
- Configura permisos granulares
- Establece reglas de acceso a recursos

---

## 🔄 Conectividad y Red Docker

### Comunicación Entre Servicios

```yaml
# Superset se conecta a Metadata DB usando:
DATABASE_URL=postgresql://superset:superset@metadata:5432/superset
```

**Desglose de la URL:**
- `postgresql://` → Driver/protocolo
- `superset:superset` → Usuario:contraseña
- `@metadata` → Hostname del servicio Metadata PostgreSQL
- `:5432` → Puerto interno de PostgreSQL
- `/superset` → Nombre de la base de datos

**Conexión a Postgres DB (fuente de datos):**
```yaml
# Configurada manualmente en la UI de Superset:
postgresql://superset:superset@postgres:5432/superset
```
- Se usa para consultar datos de negocio (users, content, views, etc.)
- No es la metadatabase, es una fuente de datos más

### Red Docker Interna

```
superset_default (Red Docker)
├── superset-superset-1         (puerto 8088)
├── superset-metadata-1         (puerto 5433)
├── superset-postgres-1         (puerto 5432)
├── superset-pgadmin-1          (puerto 5050)
└── superset-data-generator-1
```

### Healthcheck de las Bases de Datos

```yaml
# Metadata DB
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U superset"]
  interval: 10s
  timeout: 5s
  retries: 5

# Postgres DB
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U superset"]
  interval: 10s
  timeout: 5s
  retries: 5
```

**Beneficios:**
- Docker Compose espera a que ambas bases de datos estén listas
- Evita errores de conexión durante el arranque
- Permite reinicio automático si alguna base de datos falla

---

## 💾 Persistencia y Backup

### Volúmenes de Datos PostgreSQL

```yaml
volumes:
  metadata_data:  # Metadata de Superset
    driver: local
  pgdata:         # Datos de negocio
    driver: local
```

**Ubicación física:**
```bash
# En macOS/Linux
/var/lib/docker/volumes/superset_metadata_data/_data/
/var/lib/docker/volumes/superset_pgdata/_data/

# Lista de volúmenes
docker volume ls

# Inspeccionar volúmenes
docker volume inspect superset_metadata_data
docker volume inspect superset_pgdata
```

### ¿Qué datos se guardan en cada volumen?

#### metadata_data (Configuración de Superset)
| Tipo de Dato | Descripción |
|--------------|-------------|
| 👥 **Usuarios** | Cuentas, roles, permisos |
| 📊 **Dashboards** | Configuraciones, layouts |
| 📈 **Charts** | Definiciones de gráficos |
| 🔌 **Datasources** | Conexiones a bases de datos |
| 📝 **Queries** | Historial de consultas SQL |
| ⚙️ **Settings** | Configuraciones del sistema |
| 🏷️ **Tags** | Etiquetas y metadatos |

#### pgdata (Datos de negocio)
| Tabla | Descripción |
|-------|-------------|
| 👤 **users** | Usuarios de la plataforma de streaming |
| 🎬 **content** | Películas y series |
| 📺 **episodes** | Episodios de series |
| 👁️ **views** | Visualizaciones de contenido |
| ⭐ **user_ratings** | Calificaciones de usuarios |
| 📋 **watchlist** | Lista de seguimiento de usuarios |

### Comandos de Backup

```bash
# Backup de Metadata (configuración de Superset)
docker-compose exec metadata pg_dump -U superset superset > metadata_backup_$(date +%Y%m%d).sql

# Backup de Datos de negocio
docker-compose exec postgres pg_dump -U superset superset > data_backup_$(date +%Y%m%d).sql

# Backup solo schema de metadata
docker-compose exec metadata pg_dump -U superset --schema-only superset > metadata_schema.sql

# Backup solo datos de postgres
docker-compose exec postgres pg_dump -U superset --data-only superset > data_only.sql

# Restaurar backup de metadata
docker-compose exec metadata psql -U superset superset < metadata_backup_20251001.sql

# Restaurar backup de datos
docker-compose exec postgres psql -U superset superset < data_backup_20251001.sql
```

---

## 🎯 Estado Final del Sistema

### ✅ Componentes Funcionando

| Componente | Estado | Puerto | Credenciales |
|------------|--------|--------|--------------|
| **Superset** | ✅ Activo | 8088 | admin/admin |
| **Metadata DB** | ✅ Activo | 5433 | superset/superset |
| **Postgres DB** | ✅ Activo | 5432 | superset/superset |
| **PgAdmin** | ✅ Activo | 5050 | marcosjake28@gmail.com/secret |
| **Data Generator** | ✅ Completado | - | - |

### 🎊 Lo que tienes ahora:

1. **✅ Dos bases de datos PostgreSQL separadas** (metadata + postgres)
2. **✅ Metadata DB** para configuración de Superset (puerto 5433)
3. **✅ Postgres DB** para datos de negocio (puerto 5432)
4. **✅ Driver psycopg2-binary** funcionando correctamente
5. **✅ Usuario admin** creado y accesible
6. **✅ Esquema completo** con todas las tablas en metadata
7. **✅ Datos de ejemplo** de streaming en postgres (users, content, etc.)
8. **✅ Datos de ejemplo** de Superset cargados
9. **✅ Roles y permisos** configurados
10. **✅ Persistencia de datos** garantizada en 2 volúmenes
11. **✅ Healthchecks** activos para ambas bases
12. **✅ Script de inicialización** robusto
13. **✅ Separación de concerns** entre metadata y datos

---

## 🔧 Comandos Útiles para Administración

### Gestión de Base de Datos

```bash
# Conectar a Metadata DB
docker-compose exec metadata psql -U superset -d superset

# Conectar a Postgres DB (datos)
docker-compose exec postgres psql -U superset -d superset

# Ver tablas creadas en Metadata
docker-compose exec metadata psql -U superset -d superset -c "\dt"

# Ver tablas creadas en Postgres (datos de negocio)
docker-compose exec postgres psql -U superset -d superset -c "\dt"

# Ver usuarios de Superset
docker exec -it superset-superset-1 superset fab list-users

# Crear usuario adicional
docker exec -it superset-superset-1 superset fab create-user \
  --username nuevo_usuario \
  --firstname Nuevo \
  --lastname Usuario \
  --email usuario@ejemplo.com \
  --password password123 \
  --role Gamma
```

### Monitoreo y Logs

```bash
# Ver logs de todos los servicios
docker-compose logs -f

# Ver solo logs de Superset
docker-compose logs -f superset

# Ver solo logs de Metadata DB
docker-compose logs -f metadata

# Ver solo logs de Postgres DB
docker-compose logs -f postgres

# Ver estado de todos los contenedores
docker-compose ps

# Ver uso de recursos
docker stats
```

### Mantenimiento

```bash
# Reiniciar todos los servicios
docker-compose restart

# Reconstruir solo Superset
docker-compose build superset --no-cache

# Limpiar y reiniciar
docker-compose down && docker-compose up -d

# Ver volúmenes de datos
docker volume ls | grep superset
```
```

**Solución:**
- Generamos una clave secura usando: `openssl rand -base64 42`
- Agregamos la variable de entorno: `SUPERSET_SECRET_KEY=tlR5WLxYi6UEYhxzF6tgaGJw4Go4djY4qVxjFTq2sy6vIigCiT5LzGIl`

### 3. Base de Datos No Inicializada
**Problema:**
- Superset iniciaba pero no podía hacer login
- Errores de configuración en el frontend

**Solución: Proceso de Inicialización Completo**

---

## 🚀 Proceso de Inicialización de la Base de Datos

### Paso 1: Migración de Esquema
```bash
docker-compose exec superset superset db upgrade
```

**¿Qué hace?**
- Crea todas las tablas necesarias para Superset
- Ejecuta todas las migraciones de Alembic (más de 200 migraciones)
- Establece el esquema completo de la base de datos

**Tablas principales creadas:**
- `ab_user` - Usuarios del sistema
- `dashboards` - Dashboards de Superset
- `slices` - Gráficos/visualizaciones
- `datasources` - Fuentes de datos
- `dbs` - Conexiones a bases de datos
- `query` - Historial de queries
- `logs` - Logs del sistema
- Y muchas más...

### Paso 2: Creación del Usuario Administrador
```bash
docker-compose exec superset superset fab create-admin \
  --username admin \
  --firstname Admin \
  --lastname User \
  --email admin@superset.com \
  --password admin
```

**¿Qué hace?**
- Crea el usuario administrador en la tabla `ab_user`
- Asigna el rol de "Admin" con todos los permisos
- Permite el primer acceso al sistema

### Paso 3: Inicialización de Roles y Permisos
```bash
docker-compose exec superset superset init
```

**¿Qué hace?**
- **Sync role definition**: Sincroniza las definiciones de roles
- **Admin perms**: Configura permisos para administradores
- **Alpha perms**: Configura permisos para usuarios avanzados
- **Gamma perms**: Configura permisos para usuarios básicos
- **SQL Lab perms**: Configura permisos para el laboratorio SQL
- **Database/Datasource permissions**: Crea permisos para fuentes de datos

---

## 📊 Estructura de Permisos

### Roles Creados:
1. **Admin**: Acceso completo a todo el sistema
2. **Alpha**: Puede crear y editar dashboards, pero no administrar usuarios
3. **Gamma**: Solo puede ver dashboards compartidos
4. **sql_lab**: Permisos específicos para usar SQL Lab

### Tipos de Permisos:
- **can_read**: Leer/ver recursos
- **can_write**: Crear/editar recursos
- **can_delete**: Eliminar recursos
- **datasource_access**: Acceso a fuentes de datos específicas
- **database_access**: Acceso a bases de datos específicas

---

## 🔄 Conexión entre Servicios

### Variables de Entorno Críticas:
```yaml
environment:
  - DATABASE_URL=postgresql://superset:superset@postgres:5432/superset
  - SUPERSET_SECRET_KEY=tlR5WLxYi6UEYhxzF6tgaGJw4Go4djY4qVxjFTq2sy6vIigCiT5LzGIl
```

### ¿Cómo funciona la conexión?
1. **Hostname**: `postgres` (nombre del servicio en docker-compose)
2. **Puerto**: `5432` (puerto interno de Docker)
3. **Credenciales**: Usuario `superset`, password `superset`
4. **Base de datos**: `superset`

### Healthcheck de PostgreSQL:
```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U superset"]
```
- Verifica que PostgreSQL esté listo para recibir conexiones
- Mejora la coordinación entre servicios

---

## 📁 Persistencia de Datos

### Volumen Docker:
```yaml
volumes:
  - pgdata:/var/lib/postgresql/data
```

**¿Qué guarda?**
- Todas las tablas de Superset
- Configuraciones de dashboards
- Usuarios y permisos
- Historial de queries
- Metadatos de fuentes de datos

**Ubicación:**
- Los datos se guardan en un volumen Docker llamado `pgdata`
- Persisten aunque elimines y recrees los contenedores

---

## 🎯 Estado Final

### Lo que tienes ahora:
✅ **Dos PostgreSQL 13** funcionando (metadata + postgres)
✅ **Base de datos `metadata`** completamente inicializada
✅ **Base de datos `postgres`** con datos de streaming
✅ **Usuario admin** creado con credenciales admin/admin
✅ **Roles y permisos** configurados correctamente
✅ **Esquema completo** con todas las tablas necesarias
✅ **Persistencia de datos** garantizada en 2 volúmenes
✅ **Healthchecks** funcionando para coordinación de servicios
✅ **Separación de concerns** entre metadata y datos  

### Acceso:
- **URL**: http://localhost:8088
- **Usuario**: admin
- **Password**: admin

---

## 🔧 Comandos Útiles para Mantenimiento

### Ver logs de la base de datos:
```bash
docker-compose logs postgres
```

### Conectarse directamente a PostgreSQL:
```bash
docker-compose exec postgres psql -U superset -d superset
```

### Backup de la base de datos:
```bash
docker-compose exec postgres pg_dump -U superset superset > superset_backup.sql
```

### Reiniciar solo la base de datos:
```bash
docker-compose restart postgres
```

### Ver el estado de la base de datos:
```bash
docker-compose exec superset superset db current
```

---

## 🚀 Para Integración con Airflow

Tu configuración actual es perfecta para integrar con Airflow:

1. **Red compartida**: Ya tienes la red `superset_default`
2. **Base de datos separada**: PostgreSQL dedicado para Superset
3. **Puertos configurados**: 8088 para Superset, 8080 disponible para Airflow
4. **Variables de entorno**: Configuración modular y extensible

---

## 📝 Notas Importantes

- **SECRET_KEY**: Mantén segura la clave secreta generada
- **Credenciales**: En producción, usa credenciales más seguras
- **Puerto 5432**: Expuesto para debugging, puedes quitarlo en producción
- **Volumen**: Los datos persisten aunque elimines los contenedores
- **Migraciones**: Se ejecutan automáticamente al actualizar Superset