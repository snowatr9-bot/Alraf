// Plain-language help shown in Simple mode (and as tooltips/intros in Advanced mode). Pairs are [English, Arabic].
// Written to match what each engine really does (see the engine modules); nothing here claims more than the engine measures.
import { prefs } from "./i18n.js";

const pick = (pair) => (prefs.lang === "ar" ? pair[1] : pair[0]);

// n = plain name, d = what it checks, m = what a flag can mean (never "proof")
export const ENGINE_HELP = {
  ela: { n: ["Error level analysis (ELA)", "تحليل مستوى الخطأ (ELA)"],
    d: ["Re-saves the JPEG at a known quality and shows where the compression error differs from the rest of the picture.", "يعيد حفظ الصورة بجودة معروفة ويُظهر المواضع التي يختلف فيها خطأ الضغط عن بقية الصورة."],
    m: ["A flagged area compresses differently from its surroundings. Editing can cause this, but so can sharp edges and different textures.", "المنطقة المُعلَّمة تُضغط بشكل مختلف عن محيطها. قد يكون سبب ذلك تعديلاً، وقد يكون حواف حادة أو اختلاف الملمس."] },
  copy_move: { n: ["Copy-move detection", "كشف النسخ واللصق"],
    d: ["Looks for parts of the picture that were copied and pasted somewhere else in the same picture.", "يبحث عن أجزاء من الصورة نُسخت ولُصقت في موضع آخر من الصورة نفسها."],
    m: ["Two areas match closely. Repeating natural patterns (tiles, leaves, fabric) can also match, so look at the areas yourself.", "منطقتان متطابقتان تقريباً. الأنماط الطبيعية المتكررة (بلاط، أوراق، قماش) قد تتطابق أيضاً، لذا افحص المنطقتين بنفسك."] },
  splicing: { n: ["Splicing detection", "كشف التركيب"],
    d: ["Compares small tiles of the picture (sharpness, colour, compression traces, edges) to find areas that do not match the rest.", "يقارن مربعات صغيرة من الصورة (الحدة، اللون، آثار الضغط، الحواف) لإيجاد مناطق لا تتوافق مع بقيتها."],
    m: ["An area behaves differently from the rest. Pasted-in content can do this; so can a genuine object with different lighting or focus.", "منطقة تتصرف بشكل مختلف عن البقية. قد يكون محتوى ملصوقاً، وقد يكون جسماً حقيقياً بإضاءة أو تركيز مختلف."] },
  resampling: { n: ["Resizing and rotation traces", "آثار تغيير الحجم والتدوير"],
    d: ["Checks for the regular pixel pattern that stretching, shrinking or rotating a picture leaves behind.", "يفحص النمط المنتظم الذي يتركه تكبير الصورة أو تصغيرها أو تدويرها."],
    m: ["The picture, or part of it, was probably resized or rotated at some point. This is common and harmless on its own.", "من المرجّح أن الصورة أو جزءاً منها غُيّر حجمه أو دُوّر. هذا شائع ولا يدل بمفرده على شيء."] },
  double_jpeg: { n: ["Repeated JPEG compression", "تكرار ضغط JPEG"],
    d: ["Checks whether the picture was saved as JPEG more than once and whether parts have a different compression history.", "يفحص هل حُفظت الصورة بصيغة JPEG أكثر من مرة وهل لأجزاء منها تاريخ ضغط مختلف."],
    m: ["Repeated compression is normal (sharing, re-saving). It only matters when different parts of the picture have different histories.", "تكرار الضغط أمر طبيعي (المشاركة، إعادة الحفظ). ولا يهم إلا عندما يكون لأجزاء مختلفة من الصورة تاريخ مختلف."] },
  noise_residual: { n: ["Image noise consistency", "اتساق ضجيج الصورة"],
    d: ["Every camera adds a little noise. This checks whether the amount of noise is consistent across the whole picture.", "كل كاميرا تضيف قدراً من الضجيج. يفحص هذا هل مقدار الضجيج متسق في الصورة كلها."],
    m: ["One area has a different noise level. Editing or pasting can cause this; so can local blur or noise reduction.", "منطقة ذات مستوى ضجيج مختلف. قد يكون السبب تعديلاً أو لصقاً، وقد يكون تمويهاً موضعياً أو إزالة ضجيج."] },
  pixel_stats: { n: ["Pixel statistics", "إحصاءات البكسل"],
    d: ["Measures local detail, edges, focus and texture to show where the picture is unusually smooth or busy.", "يقيس التفاصيل المحلية والحواف والتركيز والملمس لإظهار الأماكن الناعمة أو المزدحمة بشكل غير معتاد."],
    m: ["These are supporting measurements. An unusual area is a place to look closer, not evidence by itself.", "هذه قياسات مساندة. المنطقة غير المعتادة موضع يستحق نظرة أدق وليست دليلاً بمفردها."] },
  cfa: { n: ["Camera colour-pattern check (CFA)", "فحص نمط ألوان الكاميرا (CFA)"],
    d: ["Most cameras record one colour per pixel and estimate the rest in a regular pattern. This checks that the pattern is intact.", "تسجّل معظم الكاميرات لوناً واحداً لكل بكسل وتقدّر البقية بنمط منتظم. يفحص هذا سلامة هذا النمط."],
    m: ["The pattern is missing or broken in an area. Editing or resizing can break it, and some images never had it (screenshots, scans).", "النمط غائب أو مكسور في منطقة. التعديل أو تغيير الحجم قد يكسره، وبعض الصور لم تحتوِه أصلاً (لقطات الشاشة، المسح الضوئي)."] },
  prnu: { n: ["Camera sensor fingerprint (PRNU)", "بصمة مستشعر الكاميرا (PRNU)"],
    d: ["Compares the picture with several reference photos from one camera to see whether the sensor noise pattern is consistent.", "يقارن الصورة بعدة صور مرجعية من كاميرا واحدة ليرى هل نمط ضجيج المستشعر متسق."],
    m: ["A match means 'consistent with these references'. It does not name a camera owner and can fail after heavy compression or editing.", "التطابق يعني «متسق مع هذه المراجع». لا يحدّد مالك الكاميرا وقد يفشل بعد ضغط شديد أو تعديل."] },
  metadata: { n: ["Metadata (EXIF and others)", "البيانات الوصفية (EXIF وغيرها)"],
    d: ["Reads the information stored inside the file: camera, software, dates, GPS and editing history, if present.", "يقرأ المعلومات المخزّنة داخل الملف: الكاميرا والبرنامج والتواريخ وGPS وسجل التعديل إن وُجدت."],
    m: ["Metadata is what the file claims, and it can be edited or removed. Missing metadata is common and proves nothing.", "البيانات الوصفية هي ما يدّعيه الملف، ويمكن تعديلها أو حذفها. غيابها شائع ولا يثبت شيئاً."] },
  steganography: { n: ["Hidden data check", "فحص البيانات المخفية"],
    d: ["Looks for signs that something was hidden inside the picture or appended to the file.", "يبحث عن علامات تدل على إخفاء شيء داخل الصورة أو إلحاقه بالملف."],
    m: ["A statistical or structural sign of hidden data. Noisy camera images can look like this without hiding anything.", "علامة إحصائية أو بنيوية على وجود بيانات مخفية. الصور الضوضائية قد تبدو هكذا دون إخفاء شيء."] },
  file_structure: { n: ["File structure check", "فحص بنية الملف"],
    d: ["Checks that the file is built the way its format requires and looks for extra, damaged or unusual parts.", "يتحقق من أن الملف مبني كما تتطلب صيغته ويبحث عن أجزاء زائدة أو تالفة أو غير معتادة."],
    m: ["The file contains something unusual. Many harmless programs write unusual structures, so it is a lead, not a verdict.", "يحتوي الملف على شيء غير معتاد. كثير من البرامج البريئة تكتب بنى غير معتادة، لذا هي مؤشر وليست حكماً."] },
  compare: { n: ["Compare two images", "مقارنة صورتين"],
    d: ["Measures how two images differ, after optionally aligning them.", "يقيس الفروق بين صورتين بعد محاذاتهما اختيارياً."],
    m: ["Shows where and by how much the images differ. It does not say which one is original.", "يُظهر أين وكم تختلف الصورتان. ولا يقول أيهما الأصلية."] },
  fusion: { n: ["Machine-learning combination (experimental)", "الدمج بالتعلّم الآلي (تجريبي)"],
    d: ["A trained model that looks at the measurements of several other tools together and gives one score for the whole picture.", "نموذج مُدرَّب ينظر إلى قياسات عدة أدوات أخرى معاً ويعطي درجة واحدة للصورة كلها."],
    m: ["Experimental. It was tested on one old dataset only, it cannot show where an edit is, and it did not detect AI-edited images in an outside test. Treat it as a weak hint.", "تجريبي. اختُبر على مجموعة بيانات قديمة واحدة فقط، ولا يحدد موضع التعديل، ولم يكتشف الصور المعدّلة بالذكاء الاصطناعي في اختبار خارجي. اعتبره تلميحاً ضعيفاً."] },
};

export const engineName = (id) => (ENGINE_HELP[id] ? pick(ENGINE_HELP[id].n) : id);
export const engineChecks = (id) => (ENGINE_HELP[id] ? pick(ENGINE_HELP[id].d) : "");
export const engineMeaning = (id) => (ENGINE_HELP[id] ? pick(ENGINE_HELP[id].m) : "");

// Per-status plain sentence for Simple mode. Never a verdict.
export const STATUS_PLAIN = {
  "Anomaly Detected": ["This tool found something unusual. It is a lead to look at, not proof of editing.", "وجدت هذه الأداة شيئاً غير معتاد. هو مؤشر يستحق الفحص وليس دليلاً على التعديل."],
  "No Anomaly Detected": ["This tool found nothing unusual. That does not prove the picture is original.", "لم تجد هذه الأداة شيئاً غير معتاد. هذا لا يثبت أن الصورة أصلية."],
  "Inconclusive": ["This tool could not reach a reliable result on this picture.", "لم تتمكن هذه الأداة من الوصول إلى نتيجة موثوقة على هذه الصورة."],
  "Analysis Failed": ["This tool could not finish. The other tools are not affected.", "لم تتمكن هذه الأداة من الإنهاء. بقية الأدوات غير متأثرة."],
  "Unsupported Input": ["This tool cannot analyse this kind of picture.", "لا تستطيع هذه الأداة تحليل هذا النوع من الصور."],
};
export const statusPlain = (s) => (STATUS_PLAIN[s] ? pick(STATUS_PLAIN[s]) : "");

// Short intro for every page: what it does, what to upload, what the result means.
export const PAGE_HELP = {
  dashboard: { what: ["A summary of your work and of the state of this installation.", "ملخص لعملك ولحالة هذا التثبيت."], upload: ["Nothing to upload here. Use “New Image Analysis” to start.", "لا شيء لرفعه هنا. استخدم «تحليل صورة جديدة» للبدء."], meaning: ["Warnings below are things worth knowing before you trust a result.", "التحذيرات أدناه أمور تستحق المعرفة قبل الوثوق بأي نتيجة."] },
  analyze: { what: ["Checks one picture with several tools and shows each tool’s result in plain language.", "يفحص صورة واحدة بعدة أدوات ويعرض نتيجة كل أداة بلغة مبسّطة."], upload: ["A photo (JPEG, PNG, TIFF, WebP…). The original is stored unchanged; the tools work on copies.", "صورة (JPEG أو PNG أو TIFF أو WebP…). يُخزَّن الأصل دون تغيير وتعمل الأدوات على نسخ."], meaning: ["Each tool reports separately. Rafidain does not give one “fake or real” answer; several tools that agree are stronger than one.", "تُبلغ كل أداة عن نتيجتها منفصلة. لا يعطي Rafidain إجابة واحدة «مزوّرة أو أصلية»؛ وتوافق عدة أدوات أقوى من أداة واحدة."] },
  aidetect: { what: ["The place for tools that judge whether a picture was made by AI.", "المكان المخصص للأدوات التي تحكم هل أُنشئت الصورة بالذكاء الاصطناعي."], upload: ["Not available yet: no AI-image detector is installed in this version.", "غير متاح بعد: لا يوجد كاشف لصور الذكاء الاصطناعي في هذا الإصدار."], meaning: ["Until one is installed and tested, Rafidain cannot say whether a picture is AI-generated.", "إلى أن يُثبَّت كاشف ويُختبر، لا يستطيع Rafidain القول هل الصورة مولَّدة بالذكاء الاصطناعي."] },
  manip: { what: ["Tools that look for editing inside a picture: copied parts, pasted parts, and areas with a different history.", "أدوات تبحث عن التعديل داخل الصورة: أجزاء منسوخة أو ملصوقة أو مناطق ذات تاريخ مختلف."], upload: ["A photo already added as evidence. JPEG photos give the most information.", "صورة مضافة مسبقاً كدليل. صور JPEG تعطي أكبر قدر من المعلومات."], meaning: ["A flag is a place to look at closely. It is not proof of editing.", "العلامة موضع يستحق الفحص الدقيق. وليست دليلاً على التعديل."] },
  camera: { what: ["Checks whether a picture is consistent with a particular camera’s sensor.", "يفحص هل الصورة متسقة مع مستشعر كاميرا معيّنة."], upload: ["The picture, plus at least five reference photos from the camera, all at the same resolution.", "الصورة، إضافة إلى خمس صور مرجعية على الأقل من الكاميرا بالدقة نفسها."], meaning: ["A match means “consistent with these references”, not “taken by this person”.", "التطابق يعني «متسق مع هذه المراجع» وليس «التقطها هذا الشخص»."] },
  history: { what: ["Tools that read a picture’s past: how often it was saved, resized, or processed, and what the file says about itself.", "أدوات تقرأ ماضي الصورة: كم مرة حُفظت أو غُيّر حجمها أو عولجت، وماذا يقول الملف عن نفسه."], upload: ["A photo already added as evidence.", "صورة مضافة مسبقاً كدليل."], meaning: ["Many harmless steps (sharing, saving) leave traces. A trace only matters together with other evidence.", "كثير من الخطوات البريئة (المشاركة، الحفظ) تترك آثاراً. والأثر لا يهم إلا مع أدلة أخرى."] },
  advanced: { what: ["Technical tools for analysts: zoomable viewer, bit planes, comparison, saved visuals, diagnostics.", "أدوات تقنية للمحللين: عارض قابل للتكبير، مستويات البت، المقارنة، المرئيات المحفوظة، التشخيص."], upload: ["Evidence already added.", "أدلة مضافة مسبقاً."], meaning: ["Switch to Advanced mode to see raw measurements next to every result.", "انتقل إلى الوضع المتقدم لرؤية القياسات الخام بجانب كل نتيجة."] },
  cases: { what: ["Cases group evidence. Every file is hashed when added and its handling is logged.", "تجمع القضايا الأدلة. يُحسب تجزئة كل ملف عند إضافته وتُسجَّل معالجته."], upload: ["Add images to a case; the original is never changed.", "أضف صوراً إلى قضية؛ لا يُغيَّر الأصل أبداً."], meaning: ["The audit log shows who did what. It is application-level, not a certified legal record.", "يُظهر سجل التدقيق من فعل ماذا. وهو على مستوى التطبيق وليس سجلاً قانونياً معتمداً."] },
  reports: { what: ["Builds a PDF or JSON report of a case’s stored results, in English or Arabic.", "ينشئ تقرير PDF أو JSON من نتائج قضية مخزّنة، بالإنجليزية أو العربية."], upload: ["Nothing to upload. Choose a case.", "لا شيء لرفعه. اختر قضية."], meaning: ["Reports contain only results that were actually produced, with limits and the machine-learning section labelled.", "تحتوي التقارير على نتائج أُنتجت فعلاً فقط، مع حدودها وقسم التعلّم الآلي موسوماً."] },
  assistant: { what: ["A helper that would explain results in plain language.", "مساعد يشرح النتائج بلغة مبسّطة."], upload: ["Not available yet.", "غير متاح بعد."], meaning: ["No assistant model is installed, so nothing is generated here.", "لا يوجد نموذج مساعد مثبّت، لذلك لا يُولَّد شيء هنا."] },
  models: { what: ["Shows which analysis models exist, which are installed, and how they were validated.", "يعرض أي نماذج التحليل موجودة وأيها مثبّت وكيف جرى التحقق منها."], upload: ["Nothing to upload.", "لا شيء لرفعه."], meaning: ["“Ready” means verified weights and a working runtime. Nothing is downloaded automatically.", "«جاهز» يعني أوزاناً موثّقة وبيئة تشغيل تعمل. لا يُنزَّل شيء تلقائياً."] },
  settings: { what: ["Language, theme, font and interface mode. Saved in this browser only.", "اللغة والسمة والخط ووضع الواجهة. تُحفظ في هذا المتصفح فقط."], upload: ["Nothing to upload.", "لا شيء لرفعه."], meaning: ["Changing these never changes any analysis result.", "تغيير هذه لا يغيّر أي نتيجة تحليل."] },
};
export const pageHelp = (id) => {
  const p = PAGE_HELP[id]; if (!p) return null;
  return { what: pick(p.what), upload: pick(p.upload), meaning: pick(p.meaning) };
};
