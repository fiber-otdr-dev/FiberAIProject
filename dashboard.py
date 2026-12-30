from pathlib import Path
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

from analyzer import analyze_otdr_file
from database import get_trace_events, list_traces, save_ai_prediction, save_analysis

API_URL = "http://127.0.0.1:8080/predict"
DEFAULT_SAMPLE = Path(__file__).resolve().parent / "1x8splitter_0.2dBpKm_922pts_(1-2-3-4).tsv"

st.set_page_config(page_title="FiberAI Unified Dashboard", layout="wide")
st.title("FiberAI Unified Dashboard — واجهة المهندس والفني")
st.caption("دمج المحاكاة والذكاء الاصطناعي (المهندس) مع تحليل ملفات OTDR والسجل (الفني)")


@st.cache_resource
def load_ai_model():
    model_path = Path(__file__).resolve().parent / "fiber_model.pkl"
    return joblib.load(model_path) if model_path.exists() else None


def simulate_trace(f_type: str, length: float, loc: float, seed: int = 42):
    rng = np.random.default_rng(seed)
    num_points = 1000
    distance = np.linspace(0, length, num_points)
    attenuation = 0.6 if f_type == "High Attenuation" else 0.2
    power = -attenuation * distance + rng.normal(0, 0.03, num_points)

    if f_type == "Splice Loss":
        power[distance >= loc] -= 1.5
    elif f_type == "Connector Loss":
        idx = (distance >= loc - 0.05) & (distance <= loc + 0.05)
        power[idx] += 3.0
        power[distance > loc + 0.05] -= 1.0
    elif f_type == "Fiber Break":
        power[distance >= loc] = -40.0

    avg_att = round(float(attenuation), 3)
    max_p = round(float(np.max(power)), 2)
    min_p = round(float(np.min(power)), 2)
    drop = round(float(max_p - min_p), 2)
    return distance, power, avg_att, max_p, min_p, drop


tab_engineer, tab_technician, tab_history = st.tabs([
    "واجهة المهندس (AI & Simulation)",
    "واجهة الفني (OTDR File Analysis)",
    "سجل الفحوصات (Database)",
])

# ---------------------------------------------------------
# 1) واجهة المهندس
# ---------------------------------------------------------
with tab_engineer:
    col_ctrl, col_out = st.columns([1, 2])

    with col_ctrl:
        st.subheader("إعدادات المحاكاة")
        fault_type = st.selectbox(
            "نوع العطل",
            ["Normal", "High Attenuation", "Connector Loss", "Splice Loss", "Fiber Break"],
        )
        fiber_length = st.slider("طول الكابل (km)", 1.0, 10.0, 5.0)
        fault_location = st.slider("موقع العطل (km)", 0.5, float(fiber_length), min(2.5, float(fiber_length)))
        seed = st.number_input("بذرة الضجيج (Seed)", min_value=0, max_value=9999, value=42)
        use_api = st.checkbox("إرسال الطلب إلى FastAPI (8080)", value=True)

    distance, power, avg_att, max_p, min_p, drop = simulate_trace(
        fault_type, float(fiber_length), float(fault_location), int(seed)
    )

    prediction = None
    estimated_loc = None
    source = "Local Model"

    if use_api:
        try:
            res = requests.post(
                API_URL,
                json={
                    "fault_type": fault_type,
                    "fiber_length": float(fiber_length),
                    "fault_location": float(fault_location),
                },
                timeout=4,
            )
            res.raise_for_status()
            payload = res.json()
            prediction = payload.get("predicted_fault")
            estimated_loc = payload.get("estimated_location_km")
            metrics = payload.get("metrics", {})
            avg_att = metrics.get("avg_attenuation", avg_att)
            max_p = metrics.get("max_power", max_p)
            min_p = metrics.get("min_power", min_p)
            drop = metrics.get("power_drop", drop)
            source = "FastAPI (127.0.0.1:8080)"
        except requests.RequestException:
            st.info("الـ API غير شغال حالياً؛ تم التبديل تلقائياً إلى النموذج المحلي.")

    if prediction is None:
        model = load_ai_model()
        if model is not None:
            X = pd.DataFrame(
                [[avg_att, max_p, min_p, drop]],
                columns=["avg_attenuation", "max_power", "min_power", "power_drop"],
            )
            prediction = model.predict(X)[0]
            estimated_loc = fault_location if prediction != "Normal" else None
        else:
            prediction = "Model Missing"

    with col_out:
        st.caption(f"المصدر: {source}")
        if prediction == "Normal":
            st.success(f"النتيجة: {prediction}")
        else:
            st.error(f"النتيجة: {prediction}")
            if estimated_loc is not None:
                st.warning(f"الموقع التقديري: {estimated_loc} km")

        fig, ax = plt.subplots(figsize=(8, 3.8))
        ax.plot(distance, power, label="Simulated OTDR")
        ax.set_xlabel("Distance (km)")
        ax.set_ylabel("Power (dB)")
        ax.grid(True)
        ax.legend()
        st.pyplot(fig)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Avg Attenuation", f"{avg_att} dB/km")
        m2.metric("Max Power", f"{max_p} dB")
        m3.metric("Min Power", f"{min_p} dB")
        m4.metric("Power Drop", f"{drop} dB")

# ---------------------------------------------------------
# 2) واجهة الفني
# ---------------------------------------------------------
with tab_technician:
    st.subheader("فحص ملف قياس OTDR (.tsv / .csv)")
    uploaded = st.file_uploader("ارفع ملف القياس", type=["tsv", "csv"])
    use_sample = st.button("استخدام ملف العينة الجاهز")

    target_path = None
    temp_file = Path(__file__).resolve().parent / "_uploaded_trace.tsv"

    if uploaded is not None:
        temp_file = Path(__file__).resolve().parent / f"_uploaded_{uploaded.name}"
        temp_file.write_bytes(uploaded.getvalue())
        target_path = str(temp_file)
    elif use_sample and DEFAULT_SAMPLE.exists():
        target_path = str(DEFAULT_SAMPLE)

    if target_path:
        try:
            result = analyze_otdr_file(target_path)
            trace_id = save_analysis(result)
            events = get_trace_events(trace_id)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Trace ID", f"#{trace_id}")
            c2.metric("Distance", f"{result['total_distance_km']} km")
            c3.metric("Attenuation", f"{result['attenuation_db_per_km']} dB/km")
            c4.metric("Status", result["status"])

            df_trace = result["data"]
            fig2, ax2 = plt.subplots(figsize=(8, 3.8))
            ax2.plot(df_trace["distance_km"], df_trace["power_db"], label=result["filename"])
            ax2.set_xlabel("Distance (km)")
            ax2.set_ylabel("Power (dB)")
            ax2.grid(True)
            ax2.legend()
            st.pyplot(fig2)

            st.write("**الأحداث المكتشفة:**")
            if events:
                st.dataframe(pd.DataFrame(events), use_container_width=True)
            else:
                st.write("لا توجد أحداث تتجاوز العتبة.")
        except Exception as exc:
            st.error(f"تعذر تحليل الملف: {exc}")

# ---------------------------------------------------------
# 3) سجل قاعدة البيانات
# ---------------------------------------------------------
with tab_history:
    st.subheader("السجل المحفوظ في otdr_diagnostics.db")
    if st.button("تحديث السجل"):
        st.rerun()

    traces = list_traces()
    if traces:
        st.dataframe(pd.DataFrame(traces), use_container_width=True)
    else:
        st.info("لا توجد سجلات محفوظة بعد.")