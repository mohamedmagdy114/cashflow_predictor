# cashflow_predictor

تطبيق ERPNext مخصص لتوقع التدفقات النقدية باستخدام Prophet.

## إعداد البيئة

1. افترض أنك تعمل داخل مجلد المشروع:
   ```powershell
   cd "d:\DATA SCIENCE\cashflow_predictor"
   ```
2. أنشئ بيئة افتراضية بايثون:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate
   ```
3. ثبّت المتطلبات:
   ```powershell
   pip install -r requirements.txt
   ```

## طريقة إضافة التطبيق إلى ERPNext Bench

1. انسخ المجلد `cashflow_predictor` إلى `bench/apps/` في بيئة ERPNext الخاصة بك.
2. من مجلد Bench الخاص بك شغّل:
   ```powershell
   bench --site <site-name> install-app cashflow_predictor
   ```
3. أعد تشغيل Bench:
   ```powershell
   bench restart
   ```

## استخدام الوظيفة

يمكن استدعاء الوظيفة `generate_cashflow_forecast` من سكربت Frappe أو من REST API بعد تسجيلها في `hooks.py`، وستقوم بجلب بيانات الدفعات والفواتير من ERPNext وتوليد توقع التدفق النقدي لأربعة أسابيع.
