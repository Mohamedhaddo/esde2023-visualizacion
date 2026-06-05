"""
Procesamiento de microdatos — Encuesta de Salud de España 2023 (ESdE-2023)

Autor: Mohamed Haddouti Bakkali
Máster en Ciencia de Datos · Universitat Oberta de Catalunya (UOC) · 2025

Descripción

Este script parte de los microdatos oficiales de la ESdE-2023 y de dos
ficheros del INE, y genera los CSV agregados que necesita la visualización
interactiva del proyecto final de la asignatura de Visualización de Datos.

Ficheros de entrada necesarios (en la misma carpeta que este script)

1. ESdEadulto_2023.tab   — microdatos adultos (21.032 registros)
2. ESdEhogar_2023.tab    — microdatos hogar  (47.441 registros)
3. ine_renta_ccaa.csv    — renta neta media por hogar por CCAA (INE)
4. ine_paro_ccaa.csv     — tasa de paro por CCAA (INE, EPA)

Los ficheros 1 y 2 se descargan desde el portal de microdatos del Ministerio:
https://www.sanidad.gob.es/estadisticas/microdatos.do
Tipo: "Encuesta de Salud de España" → Año: 2023

Los ficheros 3 y 4 se descargan desde el INE:
3. https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/9949.csv?nocab=1
   (guárdalo como ine_renta_ccaa.csv)
4. https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/4247.csv?nocab=1
   (guárdalo como ine_paro_ccaa.csv)

Ficheros de salida generados (en la subcarpeta data/)

01_ccaa_ivs.csv          — indice de Vulnerabilidad en Salud por CCAA
02_genero_global.csv     — indicadores de salud mental por sexo
03_genero_x_clase.csv    — indicadores por sexo × clase social
04_cuidadores.csv        — salud según carga de cuidados y sexo
05_gradiente_clase.csv   — gradiente socioeconómico en salud
06_gradiente_estudios.csv— gradiente por nivel educativo
07_ingresos_acceso.csv   — ingresos del hogar vs acceso sanitario
08_entorno_salud.csv     — condiciones del entorno vs salud (por CCAA)
09_triple_brecha.csv     — cruce sexo × clase × territorio
10_micro_muestra.csv     — microdatos individuales procesados

Metodología de la encuesta

La ESdE-2023 utiliza un diseño muestral complejo estratificado por CCAA
y tamaño de municipio. Todos los cálculos aplican el factor de elevación
muestral (FACTORADULTO o FACTORHOGAR) para obtener estimaciones
representativas de la población española de 15 y más años
residente en viviendas familiares principales.
Fuente metodológica:
https://www.sanidad.gob.es/estadEstudios/estadisticas/encuestaSaludEspana/ESdE2023/ESdE23_Metodologia.pdf
"""

import pandas as pd
import numpy as np
import os
import sys
import warnings
warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)


# CONFIGURACIÓN


# Carpeta donde se generarán los CSV de salida
CARPETA_SALIDA = 'data'
os.makedirs(CARPETA_SALIDA, exist_ok=True)

# Umbral mínimo de casos por celda. Las celdas con menos casos se descartan
# para evitar estimaciones inestables en subgrupos pequeños.
MIN_CASOS = 30



# FUNCIONES AUXILIARES


def media_ponderada(grupo, variable, peso='FACTORADULTO'):
    """
    Calcula la media ponderada de una variable continua dentro de un grupo.

    Uso el factor de elevación muestral como peso para que el resultado sea
    representativo de la población, no solo de la muestra.

    Referencia: numpy.average con weights
    https://numpy.org/doc/stable/reference/generated/numpy.average.html
    """
    datos = grupo[[variable, peso]].dropna()
    if len(datos) == 0:
        return np.nan
    return np.average(datos[variable], weights=datos[peso])


def proporcion_ponderada(grupo, variable, peso='FACTORADULTO'):
    """
    Calcula la proporción ponderada de una variable binaria (0/1).

     Para variables indicadoras (0/1), la media ponderada equivale al
    estimador de Horvitz-Thompson de la proporción, que corrige la
    probabilidad desigual de inclusión de cada unidad en la muestra.
    Es el estimador estándar en encuestas con diseño complejo como la ESdE.
    La metodología de ponderación de la ESdE-2023 está en:
    https://www.sanidad.gob.es/estadEstudios/estadisticas/encuestaSaludEspana/ESdE2023/ESdE23_Metodologia.pdf
    El estimador de Horvitz-Thompson aplicado a encuestas de salud se
    describe en: Eurostat (2013). Handbook on precision requirements and
    variance estimation for ESS surveys, Cap. 3.
    https://ec.europa.eu/eurostat/documents/3859598/5927001/KS-RA-13-029-EN.PDF
    """
    datos = grupo[[variable, peso]].dropna()
    if len(datos) == 0:
        return np.nan
    return np.average(datos[variable], weights=datos[peso])


def normaliza_minmax(serie):
    """
    Normalización min-max a escala 0-1.

    La uso para poder combinar indicadores con unidades distintas en el
    Índice de Vulnerabilidad en Salud. Si todos los valores son iguales
    (rango = 0), devuelvo ceros para evitar división por cero.

    Referencia: Explicación de min-max scaling en la documentación de
    scikit-learn (misma lógica, implementada manualmente aquí para no
    añadir dependencia):
    https://scikit-learn.org/stable/modules/preprocessing.html#scaling-features-to-a-range
    """
    rango = serie.max() - serie.min()
    if rango == 0:
        return pd.Series(np.zeros(len(serie)), index=serie.index)
    return (serie - serie.min()) / rango


def guarda_csv(df, nombre, descripcion):
    """Guarda un DataFrame en la carpeta de salida e imprime confirmación."""
    ruta = os.path.join(CARPETA_SALIDA, nombre)
    df.to_csv(ruta, index=False)
    print(f'  ✓ {nombre} ({len(df)} filas) — {descripcion}')



# DICCIONARIOS DE ETIQUETAS


# Códigos de CCAA según la codificación del INE
# https://www.ine.es/daco/daco42/codmun/cod_ccaa.htm
CCAA_NOMBRES = {
    1: 'Andalucía', 2: 'Aragón', 3: 'Asturias', 4: 'Baleares',
    5: 'Canarias', 6: 'Cantabria', 7: 'Castilla y León',
    8: 'Castilla-La Mancha', 9: 'Cataluña', 10: 'C. Valenciana',
    11: 'Extremadura', 12: 'Galicia', 13: 'Madrid', 14: 'Murcia',
    15: 'Navarra', 16: 'País Vasco', 17: 'La Rioja',
    18: 'Ceuta', 19: 'Melilla'
}

# Mapeo de los nombres de CCAA tal como aparecen en los ficheros del INE
# hacia los códigos numéricos de la ESdE-2023
CCAA_INE_A_CODIGO = {
    '01 Andalucía': 1, '02 Aragón': 2, '03 Asturias, Principado de': 3,
    '04 Balears, Illes': 4, '05 Canarias': 5, '06 Cantabria': 6,
    '07 Castilla y León': 7, '08 Castilla - La Mancha': 8, '09 Cataluña': 9,
    '10 Comunitat Valenciana': 10, '11 Extremadura': 11, '12 Galicia': 12,
    '13 Madrid, Comunidad de': 13, '14 Murcia, Región de': 14,
    '15 Navarra, Comunidad Foral de': 15, '16 País Vasco': 16,
    '17 Rioja, La': 17, '18 Ceuta': 18, '19 Melilla': 19
}

# Clase social ocupacional según la clasificación de la Sociedad Española
# de Epidemiología (SEE), derivada de la ocupación CNO-11.
# La SEE distingue 6 clases, del I (directivos y profesionales) al VI
# (trabajadores no cualificados). El código 9 es no clasificable
# (incluye parados sin empleo previo, personas fuera del mercado laboral, etc.)
# Referencia: Domingo-Salvany, A., Bacigalupe, A., Carrasco, J.M., et al. (2013).
# Propuestas de clase social neoweberiana y neomarxista a partir de la
# Clasificación Nacional de Ocupaciones 2011. Gaceta Sanitaria, 27(3), 263-272.
# https://gacetasanitaria.org/es-propuestas-clase-social-neoweberiana-neomarxista-articulo-S0213911112003457
CLASE_LABELS = {
    1: 'I. Directivos y profesionales',
    2: 'II. Intermedios',
    3: 'III. Trabajadores no manuales',
    4: 'IV. Manuales cualificados',
    5: 'V. Manuales semicualificados',
    6: 'VI. No cualificados',
    9: 'No clasificable'
}

# Tramos de ingresos del hogar (variable INGRESOS del cuestionario de hogar,
# preguntas 26 y 27). El código 99 es no respuesta.
INGRESOS_LABELS = {
    1: '< 600 €',
    2: '600 – 1.000 €',
    3: '1.000 – 1.500 €',
    4: '1.500 – 2.000 €',
    5: '≥ 2.000 €',
    99: np.nan
}

# Variables del entorno del hogar (módulo C22 del cuestionario de hogar).
# Cada variable indica si el problema afecta mucho (1), algo (2) o nada (3).
# El código 9 es no respuesta.
ENTORNO_VARS = {
    'C22_1': 'Ruido exterior',
    'C22_2': 'Malos olores',
    'C22_3': 'Agua de mala calidad',
    'C22_5': 'Contaminación (industria)',
    'C22_6': 'Contaminación (otras causas)',
    'C22_7': 'Falta de zonas verdes',
    'C22_9': 'Delincuencia o vandalismo'
}



# 1. CARGA DE MICRODATOS

print('\n── 1. Cargando microdatos ───')

# Los ficheros vienen en formato .tab (tabulador como separador de columnas).
# low_memory=False desactiva la inferencia de tipos columna por columna,
# que genera warnings y a veces tipos incorrectos en ficheros grandes.
# Referencia: pandas.read_csv
# https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html

for fichero in ['ESdEadulto_2023.tab', 'ESdEhogar_2023.tab',
                'ine_renta_ccaa.csv', 'ine_paro_ccaa.csv']:
    if not os.path.exists(fichero):
        print(f'\nERROR: no encuentro el fichero "{fichero}".')
        print('Revisa que está en la misma carpeta que este script.')
        sys.exit(1)

adulto = pd.read_csv('ESdEadulto_2023.tab', sep='\t', low_memory=False)
hogar  = pd.read_csv('ESdEhogar_2023.tab',  sep='\t', low_memory=False)

print(f'  Adulto: {adulto.shape[0]:,} registros · {adulto.shape[1]} variables')
print(f'  Hogar:  {hogar.shape[0]:,} registros · {hogar.shape[1]} variables')



# 2. PREPARAR FICHERO DE HOGAR (una fila por hogar)

print('\n── 2. Filtrando persona de referencia del hogar ───')

# El fichero de hogar tiene una fila por cada miembro del hogar,
# no una por hogar. Para el cruce con el fichero de adultos necesito
# exactamente una fila por hogar, que es la de la persona de referencia.
# La persona de referencia es aquella cuyo número de orden (NORDEN)
# coincide con el valor de NORDEN_Pref, que está relleno solo en esa fila.
# Esto se explica en el cuestionario de hogar (pregunta P.11):
# https://www.sanidad.gob.es/estadEstudios/estadisticas/encuestaSaludEspana/ESdE2023/ESdE23_HOGAR.pdf

hogar_ref = hogar[hogar['NORDEN_Pref'].notna()].copy()
print(f'  Hogares únicos tras filtrar persona de referencia: {hogar_ref.shape[0]:,}')
assert hogar_ref['IDENTHOGAR'].duplicated().sum() == 0, \
    'Hay duplicados en IDENTHOGAR tras el filtro — revisar'

# Variables del hogar que incorporo al análisis
VARS_HOGAR = [
    'IDENTHOGAR',
    'ESTRATO',      # tamaño del municipio: 0 (>500mil hab) a 6 (<10mil hab)
    'NADULTOS',     # número de adultos en el hogar
    'NMENORES',     # número de menores de 15 años
    'A9',           # tipo de hogar (unipersonal, pareja, monoparental, etc.)
    'C22_1', 'C22_2', 'C22_3', 'C22_5', 'C22_6', 'C22_7', 'C22_9',
    'D23_1', 'D23_2', 'D23_3', 'D23_4', 'D23_5', 'D23_6', 'D23_7', 'D23_8',
    'INGRESOS',     # ingresos netos mensuales del hogar (tramos)
    'FACTORHOGAR',  # factor de elevación muestral del fichero de hogar
]
hogar_sel = hogar_ref[VARS_HOGAR].copy()



# 3. CRUCE ADULTO + HOGAR

print('\n── 3. Cruzando ficheros por IDENTHOGAR ──')

# Left join: conservo todos los registros del fichero de adultos aunque
# no encuentre su hogar en el fichero de hogar.
# Referencia: pandas.DataFrame.merge
# https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html

df = adulto.merge(hogar_sel, on='IDENTHOGAR', how='left')
sin_match = df['INGRESOS'].isna().sum()
print(f'  Dataset cruzado: {df.shape[0]:,} filas · {df.shape[1]} columnas')
print(f'  Registros sin match en hogar: {sin_match} ({sin_match/len(df)*100:.1f}%)')



# 4. RECODIFICACIONES

print('\n── 4. Recodificando variables ───')

#  Etiquetas básicas
df['sexo_label']   = df['SEXOa'].map({1: 'Hombre', 2: 'Mujer'})
df['ccaa_nombre']  = df['CCAA'].map(CCAA_NOMBRES)
df['clase_label']  = df['CLASE_PR'].map(CLASE_LABELS)
df['ingresos_label'] = df['INGRESOS'].map(INGRESOS_LABELS)

#  Nivel de estudios: 3 grupos
# La variable NIVEST sigue la Clasificación Nacional de Educación (CNED-2014).
# Agrupo en tres niveles para facilitar la comparativa visual:
#   Básico      sin estudios, primaria, ESO (códigos 2, 4, 5)
#   Intermedio  bachillerato y FP (códigos 6, 7)
#   Superior    universidad, máster, doctorado (códigos 8, 9)
# El código 99 (no consta) lo trato como NaN.
# Referencia CNED-2014:
# https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736177034

def clasifica_estudios(v):
    if pd.isna(v):
        return np.nan
    v = int(v)
    if v in [2, 4, 5]:
        return 'Básico'
    if v in [6, 7]:
        return 'Intermedio'
    if v in [8, 9]:
        return 'Superior'
    return np.nan

df['nivest_grupo'] = df['NIVEST'].apply(clasifica_estudios)

# Salud percibida (C1)
# C1 toma valores 1 (muy bueno) a 5 (muy malo).
# Defino mala salud como C1 ≥ 4, siguiendo el criterio habitual en
# epidemiología de la salud autopercibida.
# La propia nota técnica de la ESdE-2023 utiliza la dicotomización
# buena/mala salud percibida como indicador principal, agrupando
# las categorías "malo" y "muy malo" (C1 ≥ 4) frente al resto.
# Nota técnica ESdE-2023, Ministerio de Sanidad:
# https://www.sanidad.gob.es/estadEstudios/estadisticas/encuestaSaludEspana/ESdE2023/ESdE2023_notatecnica.pdf

df['mala_salud']  = (df['C1'] >= 4).astype(int)
df['buena_salud'] = (df['C1'] <= 2).astype(int)

# Enfermedad crónica (C2)
df['cronica'] = (df['C2'] == 1).astype(int)

# Cuadro depresivo activo (CUADROS_DEPRESIVOS)
# Variable derivada por el Ministerio a partir del módulo H2 (PHQ-8).
# Codificación en el fichero:
# 1 = cuadro grave      (PHQ-8 ≥ 15)
# 2 = cuadro moderado   (PHQ-8 10–14)
# 3 = sin cuadro clínico (PHQ-8 < 10)
# 9 = no procede (no respondió el módulo H2)
# Defino "cuadro activo" como la presencia de síntomas moderados o graves,
# es decir, valores 1 o 2.
# Referencia PHQ-8: Kroenke, K., Strine, T. W., Spitzer, R. L., et al. (2009).
# The PHQ-8 as a measure of current depression in the general population.
# Journal of Affective Disorders, 114(1–3), 163–173.
# https://pubmed.ncbi.nlm.nih.gov/18752852/

df['cuadro_dep'] = (df['CUADROS_DEPRESIVOS'].isin([1, 2])).astype(int)

# Índice de bienestar WHO-5
# INDICE_BIENESTAR viene ya calculado en el fichero. El rango en los datos
# es 0–56 (5 ítems × escala 0–4 × multiplicador 4). Lo escalo a 0–100
# dividiendo entre 56 para facilitar la interpretación.
# Una puntuación inferior a 50 (en escala 0–100) se considera indicativa
# de posible malestar emocional.
# Referencia WHO-5: World Health Organization (2024).
# The World Health Organization-Five Well-Being Index (WHO-5).
# https://cdn.who.int/media/docs/default-source/mental-health/who-5_english-original4da539d6ed4b49389e3afe47cda2326a.pdf

df['bienestar'] = df['INDICE_BIENESTAR'] / 56 * 100

# Severidad depresiva
# Escala 1 (mínima) a 5 (máxima severidad). Código 9 = no procede.
df['sev_dep'] = df['SEVERIDAD_DEPRESIVA'].where(
    df['SEVERIDAD_DEPRESIVA'] != 9, other=np.nan
)

# Consumo de psicofármacos (últimas 2 semanas)
# K3_7a  = tranquilizantes, relajantes o pastillas para dormir (1=sí, 2=no)
# K3_14a = antidepresivos o estimulantes (1=sí, 2=no)
# Cuestionario de adultos, módulo K, pregunta 3:
# https://www.sanidad.gob.es/estadEstudios/estadisticas/encuestaSaludEspana/ESdE2023/ESdE23_ADULTO.pdf

df['tranquilizantes'] = (df['K3_7a']  == 1).astype(float)
df['antidepresivos']  = (df['K3_14a'] == 1).astype(float)

# Necesidades sanitarias no cubiertas por economía
# M3_1: necesitó atención médica y no se la pudo permitir (1=sí)
# M3_4: necesitó atención de salud mental y no se la pudo permitir (1=sí)
# Cuestionario de adultos, módulo M, pregunta 3.
df['no_med_econ'] = (df['M3_1'] == 1).astype(int)
df['no_sm_econ']  = (df['M3_4'] == 1).astype(int)

# Cuidados no remunerados
# T1 = cuida al menos una vez por semana a persona mayor o con enfermedad
# crónica, fuera del trabajo (1=sí, 2=no)
# T3 = horas semanales de cuidado: 1=<10h, 2=10–20h, 3=≥20h
df['cuidador'] = (df['T1'] == 1).astype(int)

# Variables de entorno del hogar
# C22_x: 1=mucho problema, 2=algo de problema, 3=ningún problema, 9=NC.
# Reemplazo el 9 por NaN antes de cualquier cálculo.

for col in ENTORNO_VARS:
    df[col] = df[col].where(df[col] != 9, other=np.nan)

# Índice de entorno adverso: recodifico cada ítem a escala 0–1
# (mucho=1.0, algo=0.5, nada=0.0) y hago la media de los ítems disponibles.
# Es una forma simple de resumir la carga ambiental del entorno en un solo número.

def calcula_entorno(fila):
    valores = []
    for col in ENTORNO_VARS:
        v = fila[col]
        if pd.isna(v):
            continue
        if v == 1:
            valores.append(1.0)
        elif v == 2:
            valores.append(0.5)
        else:
            valores.append(0.0)
    return np.mean(valores) if valores else np.nan

df['entorno_adverso'] = df[list(ENTORNO_VARS.keys())].apply(calcula_entorno, axis=1)

print('  Recodificaciones completadas.')



# 5. INDICADORES EXTERNOS DEL INE

print('\n── 5. Cargando indicadores del INE ─')

# ── 5a. Renta neta media por hogar 2023 ─────────────────────────────────────
# Fuente: Encuesta de Condiciones de Vida (ECV) 2023, INE.
# Tabla 9949. URL de descarga directa:
# https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/9949.csv?nocab=1
# Página de la tabla en el INE:
# https://www.ine.es/jaxiT3/Tabla.htm?t=9949

renta_raw = pd.read_csv('ine_renta_ccaa.csv', sep=';', encoding='utf-8-sig')
renta_raw.columns = ['ccaa_ine', 'indicador', 'anio', 'valor']

renta = renta_raw[
    (renta_raw['anio'] == 2023) &
    (renta_raw['indicador'] == 'Renta neta media por hogar') &
    (renta_raw['ccaa_ine'] != 'Total Nacional')
][['ccaa_ine', 'valor']].copy()

# El valor viene con separador de miles como coma, lo elimino antes de convertir
renta['renta_hogar_2023'] = (
    renta['valor'].astype(str).str.replace(',', '', regex=False).astype(float)
)
renta['CCAA'] = renta['ccaa_ine'].map(CCAA_INE_A_CODIGO)
renta = renta[['CCAA', 'renta_hogar_2023']].dropna()
print(f'  Renta: {len(renta)} CCAA cargadas')

# 5b. Tasa de paro media anual 2023
# Fuente: Encuesta de Población Activa (EPA) 2023, INE.
# Tabla 4247 (tasa de paro por CCAA, sexo y grupo de edad). URL de descarga:
# https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/4247.csv?nocab=1
# Página de la tabla:
# https://www.ine.es/jaxiT3/Tabla.htm?t=4247
# Uso la media de los cuatro trimestres de 2023 (ambos sexos, todas las edades).

paro_raw = pd.read_csv('ine_paro_ccaa.csv', sep=';', encoding='utf-8-sig')
paro_raw.columns = ['sexo', 'ccaa_ine', 'edad', 'periodo', 'tasa_str']
paro_raw['tasa_paro'] = pd.to_numeric(
    paro_raw['tasa_str'].str.replace(',', '.', regex=False), errors='coerce'
)

paro = (
    paro_raw[
        (paro_raw['sexo'] == 'Ambos sexos') &
        (paro_raw['edad'] == 'Total') &
        (paro_raw['periodo'].str.startswith('2023')) &
        (paro_raw['ccaa_ine'] != 'Total Nacional')
    ]
    .groupby('ccaa_ine')['tasa_paro']
    .mean()
    .reset_index()
)
paro.columns = ['ccaa_ine', 'tasa_paro_2023']
paro['CCAA'] = paro['ccaa_ine'].map(CCAA_INE_A_CODIGO)
paro = paro[['CCAA', 'tasa_paro_2023']].dropna()
print(f'  Paro: {len(paro)} CCAA cargadas')

# 5c. Gasto sanitario público per cápita 2022
# Fuente: Ministerio de Sanidad (2024). Estadística de Gasto Sanitario
# Público 2022: principales resultados. Tabla 5: Gasto sanitario público
# consolidado según comunidad autónoma. Millones de euros, porcentaje
# sobre PIB y euros por habitante. Sector de gasto: Comunidades Autónomas.
# Documento original publicado por el Ministerio de Sanidad de España.
# https://osalde.org/wp-content/uploads/2024/05/egspPrincipalesResultados-1.pdf
#
# Los datos se introducen manualmente porque el Ministerio no dispone de
# fichero descargable directo con este desglose. Los valores corresponden
# exactamente a la columna "Euros por habitante" de la Tabla 5.
#
# Nota: Ceuta y Melilla no aparecen en esta tabla porque su gasto sanitario
# está incluido en el sector Administración Central, no en el de CCAA.
# Se excluyen del DataFrame por ausencia de dato oficial desagregado.

gasto_sanitario = pd.DataFrame([
    {'CCAA':  1, 'ccaa_nombre': 'Andalucía',         'gasto_san_pc_2022': 1533},
    {'CCAA':  2, 'ccaa_nombre': 'Aragón',             'gasto_san_pc_2022': 1908},
    {'CCAA':  3, 'ccaa_nombre': 'Asturias',           'gasto_san_pc_2022': 2057},
    {'CCAA':  4, 'ccaa_nombre': 'Baleares',           'gasto_san_pc_2022': 1732},
    {'CCAA':  5, 'ccaa_nombre': 'Canarias',           'gasto_san_pc_2022': 1865},
    {'CCAA':  6, 'ccaa_nombre': 'Cantabria',          'gasto_san_pc_2022': 1917},
    {'CCAA':  7, 'ccaa_nombre': 'Castilla y León',    'gasto_san_pc_2022': 1963},
    {'CCAA':  8, 'ccaa_nombre': 'Castilla-La Mancha', 'gasto_san_pc_2022': 1773},
    {'CCAA':  9, 'ccaa_nombre': 'Cataluña',           'gasto_san_pc_2022': 1853},
    {'CCAA': 10, 'ccaa_nombre': 'C. Valenciana',      'gasto_san_pc_2022': 1678},
    {'CCAA': 11, 'ccaa_nombre': 'Extremadura',        'gasto_san_pc_2022': 1951},
    {'CCAA': 12, 'ccaa_nombre': 'Galicia',            'gasto_san_pc_2022': 1832},
    {'CCAA': 13, 'ccaa_nombre': 'Madrid',             'gasto_san_pc_2022': 1625},
    {'CCAA': 14, 'ccaa_nombre': 'Murcia',             'gasto_san_pc_2022': 1960},
    {'CCAA': 15, 'ccaa_nombre': 'Navarra',            'gasto_san_pc_2022': 1967},
    {'CCAA': 16, 'ccaa_nombre': 'País Vasco',         'gasto_san_pc_2022': 2142},
    {'CCAA': 17, 'ccaa_nombre': 'La Rioja',           'gasto_san_pc_2022': 1714},
])



# 6. AGREGADOS POR CCAA + ÍNDICE DE VULNERABILIDAD EN SALUD (IVS)

print('\n── 6. Calculando agregados por CCAA e IVS ──')

filas_ccaa = []
for codigo, grupo in df.groupby('CCAA'):
    fila = {
        'CCAA':        codigo,
        'ccaa_nombre': CCAA_NOMBRES.get(codigo, '?'),
        'n':           len(grupo),
    }
    fila['mala_salud_pct']  = proporcion_ponderada(grupo, 'mala_salud')   * 100
    fila['cuadro_dep_pct']  = proporcion_ponderada(grupo, 'cuadro_dep')   * 100
    fila['no_med_econ_pct'] = proporcion_ponderada(grupo, 'no_med_econ')  * 100
    fila['no_sm_econ_pct']  = proporcion_ponderada(grupo, 'no_sm_econ')   * 100
    fila['antidep_pct']     = proporcion_ponderada(grupo, 'antidepresivos') * 100
    fila['tranq_pct']       = proporcion_ponderada(grupo, 'tranquilizantes') * 100
    fila['bienestar_media'] = media_ponderada(grupo, 'bienestar')
    fila['cuidador_pct']    = proporcion_ponderada(grupo, 'cuidador')     * 100
    fila['cronica_pct']     = proporcion_ponderada(grupo, 'cronica')      * 100
    fila['entorno_media']   = media_ponderada(grupo, 'entorno_adverso')
    filas_ccaa.append(fila)

ccaa_df = pd.DataFrame(filas_ccaa)

# Unir indicadores del INE
ccaa_df = ccaa_df.merge(renta[['CCAA', 'renta_hogar_2023']],   on='CCAA', how='left')
ccaa_df = ccaa_df.merge(paro[['CCAA', 'tasa_paro_2023']],      on='CCAA', how='left')
ccaa_df = ccaa_df.merge(gasto_sanitario[['CCAA', 'gasto_san_pc_2022']], on='CCAA', how='left')

# Construcción del Índice de Vulnerabilidad en Salud (IVS)

# El IVS combina cuatro indicadores de la ESdE-2023 que capturan
# dimensiones complementarias de la vulnerabilidad en salud:
# 1. % mala salud percibida(dimensión subjetiva)
#  2. % cuadros depresivos activos(dimensión de salud mental)
# 3. % sin atención médica por economía(dimensión de acceso)
# 4. % sin salud mental por economía(dimensión de acceso en SM)
#
# Para combinarlos en una escala común aplico normalización min-max
# a cada componente (resultado entre 0 y 1) y calculo la media simple.
# El IVS resultante se escala a 0–100 para facilitar la lectura.
#
# Este tipo de índice compuesto con normalización min-max es el mismo
# enfoque que usa el CDC/ATSDR para el Social Vulnerability Index (SVI):
# https://www.atsdr.cdc.gov/place-health/php/svi/index.html
# Normalizo cada componente entre 0 y 1 con min-max antes de combinarlos,
# para que ninguna variable domine por tener una escala mayor.
# Es la forma más simple y habitual de combinar indicadores con unidades distintas.
# Referencia: sklearn.preprocessing.MinMaxScaler (misma lógica, implementada
# manualmente aquí para no añadir dependencias al script):
# https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.MinMaxScaler.html

componentes_ivs = ['mala_salud_pct', 'cuadro_dep_pct', 'no_med_econ_pct', 'no_sm_econ_pct']
for c in componentes_ivs:
    ccaa_df[f'{c}_norm'] = normaliza_minmax(ccaa_df[c])

ccaa_df['IVS'] = ccaa_df[[f'{c}_norm' for c in componentes_ivs]].mean(axis=1)
ccaa_df['IVS_100'] = (ccaa_df['IVS'] * 100).round(1)

guarda_csv(ccaa_df, '01_ccaa_ivs.csv', 'IVS por CCAA + indicadores INE')



# 7. GÉNERO — indicadores globales

print('\n── 7. Género ──')

filas = []
for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
    g = df[df['SEXOa'] == sexo_val]
    filas.append({
        'sexo':           sexo_label,
        'cuadro_dep_pct': proporcion_ponderada(g, 'cuadro_dep')      * 100,
        'antidep_pct':    proporcion_ponderada(g, 'antidepresivos')   * 100,
        'tranq_pct':      proporcion_ponderada(g, 'tranquilizantes')  * 100,
        'mala_salud_pct': proporcion_ponderada(g, 'mala_salud')       * 100,
        'bienestar_media':media_ponderada(g, 'bienestar'),
        'cuidador_pct':   proporcion_ponderada(g, 'cuidador')         * 100,
        'cronica_pct':    proporcion_ponderada(g, 'cronica')          * 100,
        'no_sm_econ_pct': proporcion_ponderada(g, 'no_sm_econ')       * 100,
        'no_med_econ_pct':proporcion_ponderada(g, 'no_med_econ')      * 100,
    })

guarda_csv(pd.DataFrame(filas), '02_genero_global.csv', 'indicadores globales por sexo')



# 8. GÉNERO × CLASE SOCIAL

filas = []
for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
    for clase_val in [1, 2, 3, 4, 5, 6]:
        g = df[(df['SEXOa'] == sexo_val) & (df['CLASE_PR'] == clase_val)]
        if len(g) < MIN_CASOS:
            continue
        filas.append({
            'sexo':           sexo_label,
            'clase_pr':       clase_val,
            'clase_label':    CLASE_LABELS[clase_val],
            'n':              len(g),
            'cuadro_dep_pct': proporcion_ponderada(g, 'cuadro_dep')     * 100,
            'antidep_pct':    proporcion_ponderada(g, 'antidepresivos')  * 100,
            'tranq_pct':      proporcion_ponderada(g, 'tranquilizantes') * 100,
            'mala_salud_pct': proporcion_ponderada(g, 'mala_salud')      * 100,
            'bienestar_media':media_ponderada(g, 'bienestar'),
            'cronica_pct':    proporcion_ponderada(g, 'cronica')         * 100,
        })

guarda_csv(pd.DataFrame(filas), '03_genero_x_clase.csv', 'indicadores por sexo × clase social')



# 9. CUIDADORES — intensidad horaria, sexo y salud mental

# Esta sección responde a la pregunta: ¿las mujeres cuidadoras dedican más
# horas y tienen peor salud mental que los hombres en la misma situación?
# Incluyo también el grupo "no cuida" como referencia.

filas = []
for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
    # No cuidadores (T1=2)
    g = df[(df['SEXOa'] == sexo_val) & (df['T1'] == 2)]
    filas.append({
        'sexo': sexo_label, 'horas_cuidado': 'No cuida', 't3': 0, 'n': len(g),
        'cuadro_dep_pct':  proporcion_ponderada(g, 'cuadro_dep')   * 100,
        'mala_salud_pct':  proporcion_ponderada(g, 'mala_salud')   * 100,
        'bienestar_media': media_ponderada(g, 'bienestar'),
        'sev_dep_media':   media_ponderada(g, 'sev_dep'),
    })
    # Cuidadores por tramo de horas (T1=1, T3=1/2/3)
    for t3_val, t3_label in [(1, '< 10h/sem'), (2, '10–20h/sem'), (3, '≥ 20h/sem')]:
        g = df[(df['SEXOa'] == sexo_val) & (df['T1'] == 1) & (df['T3'] == t3_val)]
        if len(g) < 20:  # umbral más bajo porque son subgrupos pequeños por naturaleza
            continue
        filas.append({
            'sexo': sexo_label, 'horas_cuidado': t3_label, 't3': t3_val, 'n': len(g),
            'cuadro_dep_pct':  proporcion_ponderada(g, 'cuadro_dep')   * 100,
            'mala_salud_pct':  proporcion_ponderada(g, 'mala_salud')   * 100,
            'bienestar_media': media_ponderada(g, 'bienestar'),
            'sev_dep_media':   media_ponderada(g, 'sev_dep'),
        })

guarda_csv(pd.DataFrame(filas), '04_cuidadores.csv',
           'salud mental por sexo × horas de cuidado')



# 10. GRADIENTE SOCIOECONÓMICO — clase social × sexo

filas = []
for clase_val in [1, 2, 3, 4, 5, 6]:
    for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
        g = df[(df['CLASE_PR'] == clase_val) & (df['SEXOa'] == sexo_val)]
        if len(g) < MIN_CASOS:
            continue
        filas.append({
            'clase_pr':       clase_val,
            'clase_label':    CLASE_LABELS[clase_val],
            'sexo':           sexo_label,
            'n':              len(g),
            'mala_salud_pct': proporcion_ponderada(g, 'mala_salud')      * 100,
            'cuadro_dep_pct': proporcion_ponderada(g, 'cuadro_dep')      * 100,
            'antidep_pct':    proporcion_ponderada(g, 'antidepresivos')   * 100,
            'bienestar_media':media_ponderada(g, 'bienestar'),
            'cronica_pct':    proporcion_ponderada(g, 'cronica')          * 100,
            'no_sm_econ_pct': proporcion_ponderada(g, 'no_sm_econ')       * 100,
        })

guarda_csv(pd.DataFrame(filas), '05_gradiente_clase.csv',
           'gradiente socioeconómico por clase × sexo')



# 11. GRADIENTE POR NIVEL DE ESTUDIOS × SEXO

# Esta sección responde a la pregunta de la memoria sobre si el gradiente
# en C1 aparece también según NIVEST, y si es más pronunciado en mujeres.

filas = []
for estudios in ['Básico', 'Intermedio', 'Superior']:
    for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
        g = df[(df['nivest_grupo'] == estudios) & (df['SEXOa'] == sexo_val)]
        if len(g) < MIN_CASOS:
            continue
        filas.append({
            'nivest_grupo':   estudios,
            'sexo':           sexo_label,
            'n':              len(g),
            'mala_salud_pct': proporcion_ponderada(g, 'mala_salud')      * 100,
            'cuadro_dep_pct': proporcion_ponderada(g, 'cuadro_dep')      * 100,
            'antidep_pct':    proporcion_ponderada(g, 'antidepresivos')   * 100,
            'bienestar_media':media_ponderada(g, 'bienestar'),
            'no_sm_econ_pct': proporcion_ponderada(g, 'no_sm_econ')       * 100,
        })

guarda_csv(pd.DataFrame(filas), '06_gradiente_estudios.csv',
           'gradiente por nivel de estudios × sexo')



# 12. INGRESOS DEL HOGAR VS ACCESO SANITARIO

filas = []
for ing_val, ing_label in [(1,'< 600 €'),(2,'600–1.000 €'),(3,'1.000–1.500 €'),
                            (4,'1.500–2.000 €'),(5,'≥ 2.000 €')]:
    g = df[df['INGRESOS'] == ing_val]
    if len(g) < MIN_CASOS:
        continue
    filas.append({
        'ingresos_cat':     ing_val,
        'ingresos_label':   ing_label,
        'n':                len(g),
        'no_med_econ_pct':  proporcion_ponderada(g, 'no_med_econ')   * 100,
        'no_sm_econ_pct':   proporcion_ponderada(g, 'no_sm_econ')    * 100,
        'mala_salud_pct':   proporcion_ponderada(g, 'mala_salud')    * 100,
        'cuadro_dep_pct':   proporcion_ponderada(g, 'cuadro_dep')    * 100,
        'bienestar_media':  media_ponderada(g, 'bienestar'),
        'cronica_pct':      proporcion_ponderada(g, 'cronica')       * 100,
    })

guarda_csv(pd.DataFrame(filas), '07_ingresos_acceso.csv',
           'ingresos del hogar vs acceso sanitario y salud')



# 13. ENTORNO DEL HOGAR VS SALUD (por CCAA)

# Responde a la pregunta: ¿las condiciones del entorno (ruido, contaminación,
# falta de zonas verdes, etc.) se asocian a peor C1 e INDICE_BIENESTAR?

filas = []
for codigo, grupo in df.groupby('CCAA'):
    fila = {
        'CCAA':           codigo,
        'ccaa_nombre':    CCAA_NOMBRES.get(codigo, '?'),
        'n':              len(grupo),
        'entorno_media':  media_ponderada(grupo, 'entorno_adverso'),
        'bienestar_media':media_ponderada(grupo, 'bienestar'),
        'mala_salud_pct': proporcion_ponderada(grupo, 'mala_salud') * 100,
    }
    # Porcentaje que declara "mucho problema" en cada ítem de entorno
    for col, etiq in ENTORNO_VARS.items():
        fila[f'{col}_mucho_pct'] = (grupo[col] == 1).mean() * 100
    filas.append(fila)

guarda_csv(pd.DataFrame(filas), '08_entorno_salud.csv',
           'condiciones del entorno vs salud percibida por CCAA')



# 14. CRUCE DE LAS TRES BRECHAS (género × clase × CCAA)

# Este es el análisis de cierre: identificar qué combinación de sexo, clase
# social y territorio acumula simultáneamente las tres desventajas.
# Por el tamaño muestral, uso un umbral reducido (15 casos) para no perder
# demasiadas celdas, pero las interpreto con cautela.

filas = []
for codigo, grupo_ccaa in df.groupby('CCAA'):
    for sexo_val, sexo_label in [(1, 'Hombre'), (2, 'Mujer')]:
        for clase_val in [1, 2, 3, 4, 5, 6]:
            g = grupo_ccaa[
                (grupo_ccaa['SEXOa'] == sexo_val) &
                (grupo_ccaa['CLASE_PR'] == clase_val)
            ]
            if len(g) < 15:
                continue
            filas.append({
                'CCAA':           codigo,
                'ccaa_nombre':    CCAA_NOMBRES.get(codigo, '?'),
                'sexo':           sexo_label,
                'clase_pr':       clase_val,
                'clase_label':    CLASE_LABELS[clase_val],
                'n':              len(g),
                'mala_salud_pct': proporcion_ponderada(g, 'mala_salud')     * 100,
                'cuadro_dep_pct': proporcion_ponderada(g, 'cuadro_dep')     * 100,
                'no_sm_econ_pct': proporcion_ponderada(g, 'no_sm_econ')     * 100,
                'bienestar_media':media_ponderada(g, 'bienestar'),
                'antidep_pct':    proporcion_ponderada(g, 'antidepresivos') * 100,
            })

guarda_csv(pd.DataFrame(filas), '09_triple_brecha.csv',
           'cruce sexo × clase social × territorio')



# 15. MICRODATOS INDIVIDUALES PROCESADOS

# Guardo un fichero con las variables procesadas a nivel individual.
# Es útil para gráficos de distribución  en la visualización.

VARS_MICRO = [
    'SEXOa', 'sexo_label', 'EDADa', 'CCAA', 'ccaa_nombre',
    'CLASE_PR', 'clase_label', 'nivest_grupo',
    'INGRESOS', 'ingresos_label',
    'C1', 'bienestar', 'sev_dep', 'cuadro_dep',
    'mala_salud', 'buena_salud', 'cronica',
    'cuidador', 'antidepresivos', 'tranquilizantes',
    'no_med_econ', 'no_sm_econ',
    'entorno_adverso', 'FACTORADULTO',
]

micro = df[VARS_MICRO].dropna(subset=['bienestar', 'CLASE_PR'])
guarda_csv(micro, '10_micro_muestra.csv',
           f'microdatos individuales procesados ({len(micro):,} registros)')



# RESUMEN FINAL

print(f'\n{"─"*60}')
print(f'Pipeline completado. CSV generados en: {CARPETA_SALIDA}/')
print(f'{"─"*60}')
for f in sorted(os.listdir(CARPETA_SALIDA)):
    if f.endswith('.csv'):
        n = sum(1 for _ in open(os.path.join(CARPETA_SALIDA, f))) - 1
        kb = os.path.getsize(os.path.join(CARPETA_SALIDA, f)) / 1024
        print(f'  {f:<35} {n:>5} filas  {kb:>7.1f} KB')
