import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

# 1. قراءة مجموعة البيانات
print("Loading dataset...")
df = pd.read_csv('fiber_dataset.csv')

# 2. تحديد الخصائص (Features) والهدف (Target)
X = df[['avg_attenuation', 'max_power', 'min_power', 'power_drop']]
y = df['fault_type']

# 3. تقسيم البيانات (80% تدريب - 20% اختبار)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 4. إنشاء وتدريب نموذج Random Forest
print("Training Random Forest AI Model...")
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# 5. اختبار دقة النموذج
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)

print("\n-------------------------------------------")
print(f"Model Accuracy: {accuracy * 100:.2f}%")
print("-------------------------------------------\n")

print("Detailed Classification Report:\n")
print(classification_report(y_test, y_pred))

# 6. حفظ النموذج المدرب
joblib.dump(model, 'fiber_model.pkl')
print("Model saved successfully as 'fiber_model.pkl'!")