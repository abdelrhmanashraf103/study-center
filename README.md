# 🚀 Study Command Center — نسخة GitHub Pages + Firebase

تطبيق ويب مستقل، بتفتحه من أي موبايل أو كمبيوتر، وتقدر تنزّله بأيقونة زي أي تطبيق.
كل واحد بيدخل بحساب Google بتاعه، وكل اللي على اللوحة بيشوفوا تقدم بعض، ومحدش يقدر يعدّل غير تقدّمه.

---

## الجزء 1 — Firebase (قاعدة البيانات وتسجيل الدخول) ~10 دقايق

1. ادخل **https://console.firebase.google.com** ← **Create a project** ← اختار اسم (مثلًا `study-center`) ← اقفل Google Analytics ← **Create**.
2. **تسجيل الدخول:** من القائمة الجانبية: **Build ← Authentication ← Get started** ← اختار **Google** ← فعّل **Enable** ← اختار إيميلك في Support email ← **Save**.
3. **الدومين:** في نفس صفحة Authentication ← تبويب **Settings ← Authorized domains ← Add domain** ← اكتب: `abdelrhmanashraf103.github.io` (اسم المستخدم بتاعك على GitHub).
4. **قاعدة البيانات:** **Build ← Firestore Database ← Create database** ← اختار location قريب (مثلًا `eur3 (europe-west)`) ← **Start in production mode** ← **Create**.
5. **قواعد الأمان:** في Firestore ← تبويب **Rules** ← امسح الموجود والصق محتوى ملف `firestore.rules`
   ← **غيّر الإيميلين** لإيميلك وإيميل د. يارا (Gmail، بحروف صغيرة) ← **Publish**.
6. **الإعدادات:** اضغط ⚙️ ← **Project settings** ← تحت **Your apps** اضغط أيقونة الويب `</>` ← اكتب أي اسم ← **Register app**.
   هيظهرلك كود فيه `const firebaseConfig = { ... }` ← انسخ القيم دي وحطها مكان القيم اللي في ملف **`firebase-config.js`**.

## الجزء 2 — GitHub Pages ~5 دقايق

7. على GitHub اعمل **New repository** باسم `study-center` ← خليه **Public** ← **Create**.
8. اضغط **uploading an existing file** واسحب **كل الملفات والفولدرات** اللي هنا (ومعاهم `firebase-config.js` بعد ما عدّلته) ← **Commit changes**.
9. **Settings ← Pages** ← Source: **Deploy from a branch** ← Branch: **main** و **/(root)** ← **Save**.
10. بعد دقيقة أو اتنين الرابط هيبقى: `https://abdelrhmanashraf103.github.io/study-center/`

## الجزء 3 — الاستخدام

- افتح الرابط ← **الدخول بحساب Google** ← اعمل البروفايل بتاعك.
- ابعت الرابط لد. يارا (لازم يكون إيميلها مضاف في الخطوة 5).
- **تنزيله على الموبايل:**
  - Android (Chrome): زرار **Install app** فوق، أو ⋮ ← **Add to Home screen**.
  - iPhone (Safari): **Share ← Add to Home Screen**.
- **تنزيله على الكمبيوتر:** Chrome أو Edge ← أيقونة التثبيت في شريط العنوان، أو زرار **Install app**.

## الوظائف اليومية (Jobs)
- ملف `.github/workflows/jobs.yml` بيشغّل `scripts/fetch_jobs.py` كل يوم الساعة 6:30 الصبح بتوقيت القاهرة، وبيحدّث `jobs.json`.
- المصادر المجانية (من غير أي مفتاح): **Jobicy** و **Remotive** (وظائف عن بعد) و **Arbeitnow** (ألمانيا وأوروبا).
- **LinkedIn و Indeed و Glassdoor و Bayt ووظائف مصر:** عن طريق **JSearch** (بيجمع من Google for Jobs).
  1. اعمل حساب على rapidapi.com واشترك في خطة **Basic المجانية** لـ JSearch.
  2. انسخ الـ **X-RapidAPI-Key**.
  3. في الـ repo: **Settings ← Secrets and variables ← Actions ← New repository secret**، الاسم `RAPIDAPI_KEY` والقيمة المفتاح.
- أول مرة: **Actions ← Daily jobs ← Run workflow**.
- لو الـ workflow فشل في خطوة الحفظ: **Settings ← Actions ← General ← Workflow permissions ← Read and write** ← Save.

## الكورسات الخاصة (Courses)
- كل واحد يقدر يضيف كورسات من المكتبة، أو ينسخ كورس جاهز ويعدّل عليه، أو يعمل كورس جديد من شيت Excel/CSV.
- أعمدة الشيت: `Section | Topic | Lesson | Minutes | Type` (أو بالعربي: القسم | الموضوع | الدرس | المدة | النوع). زرار **Download template** بينزّل نموذج.

## قواعد Firestore
انسخ محتوى ملف `firestore.rules` كله، والصقه في **Firestore ← Rules** مكان القديم، واضغط **Publish**.
القواعد دي بتسمح بـ: السي في يقراه كل الزملاء، الشات (غرفة الفريق + شات خاص بين أي اتنين)، وإضافة زملاء من جوه البرنامج.

## لو عاوز تضيف زميل جديد
من البرنامج: **الأهداف ← دعوة شخص** ← اكتب الـ Gmail بتاعه ← **إضافة زميل** ← ابعتله الرابط (WhatsApp أو Email).

## لو حصلت مشكلة
| المشكلة | الحل |
|---|---|
| ظهر "محتاج إعداد" | ملف `firebase-config.js` لسه فيه القيم الافتراضية |
| الدخول بيقفل أو يدي `unauthorized-domain` | ضيف `abdelrhmanashraf103.github.io` في Authorized domains (خطوة 3) |
| "حساب Google ده مش مضاف" | الإيميل مش في `firestore.rules`، أو فيه حرف كابيتال |
| عدّلت الملفات ومش ظاهر | الموبايل بيحفظ نسخة؛ اقفل التطبيق وافتحه تاني |

## الملفات
- `index.html` — التطبيق كله (والمنهج جواه).
- `backend.js` — الربط مع Firebase.
- `firebase-config.js` — **الملف الوحيد اللي بتعدّله**.
- `firestore.rules` — قواعد الأمان (بتتلصق في Firebase، مش لازم على GitHub).
- `manifest.webmanifest` + `sw.js` + `icons/` — عشان يتنزّل كتطبيق ويشتغل من غير نت.
