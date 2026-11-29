from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Remove the legacy one-month/manual-delete control from EVERY renderer.
s,n=re.subn(r'<button class="permanent"[^>]*>.*?</button>', '', s, flags=re.S)
if n < 1:
    raise SystemExit('1.7.78: no legacy manual-delete button found')

# Remove the complete nested manual-retention row and its preceding separator.
while True:
    marker='<div class="retention-item manual">'
    pos=s.find(marker)
    if pos<0: break
    sep=s.rfind('<div class="retention-sep"></div>',0,pos)
    if sep>=0 and pos-sep<100: pos=sep
    depth=0; finish=None
    for m in re.finditer(r'</?div\\b[^>]*>',s[pos:]):
        tag=m.group(0)
        depth += -1 if tag.startswith('</') else 1
        if depth==0: finish=pos+m.end(); break
    if finish is None: raise SystemExit('1.7.78: malformed manual-retention block')
    s=s[:pos]+s[finish:]
s=s.replace('删除满一个月后，可以手动永久删除。','').replace('删除满1个月后可手动永久删除','')
# Remove legacy explanatory text from the deleted-people list footer.
s=s.replace('提示：已删除人员保留3个月，删除满1个月后可手动永久删除；满3个月后自动永久删除。保留期限从删除当天开始计算。','删除人员保留90天，期间可以随时恢复；满90天后自动永久删除。')
s=s.replace('已删除人员可恢复或永久删除','已删除人员可在90天内恢复')

# Remove the obsolete per-second updater that still queried manual-delete buttons.
start=s.find("function refreshDeletedCountdowns(){")
end=s.find("let deletedCountdownTimer",start)
if start<0 or end<0: raise SystemExit('1.7.78: cannot locate legacy countdown updater')
s=s[:start]+"function refreshDeletedCountdowns(){document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'))})}"+s[end:]
# Remove obsolete manual-delete permission and handler functions if still present.
s=re.sub(r'function deletedManualDeleteTimestamp\(value\)\{.*?\}\s*function deletedManualDeleteAllowed\(value\)\{.*?\}', '', s, flags=re.S)
s=re.sub(r'function permanentlyDeletePerson\(id\)\{.*?\}(?=function |\\n)', '', s, flags=re.S)

# Hard fail if any visible one-month/manual-delete wording or controls remain.
for token in ('data-manual-delete-after','class="permanent"','满1个月后可删','删除满一个月后','可以手动永久删除','1个月'):
    if token in s:
        raise SystemExit('1.7.78: legacy manual-delete content remains: '+token)
if 'deleted-retention-modal-177' not in s or 'showDeletedRetentionDetail' not in s:
    raise SystemExit('1.7.78: deleted-person retention detail interaction missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+87','versionCode 88',gt,count=1)
gt=gt.replace("versionName '1.7.77'","versionName '1.7.78'"); b=1 if "versionName '1.7.78'" in gt else 0
if a!=1 or b!=1: raise SystemExit('1.7.78: expected 1.7.77 / versionCode 87 base')
g.write_text(gt,encoding='utf-8'); h.write_text(s,encoding='utf-8')
print('1.7.78 removed all manual-delete controls and one-month rules')
