# Análisis Estadístico e Informático de las Elecciones Generales de Bolivia (Caso Edgar Villegas)

Proyecto de **Probabilidad y Estadística**, Ingeniería de Sistemas, Universidad Franz Tamayo (Cochabamba, Bolivia). Equipo: **Team Peak**.

Sistema en Python que importa actas electorales (Excel o CSV), las valida, detecta inconsistencias aritméticas y valores atípicos, comprueba la calidad del archivo, compara conjuntos de datos, genera alertas, permite visualizarlas y mide qué tan bien detecta anomalías **plantadas de forma controlada**.

## Advertencias de honestidad

- **Una alerta no demuestra fraude.** Solo señala algo que requiere revisión con contexto.
- Los datos analizados son las actas oficiales (OEP, elecciones generales 2019). No se obtuvieron los datos preliminares (TREP) para compararlos. Con autorización del docente, la validación se hace con **una copia sintética del dato oficial, alterada a propósito**.
- **Los resultados sobre datos sintéticos no son evidencia sobre irregularidades reales.** Miden si el sistema encuentra lo que nosotros plantamos.
- Los umbrales (niveles de alerta 2 y 20 votos; z robusto 3,5; mínimo de 5 actas por grupo) son **convenciones del proyecto**, no valores estadísticos.
- Se distinguen siempre: datos oficiales originales, datos sintéticos alterados, anomalías introducidas y anomalías detectadas.
- `data/raw/actas_eg_2019.xlsx` es **inmutable**: ningún script lo modifica.

## Datos

Archivo `data/raw/actas_eg_2019.xlsx`, hoja `Data`: 68.140 filas y 26 columnas (ubicación, mesa, elección, inscritos, 9 partidos, votos válidos, blancos, nulos, estado del acta).

Hechos verificados:

- Las 13 columnas de cantidades son enteras, sin vacíos ni negativos.
- Único faltante: `Circunscripción` en las 34.555 filas de "Presidente y Vicepresidente". Es estructural y no genera alerta.
- `Código Mesa` **no** es único; el par (`Código Mesa`, `Elección`) **sí** lo es.
- 3.616 actas (5,3 %) tienen suma de partidos distinta de Votos Válidos. Se desconoce la causa; la asimetría (85 % positivas) queda como pregunta abierta.
- 130 actas tienen cero votos válidos; 316 superan a los inscritos. No se sabe si los blancos están incluidos en Votos Válidos; se resuelve con documentación del OEP, no con estos datos.

## Estructura

```
data/raw/          Excel oficial (solo lectura)
data/processed/    actas_limpias.csv
data/synthetic/    datasets sintéticos y sus registros de anomalías
src/datos/         cargar, limpiar, procesar
src/auditoria/     validaciones, alertas, outliers, calidad, comparar
src/simulacion/    generar_anomalias, crear_dataset_sintetico
src/evaluacion/    metricas, evaluar_sintetico, experimento_trasvases, experimento_mixto
src/exploracion/   scripts de inspección exploratoria del dato oficial
src/interfaz/      tabla, app (Streamlit)
tests/             pruebas unitarias (unittest)
```

## Instalación

Python 3.14 en Windows, entorno virtual:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

En PowerShell, la activación es `.venv\Scripts\Activate.ps1`.

Todo se ejecuta **desde la raíz del repositorio**.

## Uso

Pruebas (254):

```cmd
python -m unittest discover -s tests
```

Pipeline de datos (cargar, validar crudo, limpiar, guardar):

```cmd
python -m src.datos.procesar
```

Dataset sintético con 300 diferencias de suma y su evaluación:

```cmd
python -m src.simulacion.crear_dataset_sintetico
python -m src.evaluacion.evaluar_sintetico
```

Experimentos de outliers:

```cmd
python -m src.evaluacion.experimento_trasvases
python -m src.evaluacion.experimento_mixto
```

Interfaz:

```cmd
python -m streamlit run src\interfaz\app.py
```

Scripts de exploración del dato oficial (solo lectura, imprimen en pantalla):

```cmd
python src\exploracion\inspeccionar_excel.py
python src\exploracion\comparar_mesa_23026.py
```

El segundo compara el Excel con los valores de un acta corregida a mano según revisión documental, para una sola mesa (23026, Cayimbaya). Es un estudio de caso: no se generaliza, y una diferencia entre el Excel y el acta no demuestra fraude.

## Método

### Reglas aritméticas (`generar_alertas`)

| Regla | Niveles |
|---|---|
| Diferencia de suma (Votos Válidos frente a suma de partidos) | 1–2 Informativo, 3–20 Moderado, >20 Alto |
| Cero votos válidos | A (partidos suman votos) Alto; B (todo en cero) Moderado; C (solo blancos o nulos) Informativo |
| Votos superiores a inscritos | Alto si Válidos + Nulos > Inscritos; Moderado si solo excede contando blancos aparte |

Sobre el Excel oficial generan 4.062 alertas (3.688 actas).

### Regla estadística (`alertas_outliers_partido`)

Para cada acta y partido se calcula el porcentaje sobre Votos Válidos y se compara con la distribución de su mismo municipio y elección mediante un **puntaje z robusto** (mediana y MAD, factor 0,6745). Se marca si |z| > 3,5. Se omiten actas sin votos válidos, grupos con menos de 5 actas y grupos sin variación. Es una regla aparte: la interfaz une las tablas aritmética, de outliers y de calidad solo al mostrarlas.

### Reglas de calidad de datos (`calidad.py`)

Revisan la integridad del archivo, no los votos:

| Regla | Nivel |
|---|---|
| Valor no numérico en una columna de cantidades | Moderado |
| Valor negativo | Alto |
| Datos incompletos (cantidad vacía) | Informativo |

Sobre el Excel oficial generan 0 alertas. Se comprobó también que funcionan con un CSV temporal con tres celdas alteradas a propósito.

### Simulación de anomalías

Cuatro tipos, todos reproducibles con semilla y registrados en un archivo de registro:

- **Diferencia de suma:** suma una diferencia a Votos Válidos.
- **Cero votos válidos:** pone Votos Válidos en 0 en actas con votos de partidos.
- **Exceso sobre inscritos:** suma k al partido mayor y a Votos Válidos (la suma sigue cuadrando).
- **Trasvase de votos:** mueve votos entre partidos conservando todas las sumas. Solo es visible comparando con otras mesas.

## Resultados

Sobre datos oficiales sin alterar:

| Medida | Valor |
|---|---|
| Alertas aritméticas | 4.062 (3.688 actas) |
| Alertas de outliers (umbral 3,5) | 6.080 (5.191 actas, 7,62 %) |
| Alertas de calidad | 0 |
| Actas con alguna alerta | 8.571 |

**Dataset de 300 diferencias de suma** (100 por rango 1–2, 3–20, 21–60): VP 300, FP 0, FN 0, VN 64.152 sobre 64.452 actas evaluadas. Las 3.688 actas con alerta previa se excluyen de la matriz. Comparado con el original, difiere en exactamente 300 celdas, todas en Votos Válidos y coincidentes con el registro.

**Trasvases (300, 20 %–50 % del partido mayor), solo regla de outliers:**

| Umbral | Recall | Precisión |
|---|---|---|
| 2,5 | 0,637 | 0,927 |
| 3,5 | 0,567 | 0,983 |
| 5,0 | 0,527 | 0,988 |
| 7,0 | 0,473 | 1,000 |

**Dataset mixto (100 actas por tipo):**

| Tipo | Aritméticas | Outlier | Combinado |
|---|---|---|---|
| Cero votos válidos | 100 | 0 | 100 |
| Diferencia de suma | 100 | 7 | 100 |
| Exceso sobre inscritos | 100 | 1 | 100 |
| Trasvase de votos | 0 | 50 | 50 |

Recall combinado global: 0,875 (350 de 400).

## Limitaciones

1. Con reglas deterministas, el recall de las anomalías aritméticas es 100 % **por construcción**. No es un logro estadístico.
2. La precisión de los experimentos de outliers está inflada: las actas con alerta previa se excluyen de la matriz, y justo ahí se concentrarían los falsos positivos. La carga real de revisión es la tasa base (7,62 % de actas oficiales marcadas con umbral 3,5; unas 22 % con 2,5).
3. En municipios grandes, "atípico respecto al municipio" puede reflejar geografía (barrios urbanos y zonas rurales), no una anomalía. Grupos pequeños dan estadística poco fiable.
4. El recall combinado de 0,875 depende de la mezcla 25 % por tipo elegida por el equipo; no es una tasa general.
5. En el exceso sobre inscritos, k se construye a partir del margen: es el caso fácil.
6. El dataset de 300 diferencias no excluyó actas con outlier previo (27 de las plantadas ya estaban marcadas); el dataset mixto sí.
7. El filtro de aptitud para plantar diferencias sesga la muestra hacia mesas de menor participación y cambia el reparto por departamento.
8. En el sintético, las diferencias grandes son sobre todo negativas, a diferencia de los datos reales (85 % positivas).
9. Preguntas abiertas: asimetría positiva/negativa de las diferencias, ubicación de los blancos, concentración de actas vacías en Diputados Especiales.
10. La lista de las 13 columnas de cantidades está repetida en `limpiar.py`, `validaciones.py` y `calidad.py`. No se unificó para no tocar módulos ya probados.
11. Las reglas de calidad no encontraron nada en el dato oficial; su comportamiento con datos defectuosos solo se verificó con pruebas unitarias y un CSV temporal pequeño.

## Equipo

Hugo Gutierrez, Sebastian Matias Alba Ordoñez y Gabriel Santiago Rivero Rico.
