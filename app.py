"""Auditoría Financiera - app Streamlit."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from auditoria import benford, datos, muestreo, pruebas, ratios, reporte

st.set_page_config(page_title="Auditoría Financiera", page_icon="🧾", layout="wide")
st.title("🧾 Auditoría Financiera")
st.caption("Pruebas sobre el libro diario, ley de Benford, muestreo, materialidad y razones financieras.")

# ---------------- Barra lateral: datos ----------------
with st.sidebar:
    st.header("1. Datos")
    fuente = st.radio("Fuente", ["Datos de ejemplo", "Subir archivo"])
    if fuente == "Datos de ejemplo":
        if st.button("Generar libro diario de ejemplo", use_container_width=True) or "df" not in st.session_state:
            st.session_state["df"] = datos.generar_ejemplo()
    else:
        up = st.file_uploader("CSV o Excel", type=["csv", "xlsx", "xls"])
        st.caption("Columnas: fecha, asiento, cuenta, debe, haber (opcional: descripcion, usuario).")
        if up is not None:
            try:
                st.session_state["df"] = datos.cargar_archivo(up)
            except Exception as e:
                st.error(str(e))
    st.divider()
    st.header("Parámetros")
    base_redondo = st.number_input("Redondo múltiplo de", 100, 100000, 1000, 100)
    hora_ini, hora_fin = st.slider("Horario laboral (h)", 0, 23, (7, 20))
    k_atipico = st.slider("Sensibilidad atípicos (k IQR)", 1.0, 3.0, 1.5, 0.1)

df = st.session_state.get("df")
if df is None:
    st.info("Carga un archivo o genera datos de ejemplo en la barra lateral.")
    st.stop()

tabs = st.tabs(["📂 Datos", "🎯 Materialidad", "🔎 Pruebas de asientos",
                "📊 Benford", "🎲 Muestreo", "➗ Razones", "📄 Informe"])

# ---------------- Datos ----------------
with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Líneas", f"{len(df):,}")
    c2.metric("Asientos", f"{df['asiento'].nunique():,}")
    c3.metric("Total debe", f"{df['debe'].sum():,.2f}")
    c4.metric("Total haber", f"{df['haber'].sum():,.2f}")
    st.dataframe(df, use_container_width=True, height=380)

# ---------------- Materialidad ----------------
with tabs[1]:
    st.subheader("Materialidad de planificación")
    c1, c2 = st.columns(2)
    base = c1.selectbox("Base de referencia", list(ratios.BASES))
    pct_def, ref = ratios.BASES[base]
    valor = c1.number_input(f"Valor de {base.lower()}", min_value=0.0, value=1_000_000.0, step=10_000.0)
    pct = c2.number_input("Porcentaje aplicado (%)", 0.1, 20.0, pct_def * 100, 0.1,
                          help=ref) / 100
    p_ej = c2.slider("Materialidad de ejecución (% de la global)", 50, 90, 75) / 100
    mat = ratios.materialidad(valor, pct, p_ej)
    st.session_state["mat"] = mat
    m1, m2, m3 = st.columns(3)
    m1.metric("Materialidad global", f"{mat['global']:,.2f}")
    m2.metric("Materialidad de ejecución", f"{mat['ejecucion']:,.2f}")
    m3.metric("Umbral de errores triviales (5 %)", f"{mat['trivial']:,.2f}")
    st.caption("Los porcentajes son referencias habituales; el auditor aplica su juicio profesional (NIA 320).")

# ---------------- Pruebas ----------------
NOMBRES = {"descuadrado": "Asientos descuadrados", "duplicado": "Posibles duplicados",
           "redondo": "Montos redondos", "fuera_horario": "Fuera de horario / fin de semana",
           "atipico": "Montos atípicos por cuenta", "huecos": "Huecos en numeración"}
with tabs[2]:
    res = pruebas.ejecutar_todas(df, base_redondo, hora_ini, hora_fin, k_atipico)
    st.session_state["res"] = res
    cols = st.columns(6)
    for col, (k, n) in zip(cols, NOMBRES.items()):
        col.metric(n, len(res[k]))
    riesgo = pruebas.puntaje_riesgo(df, res)
    st.session_state["riesgo"] = riesgo
    st.subheader("Asientos priorizados por riesgo")
    st.dataframe(riesgo, use_container_width=True, height=300)
    for k, n in NOMBRES.items():
        with st.expander(f"{n} ({len(res[k])})"):
            st.dataframe(res[k], use_container_width=True)

# ---------------- Benford ----------------
with tabs[3]:
    minimo = st.number_input("Monto mínimo a analizar", 0.0, 1e9, 10.0)
    try:
        t, r = benford.analizar(df, minimo=minimo)
        st.session_state["benford"] = (t, r)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("n", f"{r['n']:,}")
        c2.metric("MAD", f"{r['mad']:.4f}")
        c3.metric("Chi² (crít. 15,507)", f"{r['chi2']:.2f}")
        c4.metric("Conformidad", r["conformidad"])
        fig = go.Figure()
        fig.add_bar(x=t["digito"], y=t["observado"], name="Observado")
        fig.add_scatter(x=t["digito"], y=t["esperado"], name="Esperado (Benford)", mode="lines+markers")
        fig.update_layout(xaxis_title="Primer dígito", yaxis_title="Proporción", yaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(t.style.format({"observado": "{:.2%}", "esperado": "{:.2%}",
                                     "desviacion": "{:+.2%}", "z": "{:.2f}"}), use_container_width=True)
        st.caption("Umbrales MAD (Nigrini): ≤0,006 cercana · ≤0,012 aceptable · ≤0,015 marginal · >0,015 no conforme. "
                   "Una desviación no prueba fraude: indica dónde profundizar.")
    except ValueError as e:
        st.warning(str(e))

# ---------------- Muestreo ----------------
with tabs[4]:
    metodo = st.radio("Método", ["Unidad monetaria (MUS)", "Aleatorio simple"], horizontal=True)
    seed = st.number_input("Semilla (reproducibilidad)", 0, 99999, 2025)
    if metodo.startswith("Unidad"):
        total = float(df.loc[df["monto"] > 0, "monto"].sum())
        tol_def = st.session_state.get("mat", {}).get("ejecucion", total * 0.01) or total * 0.01
        c1, c2 = st.columns(2)
        tol = c1.number_input("Error tolerable", 1.0, value=float(tol_def))
        conf = c2.selectbox("Confianza", [0.90, 0.95, 0.99], index=1)
        n = muestreo.tamano_mus(total, tol, conf)
        st.write(f"Valor en libros: **{total:,.2f}** · Tamaño de muestra sugerido: **{n}**")
        n = st.number_input("Tamaño de muestra a extraer", 1, max(len(df), 1), min(n, len(df)))
        if st.button("Extraer muestra MUS"):
            m, intervalo = muestreo.mus(df, int(n), int(seed))
            st.session_state["muestra"] = (m, intervalo)
    else:
        n = st.number_input("Tamaño de muestra", 1, len(df), min(60, len(df)))
        if st.button("Extraer muestra aleatoria"):
            st.session_state["muestra"] = (muestreo.aleatorio(df, int(n), int(seed)), None)
    if "muestra" in st.session_state:
        m, intervalo = st.session_state["muestra"]
        if intervalo:
            st.write(f"Intervalo de muestreo: **{intervalo:,.2f}** · "
                     f"Partidas clave (100 %): **{int(m['partida_clave'].sum())}**")
        st.dataframe(m, use_container_width=True, height=300)
        if intervalo:
            st.subheader("Evaluación de errores encontrados")
            m2 = m.copy()
            m2["error"] = 0.0
            ed = st.data_editor(m2[["asiento", "cuenta", "monto", "partida_clave", "error"]],
                                disabled=["asiento", "cuenta", "monto", "partida_clave"], key="ed")
            proy = muestreo.proyectar_error(ed, intervalo)
            tolerable = st.session_state.get("mat", {}).get("ejecucion", 0)
            st.metric("Error proyectado", f"{proy:,.2f}")
            if tolerable:
                st.write("✅ Dentro del error tolerable" if proy <= tolerable
                         else "⚠️ Supera la materialidad de ejecución: ampliar pruebas / proponer ajuste.")

# ---------------- Razones ----------------
with tabs[5]:
    st.subheader("Procedimientos analíticos")
    campos = [("activo_corriente", "Activo corriente"), ("activo_total", "Activo total"),
              ("pasivo_corriente", "Pasivo corriente"), ("pasivo_total", "Pasivo total"),
              ("patrimonio", "Patrimonio"), ("inventarios", "Inventarios"),
              ("cuentas_cobrar", "Cuentas por cobrar"), ("ventas", "Ventas"),
              ("costo_ventas", "Costo de ventas"), ("utilidad_neta", "Utilidad neta")]
    ejemplo = dict(activo_corriente=450000, activo_total=1200000, pasivo_corriente=300000,
                   pasivo_total=700000, patrimonio=500000, inventarios=120000,
                   cuentas_cobrar=150000, ventas=2000000, costo_ventas=1400000, utilidad_neta=160000)
    cols = st.columns(5)
    vals = {k: cols[i % 5].number_input(lbl, value=float(ejemplo[k]), step=1000.0, key=f"r_{k}")
            for i, (k, lbl) in enumerate(campos)}
    tabla = ratios.calcular(vals)
    st.session_state["ratios"] = tabla
    st.dataframe(tabla.style.format({"Valor": "{:,.2f}"}), use_container_width=True)

# ---------------- Informe ----------------
with tabs[6]:
    st.subheader("Resumen y papeles de trabajo")
    res = st.session_state.get("res", {})
    riesgo = st.session_state.get("riesgo", pd.DataFrame())
    lineas = [f"- {n}: **{len(res[k])}**" for k, n in NOMBRES.items() if k in res]
    st.markdown("**Hallazgos de pruebas de asientos**\n\n" + "\n".join(lineas))
    if "benford" in st.session_state:
        st.markdown(f"**Benford:** {st.session_state['benford'][1]['conformidad']} "
                    f"(MAD = {st.session_state['benford'][1]['mad']:.4f})")
    hojas = {"Riesgo": riesgo}
    hojas.update({NOMBRES[k][:25]: res[k] for k in NOMBRES if k in res})
    if "benford" in st.session_state:
        hojas["Benford"] = st.session_state["benford"][0]
    if "muestra" in st.session_state:
        hojas["Muestra"] = st.session_state["muestra"][0]
    if "ratios" in st.session_state:
        hojas["Razones"] = st.session_state["ratios"]
    st.download_button("⬇️ Descargar papeles de trabajo (Excel)", reporte.a_excel(hojas),
                       "papeles_trabajo_auditoria.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.caption("Herramienta de apoyo con fines académicos; no sustituye el juicio profesional ni las NIA.")
