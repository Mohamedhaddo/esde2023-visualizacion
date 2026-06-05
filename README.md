# Salud y desigualdad en España · ESdE-2023

**Visualización interactiva:** https://public.flourish.studio/story/3698311/

Proyecto final de la asignatura de Visualización de Datos del Máster en Ciencia de Datos de la Universitat Oberta de Catalunya (UOC), curso 2025-2026.

---

## Qué es este proyecto



El proyecto responde a seis preguntas de investigación organizadas en tres ejes:

- **Género:** ¿tienen las mujeres peor salud mental que los hombres en todos los grupos sociales? ¿Cuál es el coste del cuidado no remunerado en su salud?
- **Clase social:** ¿existe un gradiente socioeconómico claro en la salud percibida y el acceso a la atención sanitaria?
- **Territorio:** ¿qué comunidades autónomas concentran mayor vulnerabilidad en salud y se explica por su contexto económico?

La visualización está estructurada como una narrativa en tres actos y publicada en Flourish Story.

---

## Estructura del repositorio

```
Proyecto final VIZ/
│
├── pipeline_esde2023.py       # Script principal de procesamiento de datos
│
├── data/                      # CSV procesados listos para la visualización
│   ├── 01_ccaa_ivs.csv        # Índice de Vulnerabilidad en Salud por CCAA + indicadores INE
│   ├── 02_genero_global.csv   # Indicadores de salud mental por sexo
│   ├── 03_genero_x_clase.csv  # Indicadores por sexo × clase social
│   ├── 04_cuidadores.csv      # Salud según carga de cuidados y sexo
│   ├── 05_gradiente_clase.csv # Gradiente socioeconómico en salud
│   ├── 06_gradiente_estudios.csv # Gradiente por nivel educativo
│   ├── 07_ingresos_acceso.csv # Ingresos del hogar vs acceso sanitario
│   ├── 08_entorno_salud.csv   # Condiciones del entorno vs salud por CCAA
│   ├── 09_triple_brecha.csv   # Cruce sexo × clase × territorio
│   └── 10_micro_muestra.csv   # Microdatos individuales procesados
│
├── ine_renta_ccaa.csv         # Renta neta media por hogar 2023 (INE, ECV)
├── ine_paro_ccaa.csv          # Tasa de paro 2023 (INE, EPA)
│
├── ESdEadulto_2023.tab        # Microdatos originales (no incluidos, ver descarga)
└── ESdEhogar_2023.tab         # Microdatos originales (no incluidos, ver descarga)
```

---

## Cómo reproducir el análisis

### 1. Descargar los microdatos originales

Los ficheros `ESdEadulto_2023.tab` y `ESdEhogar_2023.tab` no están incluidos en el repositorio por su tamaño. Se descargan desde el portal de microdatos del Ministerio de Sanidad:

https://www.sanidad.gob.es/estadisticas/microdatos.do

Selecciona tipo Encuesta de Salud de España y año 2023. Coloca los ficheros descargados en la raíz del proyecto.

### 2. Descargar los indicadores del INE

Los ficheros del INE ya están incluidos en el repositorio. Si quieres actualizarlos:

- Renta neta media por hogar (ECV 2023): https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/9949.csv?nocab=1
- Tasa de paro por CCAA (EPA 2023): https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/4247.csv?nocab=1

Guárdalos con los nombres `ine_renta_ccaa.csv` e `ine_paro_ccaa.csv`.

### 3. Ejecutar el pipeline

```bash
python pipeline_esde2023.py
```

El script genera la carpeta `data/` con los 10 CSV de salida. Requiere Python 3.8+ y las librerías `pandas` y `numpy`.

```bash
pip install pandas numpy
```

---

## Fuentes de datos

| Fuente | Descripción | URL |
|--------|-------------|-----|
| ESdE-2023 | Microdatos adultos y hogar | https://www.sanidad.gob.es/estadisticas/microdatos.do |
| INE — ECV 2023 | Renta neta media por hogar por CCAA | https://www.ine.es/jaxiT3/Tabla.htm?t=9949 |
| INE — EPA 2023 | Tasa de paro por CCAA | https://www.ine.es/jaxiT3/Tabla.htm?t=4247 |
| EGSP 2022 | Gasto sanitario público per cápita por CCAA | https://osalde.org/wp-content/uploads/2024/05/egspPrincipalesResultados-1.pdf |

---


---

## Autor

Mohamed Haddouti Bakkali  
Máster en Ciencia de Datos · Universitat Oberta de Catalunya (UOC) · 2026

---

## Licencia

MIT License. Consulta el fichero [LICENSE](LICENSE) para más detalles.
