from pathlib import Path
import re,sys
root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# The 1.7.78 cleanup removed the helper functions but left a call in the
# unified history renderer. That ReferenceError is caught by openHistory()
# and produces the exact "历史记录加载失败" screen.
old="      const can=p&&p.deleted&&deletedManualDeleteAllowed(p.deletedAt);\n"
if old not in s:
    raise SystemExit('1.7.80: stale call in unified history renderer not found')
s=s.replace(old,'',1)

# Remove the now-unused flag from the older people-history deleted-card template.
s=s.replace(",canDelete=deletedManualDeleteAllowed(p.deletedAt)", "", 1)

a=s.find("function renderGlobalEventHistory(){")
b=s.find("\nfunction showHistoryPaymentDetail",a)
if a<0 or b<0: raise SystemExit('1.7.80: cannot isolate unified history renderer')
renderer=s[a:b]
if 'deletedManualDeleteAllowed(' in renderer or 'deletedManualDeleteTimestamp(' in renderer:
    raise SystemExit('1.7.80: stale manual-delete call remains in unified history renderer')
if "function openHistory(personId=null)" not in s or "function showDeletedRetentionDetail(id)" not in s:
    raise SystemExit('1.7.80: history entry or retention interaction missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+89','versionCode 90',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.79'","versionName '1.7.80'",gt,count=1)
if a!=1 or b!=1:
    raise SystemExit('1.7.80: expected 1.7.79 / versionCode 89 base')
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.80 removed stale call causing history render failure')
