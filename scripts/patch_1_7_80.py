from pathlib import Path
import re,sys
root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
old="      const can=p&&p.deleted&&deletedManualDeleteAllowed(p.deletedAt);\n"
if old not in s:
    raise SystemExit('1.7.80: expected obsolete deletedManualDeleteAllowed reference not found')
s=s.replace(old,'',1)
if 'deletedManualDeleteAllowed(' in s or 'deletedManualDeleteTimestamp(' in s:
    raise SystemExit('1.7.80: obsolete manual-delete function reference remains')
if "function renderGlobalEventHistory()" not in s or "function openHistory(personId=null)" not in s:
    raise SystemExit('1.7.80: history renderer or entry missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+89','versionCode 90',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.79'","versionName '1.7.80'",gt,count=1)
if a!=1 or b!=1:
    raise SystemExit('1.7.80: expected 1.7.79 / versionCode 89 base')
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.80 removed stale manual-delete reference causing history render failure')
