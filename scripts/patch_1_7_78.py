from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
# 1.7.77 now generates no manual-delete control. Fail closed if any legacy 30-day UI survives.
for token in ('data-manual-delete-after','满1个月后可删','class="permanent"','后可删'):
    if token in s: raise SystemExit('1.7.78: legacy 30-day deletion UI remains: '+token)
if 'deleted-retention-modal-177' not in s or 'showDeletedRetentionDetail' not in s:
    raise SystemExit('1.7.78: deleted-person retention detail interaction missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\\s+87','versionCode 88',gt,count=1)
gt,b=re.subn(r"versionName\\s+['\\"]1\\.7\\.77['\\"]","versionName '1.7.78'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.78: expected 1.7.77 / versionCode 87 base')
g.write_text(gt,encoding='utf-8')
print('1.7.78: verified all 30-day/manual-delete UI is absent')
