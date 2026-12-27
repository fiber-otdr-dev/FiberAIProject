import numpy as np
import matplotlib.pyplot as plt

# 1. الإعدادات العامة
fiber_length = 5.0
num_points = 1000
distance = np.linspace(0, fiber_length, num_points)

# 2. إنشاء الحالات الـ 5 المختلفة
# الحالة 1: Normal (سليم)
normal_power = -0.2 * distance + np.random.normal(0, 0.03, num_points)

# الحالة 2: High Attenuation (توهين مرتفع 0.6 بدلاً من 0.2)
high_attenuation_power = -0.6 * distance + np.random.normal(0, 0.03, num_points)

# الحالة 3: Splice Loss (ضياع لحام عند 2 كم بمقدار 1.5 dB)
splice_power = -0.2 * distance + np.random.normal(0, 0.03, num_points)
splice_power[distance >= 2.0] -= 1.5

# الحالة 4: Connector Loss (انعكاس ثم ضياع عند 2 كم)
connector_power = -0.2 * distance + np.random.normal(0, 0.03, num_points)
# إضافة قفزة انعكاس (Peak) عند الكيلومتر 2
connector_power[(distance >= 1.95) & (distance <= 2.05)] += 3.0
connector_power[distance > 2.05] -= 1.0

# الحالة 5: Fiber Break (قطع كامل عند 3 كم)
break_power = -0.2 * distance + np.random.normal(0, 0.03, num_points)
break_power[distance >= 3.0] = -40.0

# 3. رسم الحالات الخمس لمقارنتها
plt.figure(figsize=(10, 6))
plt.plot(distance, normal_power, label='1. Normal Fiber', color='green')
plt.plot(distance, high_attenuation_power, label='2. High Attenuation', color='orange')
plt.plot(distance, splice_power, label='3. Splice Loss (at 2km)', color='purple')
plt.plot(distance, connector_power, label='4. Connector Loss (at 2km)', color='blue')
plt.plot(distance, break_power, label='5. Fiber Break (at 3km)', color='red')

plt.title("Comparison of 5 Fiber Optic Network States")
plt.xlabel("Distance (km)")
plt.ylabel("Optical Power (dB)")
plt.grid(True)
plt.legend()

plt.show()

