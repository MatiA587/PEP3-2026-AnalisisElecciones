# Metodología de detección de anomalías — Bolivia 2019

## Alcance

Se utiliza exclusivamente el archivo oficial datos/actas_eg_2019.xlsx, hoja Data, filtrando País = Bolivia y Elección = Presidente y Vicepresidente. No se incorporan datos preliminares TREP ni se comparan dos sistemas.

La unidad de observación es el registro de una mesa. Las mesas están agrupadas territorialmente y no deben suponerse estadísticamente independientes.

## Controles

1. Integridad aritmética: compara Votos Válidos con la suma de las nueve organizaciones políticas.
2. Votos sobre inscritos: señala cuando Votos Válidos + Blancos + Nulos supera Inscritos. Un total inferior puede corresponder a abstención.
3. Valores negativos y datos faltantes: reporta campos numéricos incompletos o negativos.
4. Claves: informa identificadores incompletos y duplicados de País + Código Mesa + Elección.
5. Participación atípica: votos contabilizados / inscritos; regla IQR por departamento, con grupos de al menos ocho observaciones.
6. Distribución de votos atípica: proporción de cada partido sobre votos válidos; regla IQR por municipio, con grupos de al menos ocho mesas.

La regla IQR señala valores inferiores a Q1 − 1,5 × IQR o superiores a Q3 + 1,5 × IQR. Es una regla exploratoria para priorizar revisión, no un umbral de irregularidad. Si la dispersión del grupo es cero, no se marca por IQR.

## Niveles de revisión

- Prioridad alta de verificación: discrepancia aritmética, votos contabilizados superiores a inscritos, valores negativos o clave duplicada.
- Revisión contextual: campos numéricos faltantes, clave incompleta o comportamiento atípico según IQR.
- Sin alertas según las pruebas aplicadas: ninguna regla se activó. Esto no certifica que el acta sea correcta.

## Salidas

Al ejecutar python scripts/analisis_anomalias.py se generan:

- resultados/anomalias/actas_con_alertas.csv
- resultados/anomalias/resumen_anomalias.csv
- resultados/anomalias/alertas_por_departamento.csv

El panel se inicia con streamlit run scripts/dashboard.py desde la raíz del repositorio.

## Limitaciones

El Excel contiene resultados transcritos y no sustituye la imagen original de cada acta. Las alertas no permiten inferir intención, autoría ni fraude. La distribución de votos puede variar legítimamente entre municipios y mesas. Para confirmar un hallazgo se requiere cotejo documental con el acta original, metadatos oficiales y contexto pertinente.

El sistema no calcula una probabilidad de fraude ni clasifica actas como fraudulentas. Las categorías son niveles operativos de revisión de datos.
