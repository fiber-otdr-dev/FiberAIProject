import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import joblib

# ضبط إعدادات الصفحة
st.set_page_config(page_title="Fiber Optic AI Simulator", layout="wide")

st.title("📡 AI-Based Fiber Optic Network Simulator & Fault Detection")
st.write("نظام محاكاة ذكي لشبكات الألياف الضوئية واكتشاف الأعطال باستخدام الذكاء الاصطناعي")

# 1. القائمة الجانبية لإدخال المعاملات
st.sidebar.header("⚙️ إعدادات المحاكاة")
fault_type = st.sidebar.selectbox(
    "اختر نوع العطل للمحاكاة:",
    ["Normal", "High Attenuation", "Connector Loss", "Splice Loss", "Fiber Break"]
)

fiber_length = st.sidebar.slider("طول الكابل (km):", 1.0, 10.0, 5.0)
fault_location = st.sidebar.slider("موقع العطل (km):", 0.5, fiber_length, 2.5)

# 2. تحميل نموذج الذكاء الاصطناعي
@st.cache_resource
def load_ai_model():
    return joblib.load('fiber_model.pkl')

model = load_ai_model()

# 3. توليد إشارة الـ OTDR بناءً على العطل المختار
num_points = 1000
distance = np.linspace(0, fiber_length, num_points)

if fault_type == "Normal":
    attenuation = 0.2
    power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
elif fault_type == "High Attenuation":
    attenuation = 0.6
    power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
elif fault_type == "Splice Loss":
    attenuation = 0.2
    power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
    power[distance >= fault_location] -= 1.5
elif fault_type == "Connector Loss":
    attenuation = 0.2
    power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
    idx = (distance >= fault_location - 0.05) & (distance <= fault_location + 0.05)
    power[idx] += 3.0
    power[distance > fault_location + 0.05] -= 1.0
elif fault_type == "Fiber Break":
    attenuation = 0.2
    power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
    power[distance >= fault_location] = -40.0

# 4. استخراج الـ Features واختبارها بالذكاء الاصطناعي
avg_attenuation = round(float(attenuation), 3)
max_power = round(float(np.max(power)), 2)
min_power = round(float(np.min(power)), 2)
power_drop = round(float(max_power - min_power), 2)

input_data = pd.DataFrame([[avg_attenuation, max_power, min_power, power_drop]],
                          columns=['avg_attenuation', 'max_power', 'min_power', 'power_drop'])

prediction = model.predict(input_data)[0]

# 5. عرض النتائج على الشاشة
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📊 OTDR Trace Signal")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(distance, power, color='blue', label='OTDR Power Trace')
    ax.set_xlabel("Distance (km)")
    ax.set_ylabel("Optical Power (dB)")
    ax.grid(True)
    ax.legend()
    st.pyplot(fig)

with col2:
    st.subheader("🤖 AI Diagnosis Result")
    
    if prediction == "Normal":
        st.success(f"Status: NORMAL ({prediction})")
    else:
        st.error(f"Status: FAULT DETECTED ({prediction})")
        st.warning(f"📍 Estimated Location: {fault_location} km")
        
    st.write("---")
    st.write("**Extracted Features:**")
    st.json({
        "Avg Attenuation (dB/km)": avg_attenuation,
        "Max Power (dB)": max_power,
        "Min Power (dB)": min_power,
        "Total Power Drop (dB)": power_drop
    })