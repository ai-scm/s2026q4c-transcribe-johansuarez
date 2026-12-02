# Servicio local de transcripción con Whisper y Docker

Herramienta de línea de comandos para transcribir archivos de audio y video de forma local utilizando Whisper. El proyecto permite generar subtítulos con timestamps sin enviar los archivos a APIs ni servicios externos de transcripción.

La aplicación se ejecuta completamente dentro de Docker, por lo que no es necesario instalar Python, Whisper, FFmpeg ni sus dependencias en la máquina del usuario.

## Características

- Soporte para archivos `.mp3` y `.mp4`.
- Generación de subtítulos `.sub` en formato SubViewer (UTF-8), conservando el nombre y directorio del archivo original.
- Transcripción en español por defecto, con idioma configurable.
- Procesamiento incremental de audio para controlar el consumo de memoria.
- Confirmación antes de sobrescribir archivos y opción de sobrescritura forzada.
- Persistencia de los modelos de Whisper y ejecución de la transcripción sin conexión a Internet.

## Tecnologías y arquitectura

Se utiliza **Faster Whisper**, una implementación de Whisper basada en CTranslate2, con el modelo multilingüe `small` y cuantización `int8` en CPU. Esta configuración busca equilibrar la calidad de transcripción en español, la velocidad y el consumo de recursos, sin requerir una GPU dedicada.

FFmpeg decodifica el audio progresivamente a 16 kHz y lo entrega a Python mediante un pipe. El audio se procesa en bloques de 60 segundos, con 2 segundos de solapamiento a cada lado cuando están disponibles, para reducir los cortes de palabras entre bloques. Los timestamps se ajustan a la posición del audio original y los subtítulos se escriben de forma incremental en un archivo temporal, que se publica al finalizar correctamente.

```mermaid
flowchart LR
    A[MP3 / MP4] --> B[FFmpeg]
    B --> C[Bloques de audio]
    C --> D[Faster Whisper]
    D --> E[Timestamps globales]
    E --> F[Subtítulos .sub]
```

Python 3.11 y uv gestionan la ejecución y las dependencias, mientras que Docker Compose define el contenedor, el montaje de archivos multimedia y el volumen persistente de modelos.

## Instalación

### 1. Clonar el repositorio

```bash
git https://github.com/ai-scm/s2026q4c-transcribe-johansuarez.git
cd s2026q4c-transcribe-johansuarez
```

### 2. Preparar la configuración

Crear el archivo `.env` a partir de la plantilla incluida en el repositorio.

En Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

En Linux o macOS:

```bash
cp .env.example .env
```

### 3. Crear el volumen y construir la imagen

```bash
docker volume create whisper-models
docker compose build
```

### 4. Descargar el modelo Whisper

Ejecutar el siguiente comando una vez para preparar el modelo configurado en `.env`:

```bash
docker run --rm --env-file .env -e HF_HUB_OFFLINE=0 -v whisper-models:/models local-transcriber:0.1.0 python -c "import os; from faster_whisper import download_model; print(download_model(os.getenv('WHISPER_MODEL', 'small'), cache_dir='/models'))"
```

El modelo queda almacenado en el volumen `whisper-models` y puede reutilizarse aunque se elimine o reconstruya el contenedor. Este paso descarga únicamente los pesos del modelo, sin acceder a los archivos multimedia.

### 5. Iniciar el contenedor

```bash
docker compose up -d
docker compose ps
```

El servicio `transcriber` se inicia con la red deshabilitada (`network_mode: none`) y el volumen de modelos en modo de solo lectura.

## Uso

Colocar los archivos que se desean transcribir en la carpeta `media/` del repositorio. Docker monta esta carpeta en `/media` dentro del contenedor.

```bash
docker exec transcriber transcribir /media/reunion.mp4
```

Al finalizar, el archivo `reunion.sub` estará disponible directamente en la carpeta `media/` de la máquina local.

Ejemplo de resultado:

```text
00:00:00.50,00:00:03.24
Hola, buenos días a todos.

00:00:03.24,00:00:06.80
Bienvenidos a nuestra reunión.
```

### Comandos adicionales

```bash
# Transcribir un MP3
docker exec transcriber transcribir /media/audio.mp3

# Solicitar confirmación si ya existen los subtítulos
docker exec -it transcriber transcribir /media/reunion.mp4

# Sobrescribir sin confirmación
docker exec transcriber transcribir /media/reunion.mp4 --force

# Cambiar el idioma de transcripción
docker exec transcriber transcribir /media/audio.mp3 --language en

# Consultar todos los argumentos disponibles
docker exec transcriber transcribir --help
```

Para detener el servicio, sin eliminar los modelos ni los archivos multimedia:

```bash
docker compose down
```

## Configuración

Los valores predeterminados se encuentran en `.env.example` y pueden modificarse en `.env` o mediante los argumentos disponibles en la CLI.

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `WHISPER_MODEL` | `small` | Modelo de Whisper. |
| `WHISPER_DEVICE` | `cpu` | Dispositivo de procesamiento. |
| `WHISPER_COMPUTE_TYPE` | `int8` | Tipo de cálculo. |
| `WHISPER_LANGUAGE` | `es` | Idioma de transcripción. |
| `WHISPER_BEAM_SIZE` | `5` | Tamaño del beam search. |
| `AUDIO_CHUNK_SECONDS` | `60` | Duración de cada bloque principal. |
| `AUDIO_OVERLAP_SECONDS` | `2` | Solapamiento a cada lado del bloque. |

Después de modificar `.env`, recrear el contenedor:

```bash
docker compose up -d --force-recreate
```

Si se selecciona otro modelo, es necesario descargarlo previamente siguiendo el paso 4. La imagen actual está preparada y validada para CPU.

## Pruebas y resultados

| Formato | Duración | Tiempo de ejecución | Memoria máxima observada | Segmentos |
|---|---:|---:|---:|---:|
| MP3 | 30 s | 6,06 s | 738,5 MiB | 4 |
| MP4 | 5 min | 43,65 s | 875,3 MiB | 48 |
| MP3 | 2 h | 17 min 8,74 s | 1313 MiB | 1010 |

El archivo de dos horas se procesó aproximadamente siete veces más rápido que el tiempo real. Aunque la duración aumentó 240 veces respecto al archivo corto, la memoria máxima observada solo aumentó 1,78 veces. Estos resultados respaldan el procesamiento incremental, sin implicar que la memoria sea completamente constante.

Las mediciones corresponden al equipo de pruebas y pueden variar según el hardware y el contenido del audio. Los archivos de mayor duración se generaron repitiendo el audio de prueba.

Para más información sobre las pruebas, las mediciones y sus gráficas, consultar [la documentación de validación](docs/validation.md).

## Estructura del proyecto

```text
├── src/transcriber/      # Código fuente de la aplicación
├── tests/                # Pruebas y validador de subtítulos
├── docs/                 # Documentación de validación y gráficas
├── media/                # Archivos multimedia locales
├── Dockerfile            # Construcción de la imagen
├── compose.yaml          # Configuración del servicio
├── .env.example          # Plantilla de configuración
├── pyproject.toml        # Configuración y dependencias de Python
└── uv.lock               # Versiones bloqueadas de dependencias
```
