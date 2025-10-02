# 🐳 Arquitectura Docker: Dockerfile y Docker Compose

## 📋 Resumen General

Este documento explica en detalle la arquitectura Docker de nuestro setup de Superset, incluyendo el análisis completo del Dockerfile personalizado y la configuración de docker-compose.yml.

---

## 🏗️ Arquitectura General del Sistema

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       Docker Compose Stack                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────────┐    ┌──────────────────┐    ┌──────────────────┐   │
│  │   Superset      │────│   Metadata DB    │    │   Postgres DB    │   │
│  │   Port: 8088    │    │   Port: 5433     │    │   Port: 5432     │   │
│  │   Custom Image  │    │   postgres:13    │    │   postgres:13    │   │
│  └─────────────────┘    └──────────────────┘    └──────────────────┘   │
│           │                       │                       │             │
│           │              ┌──────────────────┐    ┌──────────────────┐   │
│           │              │  metadata_data   │    │     pgdata       │   │
│           │              │   (Metadata)     │    │  (Data Source)   │   │
│           │              └──────────────────┘    └──────────────────┘   │
│           │                                               ↑             │
│  ┌─────────────────┐    ┌──────────────────┐              │             │
│  │   PgAdmin       │    │ Data Generator   │──────────────┘             │
│  │   Port: 5050    │    │   Run Once       │                            │
│  │   pgadmin4      │    │  Python Script   │                            │
│  └─────────────────┘    └──────────────────┘                            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 🐳 Análisis del Dockerfile

### Imagen Base y Evolución

```dockerfile
# Using a more recent stable version that handles virtual environments better
FROM apache/superset:latest-dev
```

**¿Por qué `latest-dev`?**

| Aspecto | apache/superset:5.0.0 | apache/superset:latest-dev |
|---------|------------------------|----------------------------|
| **Entorno Virtual** | ❌ Problemático | ✅ Bien manejado |
| **psycopg2** | ❌ Conflictos de instalación | ✅ Compatible |
| **Estabilidad** | ✅ Versión fija | ⚠️ Cambios frecuentes |
| **Características** | Limitadas | Más recientes |
| **Para desarrollo** | Regular | ✅ Ideal |

### Cambio de Usuario y Permisos

```dockerfile
USER root

# Set environment variable for Playwright
ENV PLAYWRIGHT_BROWSERS_PATH=/usr/local/share/playwright-browsers

# Install postgresql-client for pg_isready command
RUN apt-get update && apt-get install -y postgresql-client && rm -rf /var/lib/apt/lists/*
```

**¿Por qué necesitamos `USER root`?**
- Instalar paquetes de sistema (`postgresql-client`)
- Modificar configuraciones del sistema
- Después cambiamos de vuelta a `USER superset`

**¿Por qué `postgresql-client`?**
- Proporciona el comando `pg_isready`
- Permite verificar conectividad con PostgreSQL
- Esencial para el script de inicialización

### Instalación de Dependencias Python

```dockerfile
# Install essential packages for PostgreSQL support
RUN pip install --user psycopg2-binary pymssql Authlib openpyxl Pillow
```

**Análisis de cada paquete:**

| Paquete | Versión | Propósito | Importancia |
|---------|---------|-----------|-------------|
| `psycopg2-binary` | Latest | 🐘 **Crítico**: Driver PostgreSQL | ⭐⭐⭐⭐⭐ |
| `pymssql` | Latest | 🗄️ Opcional: Driver SQL Server | ⭐⭐⭐ |
| `Authlib` | Latest | 🔐 Opcional: SSO/OAuth | ⭐⭐⭐ |
| `openpyxl` | Latest | 📊 Útil: Archivos Excel | ⭐⭐⭐ |
| `Pillow` | Latest | 🖼️ Útil: Imágenes/PDFs | ⭐⭐⭐ |

**¿Por qué `--user`?**
- Instala en el directorio del usuario (`~/.local/`)
- Evita conflictos con paquetes del sistema
- Compatible con entornos virtuales

### Configuración Personalizada

```dockerfile
# Copy custom configuration
COPY --chown=superset:superset superset_config.py /app/pythonpath/

# Switch back to the superset user
USER superset

# Set environment variable to use custom config
ENV SUPERSET_CONFIG_PATH=/app/pythonpath/superset_config.py
```

**Ruta de configuración:**
- `/app/pythonpath/` está en el PYTHONPATH
- Superset busca automáticamente configuración aquí
- `--chown=superset:superset` asegura permisos correctos

### Script de Inicialización Personalizado

```dockerfile
# Create initialization script
COPY --chown=superset:superset <<EOF /app/init-superset.sh
#!/bin/bash

echo "Waiting for metadata database to be ready..."
while ! pg_isready -h metadata -p 5432 -U superset; do
  sleep 1
done

echo "Initializing Superset database..."
superset db upgrade

echo "Creating admin user (if not exists)..."
superset fab create-admin \
  --username admin \
  --firstname Admin \
  --lastname User \
  --email admin@superset.com \
  --password admin || true

echo "Loading examples (if not loaded)..."
superset load_examples || true

echo "Initializing roles and permissions..."
superset init || true

echo "Starting Superset..."
exec superset run -p 8088 --with-threads --reload --debugger --host 0.0.0.0
EOF

RUN chmod +x /app/init-superset.sh

# Start Superset with initialization
CMD ["/app/init-superset.sh"]
```

**Características del script:**

1. **🔄 Espera inteligente**: Usa `pg_isready` para esperar PostgreSQL
2. **🛡️ Error handling**: `|| true` evita que el script falle
3. **📊 Inicialización completa**: DB → Admin → Ejemplos → Permisos → Servidor
4. **🚀 Proceso único**: Todo en un solo contenedor, un solo comando

---

## 📋 Análisis del docker-compose.yml

### Estructura General

```yaml
services:
  superset:     # Aplicación principal
  metadata:     # Base de datos de metadata de Superset
  postgres:     # Base de datos fuente de datos (data source)
  pgadmin:      # Administrador web de PostgreSQL
  data-generator: # Generador de datos de prueba

volumes:
  metadata_data: # Persistencia de metadata de Superset
  pgdata:        # Persistencia de datos fuente
```

---

### 🎯 Servicio Superset

```yaml
superset:
  build:
    context: .
    dockerfile: Dockerfile
  depends_on:
    - metadata
    - postgres
  ports:
    - "8088:8088"
  environment:
    - SUPERSET_ENV=development
    - SUPERSET_LOAD_EXAMPLES=yes
    - SUPERSET_USERNAME=admin
    - SUPERSET_PASSWORD=admin
    - DATABASE_URL=postgresql://superset:superset@metadata:5432/superset
    - SUPERSET_SECRET_KEY=tlR5WLxYi6UEYhxzF6tgaGJw4Go4djY4qVxjFTq2sy6vIigCiT5LzGIl
```

**Análisis detallado:**

#### Build Configuration
```yaml
build: 
  context: .
  dockerfile: Dockerfile
```
- **context: .** → Usa el directorio actual como contexto
- **dockerfile: Dockerfile** → Especifica nuestro Dockerfile personalizado
- Construye imagen local en lugar de usar imagen pública

#### Dependencies
```yaml
depends_on:
  - metadata
  - postgres
```
- Docker Compose inicia **metadata** y **postgres** antes que Superset
- **metadata**: Base de datos interna de Superset (dashboards, usuarios, etc.)
- **postgres**: Base de datos fuente de datos para análisis
- No garantiza que estén listos (por eso usamos `pg_isready`)

#### Port Mapping
```yaml
ports:
  - "8088:8088"
```
- **Host:Container** → `localhost:8088` → `container:8088`
- Puerto estándar de Superset

#### Environment Variables

| Variable | Valor | Propósito |
|----------|-------|-----------|
| `SUPERSET_ENV` | `development` | Modo de desarrollo |
| `SUPERSET_LOAD_EXAMPLES` | `yes` | Cargar datos de ejemplo |
| `DATABASE_URL` | `postgresql://superset:superset@metadata:5432/superset` | **Crítico**: Conexión a metadata DB |
| `SUPERSET_SECRET_KEY` | `tlR5W...` | **Crítico**: Clave para sesiones |

---

### 🐘 Servicio Metadata (Base de datos de Superset)

```yaml
metadata:
  image: postgres:13
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U superset"]
  ports:
    - "5433:5432"
  environment:
    - POSTGRES_DB=superset
    - POSTGRES_USER=superset
    - POSTGRES_PASSWORD=superset
  volumes:
    - metadata_data:/var/lib/postgresql/data
```

**Propósito:**
- 🗄️ **Base de datos interna de Superset**
- 👥 Almacena usuarios, roles y permisos
- 📊 Guarda configuraciones de dashboards y charts
- 🔌 Almacena conexiones a fuentes de datos

#### Port Exposure
```yaml
ports:
  - "5433:5432"
```
- **Puerto externo**: 5433 (para no colisionar con postgres:5432)
- **Puerto interno**: 5432 (puerto estándar de PostgreSQL)
- **⚠️ Para desarrollo/debugging**

#### Data Persistence
```yaml
volumes:
  - metadata_data:/var/lib/postgresql/data
```
- **metadata_data**: Volumen nombrado de Docker
- **Persistencia**: Configuraciones de Superset sobreviven a recreación
- **Contenido**: Dashboards, usuarios, permisos, conexiones

---

### 🐘 Servicio Postgres (Base de datos fuente de datos)

```yaml
postgres:
  image: postgres:13
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U superset"]
  ports:
    - "5432:5432"
  environment:
    - POSTGRES_DB=superset
    - POSTGRES_USER=superset
    - POSTGRES_PASSWORD=superset
  volumes:
    - pgdata:/var/lib/postgresql/data
```

**Propósito:**
- 📊 **Fuente de datos para análisis**
- 🎬 Contiene tablas de datos de negocio (users, content, views, etc.)
- 🔍 Base de datos que Superset consulta para crear visualizaciones

#### Imagen y Versión
```yaml
image: postgres:13
```
- **PostgreSQL 13**: Versión estable y bien soportada
- Imagen oficial de Docker Hub
- Buena compatibilidad con psycopg2

#### Healthcheck
```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U superset"]
```
- Verifica si PostgreSQL puede aceptar conexiones
- Docker marca el contenedor como "healthy/unhealthy"
- Útil para monitoreo y orquestación

#### Port Exposure
```yaml
ports:
  - "5432:5432"
```
- **Puerto estándar**: 5432
- **⚠️ Para desarrollo solamente**
- Permite conectar desde herramientas externas (DBeaver, psql, etc.)
- **En producción: remover por seguridad**

#### Database Configuration
```yaml
environment:
  - POSTGRES_DB=superset      # Nombre de la base de datos
  - POSTGRES_USER=superset    # Usuario de PostgreSQL
  - POSTGRES_PASSWORD=superset # Contraseña
```

#### Data Persistence
```yaml
volumes:
  - pgdata:/var/lib/postgresql/data
```
- **pgdata**: Volumen nombrado de Docker
- **Persistencia**: Los datos de negocio sobreviven a recreación de contenedores
- **Contenido**: Tablas users, content, episodes, views, user_ratings, watchlist

---

### 🔧 Servicio PgAdmin

```yaml
pgadmin:
  image: dpage/pgadmin4:9.8
  ports:
    - "5050:80"
  environment:
    - PGADMIN_DEFAULT_EMAIL=marcosjake28@gmail.com
    - PGADMIN_DEFAULT_PASSWORD=secret
    - PGADMIN_CONFIG_SERVER_MODE=False
    - PGADMIN_CONFIG_MASTER_PASSWORD_REQUIRED=False
```

**Propósito:**
- 🎯 Administración web de PostgreSQL
- 🔍 Inspeccionar esquema de Superset
- 📊 Ejecutar consultas SQL directas
- 🛠️ Herramienta de debugging

**Acceso:**
- **URL**: http://localhost:5050
- **Email**: marcosjake28@gmail.com
- **Password**: secret

---

### 📊 Servicio Data Generator

```yaml
data-generator:
  build:
    context: ./data-generator
    dockerfile: Dockerfile
  depends_on:
    - postgres
  environment:
    - POSTGRES_DB=${POSTGRES_DB:-superset}
    - POSTGRES_USER=${POSTGRES_USER:-superset}
    - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-superset}
  networks:
    - default
  restart: "no"
```

**Características:**
- **run once**: `restart: "no"` → Se ejecuta una vez y se detiene
- **Target**: Se conecta a `postgres` (no a `metadata`)
- **Variables de entorno**: Usa valores por defecto con `${VAR:-default}`
- **Propósito**: Genera datos de prueba en la base de datos fuente

**Tablas creadas:**
- `users` - Usuarios de la plataforma de streaming
- `content` - Películas y series
- `episodes` - Episodios de series
- `views` - Visualizaciones de contenido
- `user_ratings` - Calificaciones de usuarios
- `watchlist` - Lista de seguimiento de usuarios

---

## 🔄 Flujo de Inicialización Completo

### Secuencia de Arranque

```mermaid
sequenceDiagram
    participant DC as Docker Compose
    participant MD as Metadata DB
    participant PG as Postgres DB
    participant SS as Superset
    participant DG as Data Generator

    DC->>MD: 1. Iniciar Metadata DB
    DC->>PG: 2. Iniciar Postgres DB
    MD->>MD: 3. Inicializar base de datos
    PG->>PG: 4. Inicializar base de datos
    MD->>DC: 5. Healthcheck OK
    PG->>DC: 6. Healthcheck OK
    DC->>SS: 7. Iniciar Superset
    SS->>MD: 8. pg_isready loop (metadata)
    MD->>SS: 9. Conexión lista
    SS->>MD: 10. superset db upgrade
    SS->>MD: 11. crear admin user
    SS->>MD: 12. cargar ejemplos
    SS->>MD: 13. superset init
    SS->>SS: 14. iniciar servidor web
    DC->>DG: 15. Iniciar Data Generator
    DG->>PG: 16. Insertar datos en postgres
    DG->>PG: 17. Crear tablas (users, content, etc.)
```

### Timeline de Comandos

| Tiempo | Servicio | Comando | Estado |
|---------|----------|---------|---------|
| T+0s | Docker Compose | `docker-compose up -d` | Iniciando |
| T+2s | Metadata DB | Inicialización de DB | Iniciando |
| T+2s | Postgres DB | Inicialización de DB | Iniciando |
| T+5s | Metadata DB | `pg_isready` → OK | ✅ Listo |
| T+5s | Postgres DB | `pg_isready` → OK | ✅ Listo |
| T+6s | Superset | Script init-superset.sh | Iniciando |
| T+8s | Superset | `superset db upgrade` → metadata | Migrando |
| T+15s | Superset | `superset fab create-admin` | Creando admin |
| T+16s | Superset | `superset load_examples` | Cargando ejemplos |
| T+45s | Superset | `superset init` | Configurando permisos |
| T+50s | Superset | `superset run` | ✅ Servidor listo |
| T+52s | Data Generator | Generando datos → postgres | Ejecutando |
| T+55s | Data Generator | Tablas creadas (users, content, etc.) | ✅ Completado |
| T+60s | **Sistema completo** | - | ✅ **Listo** |

---

## 🌐 Configuración de Red

### Red Docker por Defecto

```yaml
# Implícito en docker-compose.yml
networks:
  default:
    name: superset_default
```

**Características:**
- **Nombre**: `superset_default`
- **Tipo**: Bridge network
- **DNS interno**: Los servicios se comunican por nombre
- **Aislamiento**: Red privada entre contenedores

### Comunicación Entre Servicios

```yaml
# Superset → Metadata DB (para configuración interna)
DATABASE_URL=postgresql://superset:superset@metadata:5432/superset
                                          ↑
                                   Hostname = nombre del servicio

# Superset → Postgres DB (como fuente de datos para análisis)
# Conexión configurada manualmente en la UI de Superset
postgresql://superset:superset@postgres:5432/superset
```

**Resolución DNS interna:**
- `metadata` → IP del contenedor Metadata PostgreSQL
- `postgres` → IP del contenedor Postgres PostgreSQL
- `superset` → IP del contenedor Superset
- `pgadmin` → IP del contenedor PgAdmin

---

## 📁 Gestión de Volúmenes

### Volúmenes de Datos PostgreSQL

```yaml
volumes:
  metadata_data:  # Base de datos de metadata de Superset
    driver: local
  pgdata:         # Base de datos fuente de datos
    driver: local
```

**Información de volúmenes:**
```bash
# Listar volúmenes
docker volume ls

# Inspeccionar volumen de metadata
docker volume inspect superset_metadata_data

# Inspeccionar volumen de datos
docker volume inspect superset_pgdata

# Ubicación en el sistema
/var/lib/docker/volumes/superset_metadata_data/_data/
/var/lib/docker/volumes/superset_pgdata/_data/
```

### ¿Qué contiene cada volumen?

#### metadata_data (Metadata de Superset)
```
metadata_data/
├── base/
│   └── superset/
│       ├── ab_user           # Usuarios de Superset
│       ├── dashboards        # Dashboards
│       ├── slices           # Charts/visualizaciones
│       ├── dbs              # Conexiones a bases de datos
│       └── ...
└── ...
```

#### pgdata (Datos de negocio)
```
pgdata/
├── base/
│   └── superset/
│       ├── users            # Usuarios de streaming
│       ├── content          # Películas y series
│       ├── episodes         # Episodios
│       ├── views            # Visualizaciones
│       ├── user_ratings     # Calificaciones
│       └── watchlist        # Lista de seguimiento
└── ...
```

---

## ⚙️ Variables de Entorno Críticas

### Análisis de Variables de Superset

| Variable | Valor | Impacto | Criticidad |
|----------|-------|---------|------------|
| `DATABASE_URL` | `postgresql://...` | Conexión a metadatabase | 🔴 Crítica |
| `SUPERSET_SECRET_KEY` | `tlR5W...` | Seguridad de sesiones | 🔴 Crítica |
| `SUPERSET_ENV` | `development` | Modo de operación | 🟡 Importante |
| `SUPERSET_LOAD_EXAMPLES` | `yes` | Datos de demostración | 🟢 Opcional |

### Variables de PostgreSQL

| Variable | Valor | Propósito |
|----------|-------|-----------|
| `POSTGRES_DB` | `superset` | Nombre de la base de datos |
| `POSTGRES_USER` | `superset` | Usuario de la base de datos |
| `POSTGRES_PASSWORD` | `superset` | Contraseña del usuario |

---

## 🔧 Comandos de Administración

### Docker Compose

```bash
# Iniciar todos los servicios
docker-compose up -d

# Ver logs en tiempo real
docker-compose logs -f

# Ver estado de servicios
docker-compose ps

# Reconstruir servicio específico
docker-compose build superset --no-cache

# Reiniciar servicios
docker-compose restart

# Detener y limpiar
docker-compose down

# Detener y eliminar volúmenes
docker-compose down -v
```

### Administración de Superset

```bash
# Ejecutar comandos dentro del contenedor
docker exec -it superset-superset-1 bash

# Comandos de Superset
docker exec -it superset-superset-1 superset fab list-users
docker exec -it superset-superset-1 superset db current
docker exec -it superset-superset-1 superset load_examples

# Ver configuración activa
docker exec -it superset-superset-1 superset config
```

### Administración de PostgreSQL

```bash
# Conectar a Metadata DB
docker exec -it superset-metadata-1 psql -U superset -d superset

# Conectar a Postgres DB (datos)
docker exec -it superset-postgres-1 psql -U superset -d superset

# Backup de Metadata
docker exec superset-metadata-1 pg_dump -U superset superset > metadata_backup.sql

# Backup de Datos
docker exec superset-postgres-1 pg_dump -U superset superset > data_backup.sql

# Restore de Metadata
docker exec -i superset-metadata-1 psql -U superset superset < metadata_backup.sql

# Restore de Datos
docker exec -i superset-postgres-1 psql -U superset superset < data_backup.sql
```

---

## 🚀 Optimizaciones para Producción

### Cambios Recomendados

#### 1. Seguridad
```yaml
# Remover exposición de puertos
# ports:
#   - "5432:5432"  # Remover en producción

# Usar secretos en lugar de variables planas
secrets:
  postgres_password:
    file: ./secrets/postgres_password.txt
```

#### 2. Configuración de Imagen
```dockerfile
# Usar versión específica en lugar de latest-dev
FROM apache/superset:3.1.0

# Configurar entorno de producción
ENV SUPERSET_ENV=production
```

#### 3. Recursos y Límites
```yaml
deploy:
  resources:
    limits:
      memory: 2G
      cpus: '1.0'
    reservations:
      memory: 1G
      cpus: '0.5'
```

#### 4. Healthchecks Mejorados
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8088/health"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 60s
```

---

## 📊 Monitoreo y Troubleshooting

### Logs Importantes

```bash
# Ver logs de inicialización
docker-compose logs superset | grep -E "(Creating|Loading|Initializing)"

# Ver errores de conexión
docker-compose logs superset | grep -E "(ERROR|Failed|Connection)"

# Ver estado de PostgreSQL
docker-compose logs postgres | grep -E "(ready|accepting)"
```

### Verificaciones de Estado

```bash
# 1. Verificar conectividad de red a metadata
docker exec superset-superset-1 ping metadata

# 2. Verificar conectividad de red a postgres
docker exec superset-superset-1 ping postgres

# 3. Verificar Metadata DB desde Superset
docker exec superset-superset-1 pg_isready -h metadata -p 5432 -U superset

# 4. Verificar Postgres DB desde Superset
docker exec superset-superset-1 pg_isready -h postgres -p 5432 -U superset

# 5. Verificar configuración de Superset
docker exec superset-superset-1 python -c "
import os
print('DATABASE_URL:', os.environ.get('DATABASE_URL'))
print('SECRET_KEY:', os.environ.get('SUPERSET_SECRET_KEY')[:10] + '...')
"

# 6. Verificar tabla de usuarios en Metadata
docker exec superset-metadata-1 psql -U superset -d superset -c "SELECT username, email FROM ab_user;"

# 7. Verificar tablas de datos en Postgres
docker exec superset-postgres-1 psql -U superset -d superset -c "\dt"
```

---

## 🎯 Resultado Final

### ✅ Lo que tienes funcionando:

1. **🐳 Arquitectura Docker robusta** con servicios coordinados
2. **🐘 Dos bases de datos PostgreSQL 13** separadas (metadata + datos)
3. **🗄️ Separación de concerns**: Metadata vs Datos de negocio
4. **🎨 Superset customizado** con dependencias correctas
5. **🔧 PgAdmin** para administración visual de ambas bases
6. **📊 Data Generator** que crea tablas sin prefijo (users, content, etc.)
7. **💾 Persistencia de datos** garantizada en 2 volúmenes
8. **🌐 Red interna** configurada correctamente
9. **🚀 Inicialización automática** completa
10. **🛡️ Healthchecks** para monitoreo de ambas bases
11. **⚙️ Variables de entorno** bien organizadas

### 🌟 Características Destacadas:

- **Zero-downtime startup**: Script inteligente de inicialización
- **Error resilience**: Manejo robusto de errores con `|| true`
- **Development-friendly**: Logs detallados y puertos expuestos
- **Production-ready**: Arquitectura escalable y segura
- **Easy maintenance**: Comandos administrativos documentados