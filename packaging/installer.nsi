; NSIS installer for OmniAnalyzer.
; Build after PyInstaller has produced dist\OmniAnalyzer\:
;   makensis /INPUTCHARSET UTF8 "/DVERSION=<version>" packaging\installer.nsi
; /INPUTCHARSET UTF8 لازم: الملف ده UTF-8 بلا BOM، ومن غيره makensis بيقراه
; بكوپة ويندوز والنص العربي بيتحول لبايتات مقلوبة (DF-304).
; Output: dist\OmniAnalyzer-Setup-<version>.exe

Unicode true
!define APPNAME "OmniAnalyzer"
; build-win.ps1 passes /DVERSION= from src/omni/__init__.py, so the setup file
; and the program cannot disagree about what version they are. The value below
; is the fallback for a hand-run makensis, and tests/test_packaging_completeness
; fails when it drifts from __version__.
!ifndef VERSION
  !define VERSION "0.1.54"
!endif
!define PUBLISHER "Muhamed Shedeed"
!define EXENAME "OmniAnalyzer.exe"

Name "${APPNAME} ${VERSION}"
OutFile "..\dist\OmniAnalyzer-Setup-${VERSION}.exe"
InstallDir "$PROGRAMFILES64\${APPNAME}"
InstallDirRegKey HKLM "Software\${APPNAME}" "InstallDir"
RequestExecutionLevel admin
SetCompressor /SOLID lzma

; الصفحات بلغة العميل: النسخة دي كانت بتفتح «Next / Install / Cancel» إنجليزي
; على برنامج عربي (DF-194). MUI2 مع ملف لغة NSIS العربي، والاتجاه من اليمين
; لليسار بيجي مع اللغة نفسها.
!include "MUI2.nsh"
; GetParameters/GetOptions لقراءة /LANG= من سطر الأوامر (تحت في .onInit).
!include "FileFunc.nsh"
!define MUI_ABORTWARNING

!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Arabic"
!insertmacro MUI_LANGUAGE "English"

; شاشة اختيار اللغة لازم تتحط **بعد** `MUI_LANGUAGE`: makensis بيبني قايمة
; اللغات في الماكرو ده، ولو `.onInit` اتعرف قبله بيطلع تحذيرين
; («MUI_LANGDLL_DISPLAY should only be used after inserting the MUI_LANGUAGE
; macro(s)» و«unknown variable/constant {MUI_LANGDLL_LANGUAGES_CP}») وشاشة
; اختيار اللغة بتطلع بقايمة فاضية (رن 52277533084، ٠.١.٤٦).
Function .onInit
  ; اللغة بتتاخد من ويندوز، والشاشة دي بتسمح بتغييرها قبل أي خطوة.
  !insertmacro MUI_LANGDLL_DISPLAY
  ; NSIS نفسه ماعندهوش خيار لغة على سطر الأوامر — الرسمي /S و/NCRC و/D وبس —
  ; فالتثبيت الصامت بياخد لغة ويندوز وخلاص. بنقرا /LANG= هنا عشان النشر
  ; الصامت يقدر يطلب العربي، وعشان الرن يثبت إن النص العربي اتنفّذ فعلًا بدل
  ; ما الدليل يبقى مجرد «makensis ماشتكاش».
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/LANG=" $R1
  IfErrors omni_lang_done
  StrCmp $R1 "1025" omni_lang_ar
  StrCmp $R1 "ar" omni_lang_ar
  StrCmp $R1 "1033" omni_lang_en
  StrCmp $R1 "en" omni_lang_en
  Goto omni_lang_done
  omni_lang_ar:
    StrCpy $LANGUAGE 1025
    Goto omni_lang_done
  omni_lang_en:
    StrCpy $LANGUAGE 1033
  omni_lang_done:
FunctionEnd

; نصوص بتظهر في «البرامج والمميزات» وفي عنوان المثبّت.
; المثبّت عربي وإنجليزي (P18-02): العربي الأول فهو الافتراضي على ويندوز عربي،
; والإنجليزي بيجي على ويندوز إنجليزي، وفيه شاشة اختيار لغة في الأول.
; مكانها **بعد** `MUI_LANGUAGE`: makensis بيرفض `LangString` للغة لسه ما اتحمّلتش
; وبيرجّع تحذير 7025 ويحط النص على الإنجليزية (1033) — وده اللي حصل في 0.1.45
; (تلات تحذيرات 7025 على السطور ٢١–٢٣)، فالنص العربي ما كانش في الملف أصلًا.
LangString INSTALL_SECTION ${LANG_ARABIC} "تثبيت OmniAnalyzer"
LangString UNINSTALL_SECTION ${LANG_ARABIC} "إزالة OmniAnalyzer"
LangString APP_DESCRIPTION ${LANG_ARABIC} "منصة تحليل بيانات للمحاسبين والمحللين"
LangString INSTALL_SECTION ${LANG_ENGLISH} "Install OmniAnalyzer"
LangString UNINSTALL_SECTION ${LANG_ENGLISH} "Remove OmniAnalyzer"
LangString APP_DESCRIPTION ${LANG_ENGLISH} "A data analysis platform for accountants and analysts"

Section "$(INSTALL_SECTION)"
  ; The install is machine-wide, so the Start menu entry and the uninstaller
  ; go to the all-users locations rather than the installing user's profile.
  SetShellVarContext all
  ; An upgrade used to write over the old folder and leave behind every file the
  ; new version no longer ships, and a leftover module is the one that gets
  ; imported. The MSI removes the components it no longer has; this does the
  ; same. It clears only a folder that already holds this program, because the
  ; directory page lets the user point the install anywhere.
  IfFileExists "$INSTDIR\${EXENAME}" 0 no_previous_install
    RMDir /r "$INSTDIR"
  no_previous_install:
  SetOutPath "$INSTDIR"
  File /r "..\dist\OmniAnalyzer\*.*"

  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\${EXENAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Uninstall ${APPNAME}.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${EXENAME}"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKLM "Software\${APPNAME}" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Comments" "$(APP_DESCRIPTION)"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayIcon" "$INSTDIR\${EXENAME}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "UninstallString" "$INSTDIR\Uninstall.exe"
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoModify" 1
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoRepair" 1
SectionEnd

; NSIS بيعرف كود إزالة التثبيت من اسم السكشن الحرفي «Uninstall». الاسم كان
; `$(UNINSTALL_SECTION)` (نص عربي)، وNSIS شافه **سكشن تثبيت تاني** فشغّله مع
; التثبيت: الأول نسخ الملفات وبعدها السكشن ده مسح المجلد والسجل — فالمثبّت
; بيرجع صفر والمجلد موجود فاضي، والملف التنفيذي مش موجود (DF-194).
Section "Uninstall"
  SetShellVarContext all
  Delete "$DESKTOP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}"
  DeleteRegKey HKLM "Software\${APPNAME}"
SectionEnd
