from pathlib import Path
import re,sys

root=Path(sys.argv[1])
html=root/'app/src/main/assets/index.html'
gradle=root/'app/build.gradle'
s=html.read_text(encoding='utf-8')

# A deleted item causes cloudBackupChooser() to refresh its private rows array.
# The old implementation returned the selected row's numeric position, while
# cloudRestoreNow() still held the pre-deletion array. Return the stable server ID.
old='b.onclick=()=>close({index:i})'
new='b.onclick=()=>close({backupId:r.id})'
if s.count(old)!=1:
    raise SystemExit(f'1.7.94: expected one backup selection callback, found {s.count(old)}')
s=s.replace(old,new,1)

old='if(result.index!==undefined)return result.index;'
new='if(result.backupId!==undefined)return result;'
if s.count(old)!=1:
    raise SystemExit(f'1.7.94: expected one chooser index return, found {s.count(old)}')
s=s.replace(old,new,1)

old='const selected=rows[Number(picked)];'
new="const selected=rows.find(r=>String(r.id)===String(picked.backupId));if(!selected){alert('所选云端备份已不存在，请刷新列表后重试。');return}"
restore_start=s.find('async function cloudRestoreNow(){')
if restore_start<0:
    raise SystemExit('1.7.94: cloudRestoreNow function not found')
prefix=s[:restore_start]
restore=s[restore_start:]
if restore.count(old)!=1:
    raise SystemExit(f'1.7.94: expected one restore selection lookup inside cloudRestoreNow, found {restore.count(old)}')
s=prefix+restore.replace(old,new,1)

if 'close({backupId:r.id})' not in s or 'rows.find(r=>String(r.id)===String(picked.backupId))' not in s:
    raise SystemExit('1.7.94: stable backup ID checks failed')

g=gradle.read_text(encoding='utf-8')
g,a=g.replace('versionCode 103','versionCode 104'), g.count('versionCode 103')
g,b=g.replace("versionName '1.7.93'", "versionName '1.7.94'"), g.count("versionName '1.7.93'")
if a!=1 or b!=1:
    raise SystemExit(f'1.7.94: expected 1.7.93/versionCode 103 base (got {a},{b})')
html.write_text(s,encoding='utf-8')
gradle.write_text(g,encoding='utf-8')
print('1.7.94: cloud restore selection now resolves the selected backup by stable server ID after deletions')
