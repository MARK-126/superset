# Configuración de Base de Datos para Superset

## 📋 Resumen General

Este documento explica todo el proceso de configuración de la base de datos para tu instalación personalizada de Apache Superset usando Docker Compose.

---

## 🏗️ Arquitectura de Base de Datos

### Configuración Inicial
- **Base de datos**: PostgreSQL 13
- **Usuario**: `superset`
- **Password**: `superset`
- **Nombre de DB**: `superset`
- **Puerto**: 5432 (expuesto para debugging)

### Estructura del docker-compose.yml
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

---

## 🔧 Problemas Encontrados y Soluciones

### 1. Error de Script de Inicio
**Problema:**
```
exec: "/app/docker/entrypoints/run-server.sh": no such file or directory
```

**Solución:**
- Cambiamos el `CMD` en el Dockerfile de un script inexistente a comandos directos de Superset
- **Antes:** `CMD ["/app/docker/entrypoints/run-server.sh"]`
- **Después:** `CMD ["superset", "run", "-p", "8088", "--with-threads", "--reload", "--debugger", "--host", "0.0.0.0"]`

### 2. Error de SECRET_KEY
**Problema:**
```
Refusing to start due to insecure SECRET_KEY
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
✅ **PostgreSQL 13** funcionando como base de datos principal  
✅ **Base de datos `superset`** completamente inicializada  
✅ **Usuario admin** creado con credenciales admin/admin  
✅ **Roles y permisos** configurados correctamente  
✅ **Esquema completo** con todas las tablas necesarias  
✅ **Persistencia de datos** garantizada  
✅ **Healthcheck** funcionando para coordinación de servicios  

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