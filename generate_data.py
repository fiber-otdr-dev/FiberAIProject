import numpy as np
import pandas as pd

def generate_otdr_dataset(num_samples=1000):
    dataset = []
    
    # قائمة بأسماء الحالات الـ 5
    fault_types = ['Normal', 'High Attenuation', 'Splice Loss', 'Connector Loss', 'Fiber Break']
    
    for i in range(num_samples):
        # اختيار نوع العطل عشوائياً
        fault = np.random.choice(fault_types)
        
        fiber_length = 5.0
        num_points = 500
        distance = np.linspace(0, fiber_length, num_points)
        
        # الإعدادات الافتراضية
        attenuation = np.random.uniform(0.18, 0.22)  # توهين طبيعي قريب من 0.2
        location = 0.0
        loss_amount = 0.0
        
        # 1. حالة الكابل السليم
        if fault == 'Normal':
            power = -attenuation * distance
            
        # 2. حالة التوهين المرتفع
        elif fault == 'High Attenuation':
            attenuation = np.random.uniform(0.4, 0.8) # توهين عالي عشوائي
            power = -attenuation * distance
            
        # 3. حالة ضياع اللحام (Splice)
        elif fault == 'Splice Loss':
            location = np.random.uniform(1.0, 4.0) # موقع عشوائي للعطل
            loss_amount = np.random.uniform(0.5, 2.0) # مقدار ضياع عشوائي
            power = -attenuation * distance
            power[distance >= location] -= loss_amount
            
        # 4. حالة وصلة الكونكتر (Connector)
        elif fault == 'Connector Loss':
            location = np.random.uniform(1.0, 4.0)
            loss_amount = np.random.uniform(0.8, 2.5)
            power = -attenuation * distance
            # إضافة الانعكاس والضياع
            peak_mask = (distance >= location - 0.05) & (distance <= location + 0.05)
            power[peak_mask] += np.random.uniform(2.0, 4.0)
            power[distance > location + 0.05] -= loss_amount
            
        # 5. حالة القطع (Fiber Break)
        elif fault == 'Fiber Break':
            location = np.random.uniform(1.0, 4.0)
            power = -attenuation * distance
            power[distance >= location] = -40.0
            
        # إضافة ضجيج عشوائي للإشارة
        noise = np.random.normal(0, 0.03, num_points)
        power = power + noise
        
        # تخزين العينة في القائمة
        sample_data = {
            'sample_id': i + 1,
            'fault_type': fault,
            'location_km': round(location, 2),
            'avg_attenuation': round(attenuation, 3),
            'max_power': round(float(np.max(power)), 2),
            'min_power': round(float(np.min(power)), 2),
            'power_drop': round(float(np.max(power) - np.min(power)), 2)
        }
        dataset.append(sample_data)
        
    # تحويل البيانات إلى جدول Pandas وحفظه كملف CSV
    df = pd.DataFrame(dataset)
    df.to_csv('fiber_dataset.csv', index=False)
    print(f"Done! Successfully generated {num_samples} samples and saved to 'fiber_dataset.csv'.")

# تشغيل التوليد عند استدعاء الملف
generate_