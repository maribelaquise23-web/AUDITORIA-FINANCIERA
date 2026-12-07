# 🧾 Auditoría Financiera (Streamlit)

Aplicación web para apoyar un trabajo de auditoría financiera: pruebas sobre el libro diario,
ley de Benford, materialidad, muestreo (MUS y aleatorio), razones financieras y exportación
de papeles de trabajo a Excel.

## Módulos
| Pestaña | Qué hace |
|---|---|
| Datos | Carga CSV/Excel o genera un libro diario de ejemplo con anomalías sembradas |
| Materialidad | Materialidad global, de ejecución y umbral de errores triviales (NIA 320) |
| Pruebas de asientos | Descuadres, duplicados, montos redondos, fuera de horario, atípicos, huecos de numeración y ranking de riesgo |
| Benford | Primer dígito, MAD de Nigrini, chi-cuadrado y z por dígito |
| Muestreo | MUS (tamaño, partidas clave, proyección de error) y aleatorio simple |
| Razones | Liquidez, endeudamiento, rentabilidad y rotaciones |
| Informe | Resumen y descarga de papeles de trabajo en Excel |

## Formato del archivo de entrada
Columnas obligatorias: `fecha`, `asiento`, `cuenta`, `debe`, `haber`. Opcionales: `descripcion`, `usuario`.

## Ejecutar en local
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Subir a GitHub
```bash
git init
git add .
git commit -m "Auditoría financiera con Streamlit"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/auditoria-financiera-streamlit.git
git push -u origin main
```

## Desplegar gratis (Streamlit Community Cloud)
1. Entra a https://share.streamlit.io e inicia sesión con GitHub.
2. *New app* → elige el repositorio, rama `main`, archivo principal `app.py`.
3. *Deploy*.

## Pruebas
```bash
pytest -q tests
```

## Aviso
Herramienta de apoyo con fines académicos. Un resultado de Benford o una alerta de asiento
indica dónde profundizar, no prueba fraude, y no sustituye el juicio profesional ni las NIA.
