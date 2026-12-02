# Validación del servicio de transcripción

## 1. Configuración de las pruebas

Las pruebas se realizaron dentro de Docker, con el modelo descargado localmente y la configuración de transcripción orientada a CPU:

| Parámetro | Valor |
|---|---|
| Backend | Faster Whisper / CTranslate2 |
| Modelo | `small` (multilingüe) |
| Dispositivo | `cpu` |
| Tipo de cálculo | `int8` |
| Idioma | `es` |
| Duración de bloques | 60 segundos |
| Solapamiento | 2 segundos |
| Beam size | 5 |
| Red del servicio | `none` (sin acceso a Internet) |

## 2. Pruebas automatizadas

Se ejecutaron las pruebas con pytest en un contenedor temporal, sin necesidad de descargar ni cargar el modelo Whisper.

**Resultado: 31 pruebas superadas, 0 fallidas.**

Las pruebas cubren la extracción de bloques y su solapamiento, la generación de subtítulos, la corrección de timestamps globales, la protección de archivos ante errores, el control de sobrescritura y la validación de argumentos de la CLI.

## 3. Pruebas de integración y rendimiento

Se realizaron tres transcripciones con distintas duraciones, utilizando archivos MP3 y MP4. Los archivos de prueba de mayor duración se prepararon mediante la repetición de un audio corto, según el procedimiento de validación. El consumo de memoria corresponde al máximo observado mediante el muestreo de `docker stats`, no necesariamente al pico absoluto del proceso.

| Prueba | Formato | Duración (s) | Ejecución (s) | Memoria máxima observada (MiB) | Segmentos | RTF |
|---|---|---:|---:|---:|---:|---:|
| Corta | MP3 | 30 | 6.06 | 738.5 | 4 | 0.2020 |
| Mediana | MP4 | 300 | 43.65 | 875.3 | 48 | 0.1455 |
| Larga | MP3 | 7200 | 1028.74 | 1313.0 | 1010 | 0.1429 |

El factor de tiempo real (RTF) se calcula dividiendo el tiempo de ejecución entre la duración del archivo multimedia. Un RTF inferior a 1 indica que la transcripción se completa en menos tiempo que la duración original del audio.

### Consumo de memoria

![Memoria máxima observada en las tres pruebas](assets/memory-usage.png)

Al pasar de 30 segundos a 2 horas, la duración se multiplica por **240**, mientras que la memoria máxima observada pasa de 738.5 a 1313 MiB: aproximadamente **1.78 veces** el valor inicial (un incremento del 77.8 %).

El aumento de memoria es mucho menor que el aumento de duración. Estos resultados respaldan el procesamiento incremental mediante FFmpeg, bloques de audio y generadores de Python. La memoria no es estrictamente constante: los buffers de audio, la inferencia y la gestión de memoria del proceso pueden influir en las mediciones. Las tres pruebas no permiten descartar por sí solas un crecimiento adicional en ejecuciones más largas.

### Velocidad de transcripción

![Factor de tiempo real en las tres pruebas](assets/real-time-factor.png)

Todas las pruebas presentan un RTF inferior a 1. El archivo de dos horas se transcribió en **17 minutos y 8.74 segundos**, aproximadamente siete veces más rápido que el tiempo real. La reducción del RTF en archivos largos es compatible con la amortización del coste inicial de cargar el modelo.

## 4. Validación funcional

| Verificación | Resultado |
|---|---|
| Pruebas automatizadas | 31 superadas |
| Transcripción de MP3 y MP4 | Correcta |
| Generación de segmentos no vacíos | Se registraron 4, 48 y 1010 segmentos |
| Procesamiento de archivos de larga duración | Correcto: 2 horas |
| Consumo de memoria no proporcional a la duración | Respaldado por las mediciones |
| Formato de timestamps, ruta de salida y sobrescritura | Cubiertos por las pruebas automatizadas |
| Ejecución offline y persistencia del modelo | Validadas durante la fase de Dockerización |

## 5. Conclusiones

Los resultados respaldan la elección de Faster Whisper con el modelo `small` y cuantización INT8 como una configuración razonable para transcribir archivos multimedia localmente en CPU. El servicio procesó un archivo de dos horas con un máximo observado de aproximadamente 1.28 GiB de memoria y un tiempo de ejecución de unos 17 minutos.

La extracción incremental mediante FFmpeg evita cargar el audio completo en memoria. El pipeline procesa bloques de duración limitada, reutiliza una instancia del modelo por ejecución, corrige los timestamps y escribe los subtítulos progresivamente en disco.

Las mediciones corresponden al equipo y a los archivos utilizados en estas pruebas. No se realizó una comparación directa con otros modelos, backends o GPU, ni una evaluación formal de precisión lingüística (WER). Los resultados de rendimiento no deben interpretarse como una garantía para cualquier equipo o archivo.
