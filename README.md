<div dir="rtl">

# نظام فحص جودة زجاجات العطور على خط الإنتاج

منظومة متكاملة لأتمتة الفحص البصري لزجاجات العطور أثناء حركتها على خط الإنتاج، تقيس مستوى التعبئة واستقامة الغطاء والملصق باستخدام `OpenCV`، وترسل النتائج إلى خادم `FastAPI` مع تخزين دائم في `SQLite` وعرض لحظي تفاعلي عبر `Next.js`.

## الفكرة وسيناريو العمل

يعتمد الفحص اليدوي على خطوط التعبئة السريعة على جهد المراقب وقد يفوّت بعض العيوب المتكررة. يوفّر هذا النظام خط معالجة متكامل يبدأ من قراءة مصدر فيديو حقيقي أو سيناريوهات اختبارية عبر `vision-engine`، ويحسب القياسات الهندسية لكل زجاجة، ويحفظ لقطة مشروحة للزجاجات المرفوضة في `storage/defects`، ثم يرسل الأحداث إلى `FastAPI` الذي يراقب الأعطال المتتالية ويخزّن البيانات في `SQLite` لتعرضها لوحة `Next.js` فوراً مع التصفية والإحصاءات ومعاينة اللقطات.

## معايير الفحص والعتبات

- **نسبة التعبئة (`Fill Level`):** ضمن المجال `92.0%` إلى `98.0%` (`UNDERFILLED` / `OVERFILLED`).
- **زاوية الغطاء (`Cap Angle`):** لا تتجاوز `±3.0°` (`MISALIGNED_CAP`).
- **زاوية الملصق (`Label Angle`):** لا تتجاوز `±2.5°` (`MISALIGNED_LABEL`).
- **التنبيهات المتتالية:** رصد تكرار العطل نفسه لعدة زجاجات متتالية لتنبيه المشرفين.

## تقسيم المشروع

<div dir="ltr">

perfume-qc-platform/
├── docs/
│   ├── requirements.md
│   └── architecture.md
├── vision-engine/
│   ├── app/
│   │   ├── vision/
│   │   │   └── opencv_analyzer.py
│   │   └── main.py
│   └── tests/
├── backend-api/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── db.py
│   │   └── main.py
│   └── tests/
├── frontend-web/
│   ├── src/
│   │   ├── app/
│   │   │   └── page.tsx
│   │   ├── components/
│   │   └── lib/
│   └── package.json
├── storage/
│   ├── defects/
│   ├── samples/
│   └── qc_platform.db
└── README.md

</div>

- `vision-engine/`: قراءة الإطارات من الفيديو أو المصدر الافتراضي، تحليل القياسات عبر `OpenCV`، وحفظ لقطات العيوب في `storage/defects`.
- `backend-api/` (`FastAPI` + `SQLite`): استقبال نتائج الفحص، التحقق من البيانات، حفظ السجلات والتنبيهات في `storage/qc_platform.db`، وخدمة صور العيوب عبر `/defects`.
- `frontend-web/` (`Next.js` + `GSAP`): عرض المؤشرات اللحظية، إحصاءات العيوب، التصفية حسب الحالة ونوع العيب، ونافذة معاينة اللقطات.
- `docs/`: توثيق المتطلبات والمعمارية الهندسية للنظام.

## طريقة التشغيل

### 1. تشغيل خادم `FastAPI`
```bash
cd backend-api
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

## مخطط تدفق البيانات

<div dir="ltr">

```mermaid
flowchart LR
    subgraph Sources["مصادر الإدخال"]
        VID["ملف فيديو / كاميرا\n(QC_SOURCE_PATH)"]
        SIM["سيناريو افتراضي\n(BATCH-001)"]
    end

    subgraph Vision["محرك الرؤية (vision-engine)"]
        READ["قراءة الإطارات وتتبع الزجاجة\n(bottle_track_id)"]
        ANALYZE["تحليل OpenCV والعتبات\nالتعبئة 92%-98% | الغطاء <= 3.0° | الملصق <= 2.5°"]
        SNAP["حفظ لقطة عيب\nstorage/defects/*.jpg"]
    end

    subgraph Backend["الخادم الخلفي (backend-api / FastAPI)"]
        API_POST["POST /api/v1/inspections"]
        ALERT["مراقبة الأعطال المتتالية\nConsecutiveDefectMonitor"]
        STATIC["تقديم الصور الثابتة\nGET /defects/..."]
        API_GET["GET /api/v1/inspections\nGET /api/v1/alerts"]
    end

    subgraph Storage["التخزين الدائم"]
        DB[("SQLite\nstorage/qc_platform.db\ninspections + alerts")]
        DEF_DIR[("مجلد اللقطات\nstorage/defects")]
    end

    subgraph Frontend["الواجهة التفاعلية (frontend-web / Next.js)"]
        UI["لوحة التحكم (page.tsx)\nإحصاءات، تصفية، ومعاينة اللقطات"]
    end

    VID --> READ
    SIM --> READ
    READ --> ANALYZE
    ANALYZE -- "حالة REJECTED" --> SNAP
    SNAP --> DEF_DIR
    ANALYZE -- "حدث الفحص + مسار اللقطة" --> API_POST

    API_POST --> DB
    API_POST --> ALERT
    ALERT -- "تنبيه متكرر" --> DB

    UI -- "جلب السجلات والتنبيهات" --> API_GET
    API_GET --> DB
    UI -- "عرض صورة العيب" --> STATIC
    STATIC --> DEF_DIR