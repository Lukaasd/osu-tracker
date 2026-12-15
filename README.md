# osu! Tracker

**Versión 0.1.0**

Aplicación de seguimiento de jugadores de osu!standard. Consulta perfiles y mejores jugadas mediante la API oficial de osu!, conserva capturas en PostgreSQL y permite consultar los resultados desde una interfaz de Streamlit.

Esta primera versión reúne la consulta de perfiles, las capturas diarias, el seguimiento de jugadores y la interfaz web. El proyecto integra extracción de datos, almacenamiento de respuestas originales, cargas idempotentes, vistas SQL y ejecución programada con Apache Airflow.

## Funcionalidades

- Buscar jugadores por ID e importar sus datos cuando se consultan por primera vez.
- Consultar avatar, país, PP, ranking global y precisión.
- Visualizar el historial de ranking que devuelve osu! y la fecha de su última captura.
- Consultar hasta 20 mejores jugadas por fecha de captura, con mapa, dificultad, mods, precisión y PP.
- Actualizar un perfil manualmente.
- Agregar o quitar jugadores del seguimiento y acceder a la lista de seguidos.
- Actualizar diariamente los jugadores seguidos mediante un DAG de Airflow.

El modo utilizado en las consultas y cargas es osu!standard.

## Interfaz

### Búsqueda de jugadores

![Pantalla de búsqueda de jugadores por ID](docs/screenshots/busqueda.png)

### Perfil del jugador

![Perfil con estadísticas, evolución del ranking y mejores jugadas](docs/screenshots/perfil.png)

### Jugadores seguidos

![Lista de jugadores seguidos con estadísticas y fecha de última captura](docs/screenshots/seguimiento.png)

## Arquitectura

El flujo de actualización es el siguiente.

1. Python obtiene un token OAuth con el flujo client credentials y el alcance public.
2. Consulta el perfil y las mejores jugadas del jugador.
3. Guarda cada respuesta original en archivos JSON.
4. Inserta o actualiza jugadores, estadísticas, mapas y puntuaciones en PostgreSQL.
5. Streamlit consulta la base y los perfiles originales para presentar los resultados.

Airflow ejecuta ese mismo proceso para los jugadores con seguimiento activo. Streamlit permite solicitar actualizaciones adicionales.

Docker Compose administra PostgreSQL del tracker y los servicios de Airflow. Airflow utiliza otra base PostgreSQL para sus metadatos. Streamlit se ejecuta en el entorno virtual local y se conecta al puerto publicado por PostgreSQL.

## Tecnologías

| Componente | Herramienta |
|---|---|
| Extracción y carga | Python, Requests y Psycopg |
| Base de datos | PostgreSQL 17 |
| Orquestación | Apache Airflow 3.4.0 |
| Interfaz | Streamlit y Altair |
| Entorno de servicios | Docker Compose |
| Control de versiones | Git |

## Requisitos

- Python 3.12 o posterior. La interfaz se verificó en el entorno de desarrollo con Python 3.14.
- Docker Desktop con contenedores Linux y Docker Compose.
- Git, opcional para clonar el repositorio y obtener actualizaciones.
- Una cuenta de osu! y una aplicación OAuth.
- Acceso a Internet para consultar osu!, descargar imágenes de Docker e instalar dependencias.

Los comandos siguientes están escritos para PowerShell en Windows y se ejecutan desde la raíz del proyecto.

## Instalación

### 1. Obtener el código y preparar Python

Cloná este repositorio desde GitHub y abrí su carpeta en una terminal. Luego ejecutá lo siguiente.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-web.txt
```

Si PowerShell bloquea la activación, podés ejecutar directamente el intérprete del entorno, por ejemplo con .\.venv\Scripts\python.exe -m pip install -r requirements-web.txt.

### 2. Configurar las credenciales

Creá una aplicación OAuth desde la sección correspondiente de la [configuración de osu!](https://osu.ppy.sh/home/account/edit). El tracker usa su Client ID y Client Secret para consultar datos públicos.

Copiá la plantilla del proyecto.

```powershell
Copy-Item .env.example .env
```

Completá las variables en el archivo .env.

| Variable | Uso |
|---|---|
| OSU_CLIENT_ID | Identificador de la aplicación OAuth |
| OSU_CLIENT_SECRET | Secreto de la aplicación OAuth |
| POSTGRES_HOST | 127.0.0.1 para ejecutar Python y Streamlit desde Windows |
| POSTGRES_PORT | Puerto local de PostgreSQL, por defecto 5433 |
| POSTGRES_DB | Nombre de la base del tracker |
| POSTGRES_USER | Usuario de PostgreSQL |
| POSTGRES_PASSWORD | Contraseña elegida para ese usuario |
| AIRFLOW_LOCAL_KEY | Clave aleatoria compartida por los servicios de Airflow |

Para generar AIRFLOW_LOCAL_KEY podés usar este comando y copiar su salida al archivo .env.

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Compose configura internamente POSTGRES_HOST=postgres y POSTGRES_PORT=5432 para el tracker en Docker y el scheduler. Las aplicaciones ejecutadas desde Windows utilizan los valores del archivo .env.

Las credenciales reales, respuestas descargadas y registros de ejecución están excluidos de Git.

### 3. Iniciar los servicios

Abrí Docker Desktop y esperá a que esté listo.

```powershell
docker compose config -q
docker compose up -d --build
docker compose ps -a
```

En una instalación nueva se crean los volúmenes y se ejecutan los archivos de sql/ por orden numérico. PostgreSQL ejecuta esa inicialización cuando su directorio de datos está vacío. Una base existente conserva su esquema y requiere aplicar por separado las migraciones que le falten.

Los volúmenes se llaman osu_tracker_postgres_data y airflow_airflow_db_data. El primero conserva los datos del tracker y el segundo los metadatos de Airflow.

El scheduler espera a que PostgreSQL y el servidor de Airflow estén disponibles. airflow-init puede terminar con Exited (0), ya que su trabajo consiste en aplicar las migraciones internas de Airflow.

### 4. Abrir Airflow

Accedé a [http://localhost:8081](http://localhost:8081). El usuario configurado es admin.

Airflow genera la contraseña y la guarda en airflow/logs/admin-passwords.json. Consultá ese archivo localmente para identificar la contraseña asociada a admin.

Buscá el DAG osu_tracker y activalo para habilitar la programación. También podés dispararlo manualmente desde la interfaz.

### 5. Abrir la aplicación

Con el entorno virtual activado, iniciá Streamlit.

```powershell
python -m streamlit run streamlit_app.py
```

Accedé a [http://localhost:8501](http://localhost:8501). Buscá un ID de osu!, por ejemplo 10135345. La primera consulta descarga el perfil y sus mejores jugadas. Las búsquedas posteriores utilizan los datos guardados y el botón Actualizar perfil solicita una captura nueva.

Para incorporar al jugador a la ejecución diaria, usá Agregar al seguimiento. Al dejar de seguirlo se conserva su historial.

## Uso diario

Desde la raíz del proyecto, iniciá los servicios con Docker Desktop abierto.

```powershell
docker compose up -d
python -m streamlit run streamlit_app.py
```

El DAG está programado para las 12:00 UTC, equivalentes a las 09:00 de Argentina. Tiene catchup=False, por lo que las fechas omitidas no se reconstruyen automáticamente. La captura consulta el estado disponible al momento de ejecutarse.

La computadora, Docker y los servicios de Airflow deben estar encendidos para que se realice la actualización programada. Streamlit puede estar cerrado durante esa ejecución.

## Ejecución desde la terminal

Para importar o actualizar un jugador desde Python local, con PostgreSQL iniciado, usá su ID.

```powershell
python osu_client.py --user-id 10135345
```

Para procesar todos los jugadores seguidos desde Python local, ejecutá lo siguiente.

```powershell
python run_tracked.py
```

También existe un servicio manual de Docker para ejecutar esa carga.

```powershell
docker compose --profile manual run --rm --build tracker
```

Cuando se modifica el código que utiliza Airflow, reconstruí la imagen del scheduler.

```powershell
docker compose up -d --build scheduler
```

## Modelo de datos

| Tabla | Contenido |
|---|---|
| players | Identidad, avatar y estado de seguimiento |
| player_daily_stats | Estadísticas del jugador por día UTC |
| beatmaps | Información de cada dificultad y su canción |
| scores | Puntuaciones identificadas por score_id, con mods y estadísticas de aciertos |
| player_top_scores_daily | Orden y PP observados en las mejores jugadas de cada captura diaria |

Las claves y operaciones de actualización permiten repetir la carga del mismo día sin acumular posiciones duplicadas. Una captura más reciente reemplaza el estado diario correspondiente.

Cada día con mejores jugadas incorpora hasta 20 posiciones por jugador, aunque las jugadas coincidan con las del día anterior. Las respuestas originales se conservan por ejecución en data/raw/users/ y data/raw/scores/.

Las cuatro vistas SQL ofrecen las últimas estadísticas, su historial, el último top y el historial de tops. Los scripts numerados de sql/ permiten reconstruir ese esquema.

El gráfico de ranking utiliza rank_history del último perfil JSON descargado. El eje horizontal representa días respecto del último dato de esa serie. La fecha mostrada indica cuándo se capturó la respuesta. El histórico diario de PostgreSQL comienza cuando el tracker empieza a consultar al jugador.

## Estructura del repositorio

| Ruta | Responsabilidad |
|---|---|
| streamlit_app.py | Búsqueda, perfiles, seguimiento y visualizaciones |
| osu_client.py | OAuth, consultas a osu!, archivos originales y carga de un jugador |
| database.py | Conexión, consultas y operaciones de escritura |
| load_scores.py | Carga de mapas, puntuaciones y top diario desde un JSON |
| run_tracked.py | Procesamiento de jugadores con seguimiento activo |
| compose.yaml | Servicios y volúmenes de Docker |
| dockerfile | Imagen para ejecutar el tracker manualmente |
| airflow/dockerfile | Imagen del scheduler con las dependencias del tracker |
| airflow/dags/osu_tracker.py | Programación del proceso diario |
| sql/ | Creación de tablas, modificaciones de esquema y vistas |
| .streamlit/config.toml | Tema visual de la aplicación |
| requirements.txt | Dependencias del proceso de extracción y carga |
| requirements-web.txt | Dependencias adicionales de la interfaz |

## Diagnóstico

Para consultar el estado y los registros de los servicios, ejecutá lo siguiente.

```powershell
docker compose ps -a
docker compose logs --tail 80 api-server scheduler dag-processor postgres
```

Si el puerto 8081 está ocupado, identificá el contenedor que lo publica.

```powershell
docker ps --filter "publish=8081" --format "table {{.Names}}\t{{.Ports}}"
```

Podés cambiar el puerto local en compose.yaml, por ejemplo a 8082:8080, y volver a ejecutar docker compose up -d. El puerto interno del servidor de Airflow continúa siendo 8080.

Si el DAG informa permisos insuficientes al escribir un JSON, comprobá los permisos de data/ y de los directorios creados por ejecuciones anteriores. El usuario airflow del scheduler necesita escribir en esa carpeta compartida.

Si cambian POSTGRES_USER, POSTGRES_DB o POSTGRES_PASSWORD después de inicializar el volumen, PostgreSQL conserva los usuarios y credenciales almacenados en él. Actualizá la configuración de forma coherente con la base existente.

Para detener los servicios, usá docker compose stop. Los datos permanecen en los volúmenes y los archivos originales permanecen en data/.

## Alcance de los datos

La aplicación consulta datos públicos mediante la API oficial y conserva el estado observado en cada extracción. Una actualización manual vuelve a consultar osu!, mientras que el DAG actualiza los perfiles una vez al día.

La carga del perfil y la de sus mejores jugadas usan transacciones separadas. Una interrupción puede dejar el perfil actualizado y las jugadas pendientes. Se puede repetir la ejecución para completar la carga.

Esta configuración está orientada al uso local. La selección de jugadores seguidos es compartida por quienes acceden a la misma instancia de la aplicación.

Referencia de la fuente de datos en la [documentación de la API de osu!](https://osu.ppy.sh/docs/index.html).
