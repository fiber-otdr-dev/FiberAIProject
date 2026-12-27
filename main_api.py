from fastapi import FastAPI
from pydantic import BaseModel
import numpy as np
import pandas as pd
import joblib

app = FastAPI(title="Fiber AI Mobile API")

# تحميل نموذج الذكاء الاصطناعي
model = joblib.load('fiber_model.pkl')

class FiberRequest(BaseModel):
    fault_type: str
    fiber_length: float
    fault_location: float

@app.post("/predict")
def predict_fault(req: FiberRequest):
    num_points = 1000
    distance = np.linspace(0, req.fiber_length, num_points)
    
    # تحديد التوهين وإشارة Power بناءً على العطل
    if req.fault_type == "Normal":
        attenuation = 0.2
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
    elif req.fault_type == "High Attenuation":
        attenuation = 0.6
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
    elif req.fault_type == "Splice Loss":
        attenuation = 0.2
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
        power[distance >= req.fault_location] -= 1.5
    elif req.fault_type == "Connector Loss":
        attenuation = 0.2
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
        idx = (distance >= req.fault_location - 0.05) & (distance <= req.fault_location + 0.05)
        power[idx] += 3.0
        power[distance > req.fault_location + 0.05] -= 1.0
    elif req.fault_type == "Fiber Break":
        attenuation = 0.2
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)
        power[distance >= req.fault_location] = -40.0
    else:
        attenuation = 0.2
        power = -attenuation * distance + np.random.normal(0, 0.03, num_points)

    # استخراج الخصائص
    avg_attenuation = round(float(attenuation), 3)
    max_power = round(float(np.max(power)), 2)
    min_power = round(float(np.min(power)), 2)
    power_drop = round(float(max_power - min_power), 2)

    input_data = pd.DataFrame([[avg_attenuation, max_power, min_power, power_drop]],
                              columns=['avg_attenuation', 'max_power', 'min_power', 'power_drop'])

    ai_prediction = model.predict(input_data)[0]

    return {
        "status": "success",
        "predicted_fault": ai_prediction,
        "estimated_location_km": req.fault_location if ai_prediction != "Normal" else None,
        "metrics": {
            "avg_attenuation": avg_attenuation,
            "max_power": max_power,
            "min_power": min_power,
            "power_drop": power_drop
        }
    }

# السطر الذي يقفل الملف ويحدد المنفذ 8080
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)