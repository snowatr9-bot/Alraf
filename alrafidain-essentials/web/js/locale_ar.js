// Arabic translation table (centralised). Keys are the exact English strings passed to t().
// Engine observation/methodology/limitation texts are produced by the Python engines and stay English (shown only in Advanced mode, labelled).
// tests/test_ui_localization.py fails if any t("...") literal in web/js has no entry here.
const BASE = {
  "Overview": "نظرة عامة", "Analysis": "التحليل", "Output": "المخرجات", "System": "النظام", "Forensics": "الأدلة الجنائية",
  "Main Dashboard": "لوحة التحكم", "Investigations": "القضايا", "Evidence": "الأدلة", "Forensic Viewer": "عارض الأدلة", "Manipulation Lab": "مختبر التلاعب",
  "Camera Forensics": "تحليل الكاميرا", "Metadata Intelligence": "تحليل البيانات الوصفية", "Steganography Lab": "مختبر الإخفاء", "File Structure": "بنية الملف",
  "Comparison Lab": "مختبر المقارنة", "Visualization": "التصوير البصري", "Evidence Correlation": "ربط الأدلة", "AI Forensics": "الذكاء الاصطناعي الجنائي",
  "Report Generator": "مولّد التقارير", "Audit Log": "سجل التدقيق", "Settings": "الإعدادات", "Diagnostics": "التشخيص",
  "Dashboard": "لوحة التحكم", "investigations": "قضايا", "evidence items": "عناصر أدلة", "recorded analyses": "تحليلات مسجّلة", "jobs in progress": "مهام قيد التنفيذ",
  "Audit log integrity": "سلامة سجل التدقيق", "Engines available": "المحركات المتاحة", "Recent jobs": "المهام الأخيرة", "Missing external tools": "أدوات خارجية ناقصة",
  "Sign in": "تسجيل الدخول", "Username": "اسم المستخدم", "Password (≥10 characters)": "كلمة المرور (١٠ أحرف على الأقل)", "First run: create the administrator account.": "التشغيل الأول: أنشئ حساب المدير.",
  "Create admin & sign in": "إنشاء المدير والدخول", "Active investigation": "القضية النشطة", "— no investigation —": "— بلا قضية —", "loading…": "جارٍ التحميل…", "Error: ": "خطأ: ",
  "Report Generator ": "مولّد التقارير", "Investigation": "القضية", "Analyst notes": "ملاحظات المحلل", "Analyst notes (included verbatim)": "ملاحظات المحلل (تُدرج كما هي)",
  "Generate PDF": "إنشاء PDF", "Generate JSON": "إنشاء JSON", "Report language (PDF)": "لغة التقرير (PDF)", "Exports": "الصادرات", "Download": "تنزيل", "Generating…": "جارٍ الإنشاء…", "Created ": "تم إنشاء ",
  "Appearance and language": "المظهر واللغة", "Language": "اللغة", "Theme": "السمة", "Font": "الخط", "System": "النظام", "Light": "فاتح", "Dark": "داكن",
  "Saved in this browser only.": "تُحفظ في هذا المتصفح فقط.", "Session": "الجلسة", "Log out": "تسجيل الخروج", "Create user": "إنشاء مستخدم", "Create": "إنشاء",
  "Default (system UI)": "الافتراضي (خط النظام)", "Serif": "بخط مسنّن", "Monospace": "أحادي المسافة", "Arabic-friendly (Naskh/Tahoma)": "ملائم للعربية (نسخ/تاهوما)",
  "Evidence item": "عنصر الدليل", "Select evidence": "اختر دليلاً", "Layers (per engine)": "الطبقات (لكل محرك)", "Region inspection": "فحص المنطقة",
  "Click a box on the map to inspect it.": "انقر على مربع في الخريطة لفحصه.", "Export annotations (JSON)": "تصدير التعليقات (JSON)", "Clusters of overlapping regions": "مجموعات المناطق المتداخلة",
  "No overlapping regions from different engines.": "لا توجد مناطق متداخلة من محركات مختلفة.", "Engines without an informative result": "محركات بلا نتيجة مفيدة",
  "Engines not run on this evidence": "محركات لم تُشغَّل على هذا الدليل", "Stale (run on different bytes)": "قديمة (على بايتات مختلفة)", "no regions": "بلا مناطق", "regions": "مناطق",
  "This view places each engine's own findings side by side. It does not combine them into a score or verdict: overlap is a pointer for inspection, correlated engines are not independent evidence, and an engine that ran without flagging an area is shown as a conflict, not ignored.":
    "تعرض هذه الصفحة نتائج كل محرك جنباً إلى جنب دون دمجها في درجة أو حكم: التداخل مؤشر للفحص فقط، والمحركات المترابطة ليست أدلة مستقلة، والمحرك الذي حلّل المنطقة دون أن يُشير إليها يُعرض كتعارض ولا يُهمل.",
  "AI layers": "طبقات الذكاء الاصطناعي", "None available: no third-party AI detector is integrated. The experimental ML 'fusion' engine gives an image-level score only and has no map.": "لا يوجد: لم يُدمج أي كاشف ذكاء اصطناعي من جهة ثالثة. محرك «الدمج» التجريبي يعطي درجة للصورة كلها فقط ولا خريطة له.",
  "Candidate local AI models. All run (when integrated) on this machine only; nothing is uploaded. Switches are admin-only and audited. A model is 'ready' only with a validated adapter, an importable runtime and hash-verified weights.":
    "نماذج ذكاء اصطناعي محلية مرشّحة. ستعمل (عند دمجها) على هذا الجهاز فقط ولا يُرفع شيء. المفاتيح للمدير فقط وتُسجَّل في التدقيق. لا يكون النموذج «جاهزاً» إلا بمحوّل مُتحقَّق منه ومكتبة تشغيل قابلة للاستيراد وأوزان مُتحقَّق من تجزئتها.",
  "State": "الحالة", "Blockers": "العوائق", "Licence": "الترخيص", "Weights": "الأوزان", "Runtime": "بيئة التشغيل", "Enabled": "مفعّل", "Enable": "تفعيل", "Disable": "تعطيل",
  "not_integrated": "غير مدمج", "disabled": "معطّل", "runtime_unavailable": "بيئة التشغيل غير متاحة", "weights_unavailable": "الأوزان غير متاحة", "ready": "جاهز",
  "Findings are technical observations. 'No Anomaly Detected' is never proof of originality, and no authenticity score is computed. Most engines are classical (no trained parameters); the 'fusion' engine is an experimental machine-learning model and is labelled as such. No third-party AI detector is integrated in this build.":
    "النتائج ملاحظات تقنية. عبارة «لم يُكتشف شذوذ» ليست دليلاً على الأصالة ولا تُحسب أي درجة أصالة. معظم المحركات كلاسيكية (دون معاملات مُدرَّبة)؛ أما محرك «الدمج» فهو نموذج تعلّم آلي تجريبي ويُوسَم بذلك. لم يُدمج أي كاشف ذكاء اصطناعي من جهة ثالثة في هذا الإصدار.",
  "Type": "النوع", "Machine learning (experimental)": "تعلّم آلي (تجريبي)", "Classical": "كلاسيكي",
  "Skip to content": "تخطَّ إلى المحتوى", "Language: switch": "تبديل اللغة", "Navigation": "التنقل",
};

import { MORE } from "./locale_ar_more.js";
export const AR = { ...BASE, ...MORE };
