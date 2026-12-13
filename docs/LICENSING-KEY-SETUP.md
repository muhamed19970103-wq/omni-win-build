# مفتاح الترخيص — اللي محمد بيعمله بنفسه

البوابة في `src/omni/commercial/activation.py` بتقرا المفاتيح العامة من
`src/omni/commercial/trusted_keys/*.pub` **جوه البناء**. المجلد ده **فاضي في الريبو
عن قصد**: المفتاح العام بتاع الإنتاج بيتحط هنا مرة واحدة، والمفتاح الخاص **مش**
بيتحط في الريبو ولا في الشات ولا في أي ملف بيدخل الريبو.

## ١) ولّد الزوج (على جهازك، مرة واحدة)

```bash
python - <<'PY'
from omni.licensing import generate_keypair
private_pem, public_pem = generate_keypair()
open("private.pem", "wb").write(private_pem)   # ده اللي بيتحفظ في الخزنة
open("public.pem", "wb").write(public_pem)     # ده اللي بيتحط في الريبو
PY
```

## ٢) احفظ المفتاح الخاص في الخزنة

`private.pem` بيتنقل لمكان آمن (خزنة/1Password) وبيتمسح من جهاز الشغل. اللي
بيوقّع التراخيص محتاجه، والبناء **مش** محتاجه.

## ٣) حط المفتاح العام في الريبو باسم رقمه

```bash
cp public.pem "src/omni/commercial/trusted_keys/vendor-2026.pub"
```

الاسم (بدون `.pub`) هو `key_id` اللي الترخيص بيشاور عليه. أي مفتاح تاني في
المجلد بيبقى صالح في نفس الوقت (تدوير)، ولو مفتاح اتسرق بيتضاف لقائمة إلغاء
موقّعة (`mint_revocation`).

## ٤) اتأكد إن البناء بقى شايفه

```bash
python -c "from omni.commercial.activation import trusted_key_count; print(trusted_key_count())"
```

لازم يطبع `1` أو أكتر. لو طبع `0` يبقى الملف مش في المكان الصح.

## اللي **مش** مسموح

- مفتاح في `<state>/keys` عند المستخدم: الباب ده اتقفل (DF-254). بيتفتح للتطوير
  بس بمتغير `OMNI_DEV_LICENSING=1`، وعليه تست.
- مفتاح إنتاج في `tests/fixtures` أو في أي تست: كل تست بيولّد مفتاحه بنفسه.

## الحالة دلوقتي

مفيش مفتاح مشحون، فمفيش عميل يقدر يفعّل ترخيص مدفوع (DF-61 وDF-254). لحد ما
المفتاح يتحط، البرنامج بيفضل على `licence=open`.
