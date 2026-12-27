import pandas as pd
import numpy as np
from pathlib import Path


def analyze_otdr_file(file_path: str, step_threshold_db: float = 0.5) -> dict:
    path = Path(file_path)
    ext = path.suffix.lower()

    # قراءة الملف حسب امتداده مع دعم الفاصلة العشرية العربية/الأوروبية
    if ext == ".tsv":
        raw_df = pd.read_csv(path, sep="\t", header=None, dtype=str)
    elif ext == ".csv":
        raw_df = pd.read_csv(path, header=None, dtype=str)
    else:
        raise ValueError(f"صيغة غير مدعومة حالياً: {ext}")

    raw_df = raw_df.dropna(how="all").reset_index(drop=True)

    # فصل الأسطر النصية/الوصفية (مثل OLT_in, FR2_in) عن البيانات الرقمية
    metadata_rows = []
    numeric_rows = []

    for _, row in raw_df.iterrows():
        cells = [str(c).strip() for c in row.tolist() if pd.notna(c)]
        has_bracket_tag = any(c.startswith("[") or c.endswith("]") for c in cells)

        if has_bracket_tag:
            metadata_rows.append(cells)
            continue

        parsed = []
        for c in cells[:3]:
            normalized = c.replace(",", ".")
            try:
                parsed.append(float(normalized))
            except ValueError:
                parsed = []
                break

        if len(parsed) == 3:
            numeric_rows.append(parsed)

    if not numeric_rows:
        raise ValueError("لم يتم العثور على صفوف رقمية صالحة للتحليل.")

    df = pd.DataFrame(numeric_rows, columns=["distance_km", "flag", "power_db"])
    df = df.sort_values("distance_km").reset_index(drop=True)

    # حساب المسافة والتوهين
    start_dist = float(df["distance_km"].iloc[0])
    end_dist = float(df["distance_km"].iloc[-1])
    total_distance_km = max(0.0, end_dist - start_dist)

    start_power = float(df["power_db"].iloc[0])
    end_power = float(df["power_db"].iloc[-1])
    total_loss_db = start_power - end_power

    attenuation_db_per_km = (
        total_loss_db / total_distance_km if total_distance_km > 0 else 0.0
    )

    # كشف القفزات/الأعطال بقواعد رياضية بسيطة
    diffs = df["power_db"].diff().fillna(0.0)
    events = []

    for i in range(1, len(df)):
        delta = float(diffs.iloc[i])
        dist = float(df["distance_km"].iloc[i])

        if delta <= -step_threshold_db:
            event_type = "Reflective Fault / Break" if abs(delta) >= 2.0 else "Splice / Attenuation Drop"
            events.append({
                "distance_km": round(dist, 4),
                "delta_db": round(delta, 4),
                "event_type": event_type,
            })
        elif delta >= step_threshold_db:
            events.append({
                "distance_km": round(dist, 4),
                "delta_db": round(delta, 4),
                "event_type": "Reflectance Spike / Reflection",
            })

    # تصنيف الحالة العامة
    if any(e["event_type"] == "Reflective Fault / Break" for e in events):
        status = "Critical Fault"
    elif len(events) > 0:
        status = "Warning / Event Detected"
    else:
        status = "Normal"

    return {
        "filename": path.name,
        "points_count": len(df),
        "metadata_count": len(metadata_rows),
        "total_distance_km": round(total_distance_km, 4),
        "total_loss_db": round(total_loss_db, 4),
        "attenuation_db_per_km": round(attenuation_db_per_km, 4),
        "status": status,
        "events": events,
        "data": df,
    }


if __name__ == "__main__":
    sample_file = "1x8splitter_0.2dBpKm_922pts_(1-2-3-4).tsv"
    result = analyze_otdr_file(sample_file)
    print("الملف:", result["filename"])
    print("عدد النقاط:", result["points_count"])
    print("الأسطر الوصفية المفصولة:", result["metadata_count"])
    print("المسافة الكلية (km):", result["total_distance_km"])
    print("التوهين الكلي (dB):", result["total_loss_db"])
    print("معدل التوهين (dB/km):", result["attenuation_db_per_km"])
    print("الحالة:", result["status"])
    print("عدد الأحداث المكتشفة:", len(result["events"]))