# Perfume Bottle Visual Quality Control Platform (`perfume-qc-platform`)

An end-to-end automated visual quality control system for perfume production lines. The platform measures bottle fill level, cap alignment, and label angle using **OpenCV**, sends inspection events to a **FastAPI** backend with persistent storage in **SQLite**, and provides real-time monitoring through an interactive **Next.js** dashboard.

## Idea & Workflow

Manual inspection on high-speed filling lines relies heavily on operator attention and can miss recurring defects. This system provides an end-to-end pipeline starting from a video feed or simulated test scenarios in `vision-engine`, computing geometric measurements for each bottle, saving annotated snapshots of rejected bottles in `storage/defects`, sending events to **FastAPI** to monitor consecutive defects and persist records in **SQLite**, and displaying live analytics, filtering, statistics, and snapshot previews in **Next.js**.

## Inspection Criteria & Thresholds

- **Fill Level:** Within `92.0%` to `98.0%` (`UNDERFILLED` / `OVERFILLED`).
- **Cap Angle:** Within `±3.0°` (`MISALIGNED_CAP`).
- **Label Angle:** Within `±2.5°` (`MISALIGNED_LABEL`).
- **Consecutive Alerts:** Tracks repeated occurrences of the same defect across consecutive bottles to alert supervisors.

## Project Structure

```text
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
<div dir="rtl">
vision-engine/: Reads frames from a video source or simulated default scenario, analyzes measurements via OpenCV, and saves defect snapshots to storage/defects.

backend-api/ (FastAPI + SQLite): Receives inspection results, validates payloads, persists records and alerts in storage/qc_platform.db, and serves defect images via /defects.

frontend-web/ (Next.js + GSAP): Displays real-time KPIs, defect statistics, status and defect-type filtering, and a snapshot preview modal.

docs/: System requirements and architectural documentation.

Running the Backend
Start the FastAPI server:

Bash
cd backend-api
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
Data Flow Diagram
Mermaid
flowchart LR
    subgraph Sources["Input Sources"]
        VID["Video File / Camera\n(QC_SOURCE_PATH)"]
        SIM["Simulated Scenario\n(BATCH-001)"]
    end

    subgraph Vision["Vision Engine (vision-engine)"]
        READ["Frame Acquisition & Bottle Tracking\n(bottle_track_id)"]
        ANALYZE["OpenCV Analysis & Thresholds\nFill 92%-98% | Cap <= 3.0° | Label <= 2.5°"]
        SNAP["Save Defect Snapshot\nstorage/defects/*.jpg"]
    end

    subgraph Backend["Backend API (backend-api / FastAPI)"]
        API_POST["POST /api/v1/inspections"]
        ALERT["Consecutive Defect Monitoring\nConsecutiveDefectMonitor"]
        STATIC["Serve Static Images\nGET /defects/..."]
        API_GET["GET /api/v1/inspections\nGET /api/v1/alerts"]
    end

    subgraph Storage["Persistent Storage"]
        DB[("SQLite\nstorage/qc_platform.db\ninspections + alerts")]
        DEF_DIR[("Snapshots Directory\nstorage/defects")]
    end

    subgraph Frontend["Interactive UI (frontend-web / Next.js)"]
        UI["Dashboard (page.tsx)\nStats, Filtering & Snapshot Preview"]
    end

    VID --> READ
    SIM --> READ
    READ --> ANALYZE
    ANALYZE -- "REJECTED status" --> SNAP
    SNAP --> DEF_DIR
    ANALYZE -- "Inspection event + snapshot path" --> API_POST
    API_POST --> DB
    API_POST --> ALERT
    ALERT -- "Consecutive alert" --> DB
    UI -- "Fetch records & alerts" --> API_GET
    API_GET --> DB
    UI -- "Load defect image" --> STATIC
    STATIC --> DEF_DIR
Customization, Services & Opportunities
This project serves as a modular engineering foundation adaptable to production-line needs or broader software systems, and is open for customization requests, freelance work, or technical collaboration.

What Can Be Customized & Implemented
Visual Inspection Customization (OpenCV): Adjust thresholds and measurements, add new checks for different bottle geometries or products, and tune calibration for camera angle, lighting, and line speed.

Backend & Integration (FastAPI + SQLite): Add API endpoints, customize alert rules or batch reports, and integrate with additional systems or databases.

Dashboard Development (Next.js): Add metrics, reports, or review views tailored to supervisors and operations teams.

Testing & Calibration: Evaluate on sample videos or real operating environments and document deployment and handover workflows.

Readiness Note
This version provides an extensible foundation for testing and development; deploying it on an active production line requires practical calibration for the specific camera setup, lighting, and workflow.

Contact & Inquiries
For customization inquiries, software collaboration, or opportunities, get in touch via:

GitHub: ahmad10mohammdtr-oss

Instagram: z2_ax1

WhatsApp: +963 985422438

"Translate to ARBIC"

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

    ## الخدمات والتخصيص وفرص العمل

تُعدّ هذه المنظومة نواةً برمجية قابلة للتطوير والتخصيص حسب متطلبات خطوط الإنتاج أو المشاريع البرمجية المتكاملة، ومتاحة لطلبات التخصيص أو فرص العمل والتعاون التقني.

### ما يمكن تخصيصه وتنفيذه
- **تخصيص الفحص البصري (`OpenCV`):** تعديل العتبات والقياسات أو إضافة فحوصات جديدة لتناسب أشكال عبوات أو منتجات أخرى، وضبط المعايرة بحسب زاوية الكاميرا والإضاءة وسرعة الخط.
- **تطوير الخلفية والربط (`FastAPI` + `SQLite`):** إضافة نقاط ربط جديدة، وتخصيص قواعد التنبيهات أو تقارير الدفعات، أو الربط مع أنظمة وقواعد بيانات إضافية.
- **تطوير لوحة التحكم (`Next.js`):** إضافة مؤشرات أو تقارير أو شاشات مراجعة جديدة تناسب سير عمل المشرفين أو فريق التشغيل.
- **التجربة والمعايرة:** اختبار النظام على عينات فيديو أو بيئات عمل فعلية وتوضيح آلية التشغيل والتسليم.

### ملاحظة حول جاهزية النسخة الحالية
تمثل هذه النسخة أساساً برمجياً قابلاً للتوسع والاختبار، ويتطلب اعتمادها في بيئة إنتاج فعلية معايرةً عملية على الكاميرا والإضاءة وخط العمل الخاص بكل جهة.

### للتواصل وطلب التخصيص أو فرص العمل
للاستفسار عن تخصيص المنظومة أو مناقشة فرص العمل والتعاون البرمجي، يمكنك التواصل عبر:
- **GitHub:** [ahmad10mohammdtr-oss](https://github.com/ahmad10mohammdtr-oss)
- **Instagram:**(https://instagram.com/z2_ax1)
- **WhatsApp:**(https://wa.me/+963 985422438)
