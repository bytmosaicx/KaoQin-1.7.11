from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Remove the legacy one-month/manual-delete control from EVERY renderer.
s,n=re.subn(r'<button class="permanent"[^>]*>.*?</button>', '', s, flags=re.S)
if n < 1:
    raise SystemExit('1.7.78: no legacy manual-delete button found')

# Remove the one-month rule block from the retention-rule dialog.
s=s.replace('<div class="retention-sep"></div><div class="retention-item manual"><div class="retention-icon">▣</div><div class="retention-copy"><b>1个月</b><p>删除满一个月后，可以手动永久删除。</p><p style="color:var(--muted);font-size:11px">后永久自动删除。</p></div></div>','')
# Remove legacy explanatory text from the deleted-people list footer.
s=s.replace('提示：已删除人员保留3个月，删除满1个月后可手动永久删除；满3个月后自动永久删除。保留期限从删除当天开始计算。','删除人员保留90天，期间可以随时恢复；满90天后自动永久删除。')
s=s.replace('已删除人员可恢复或永久删除','已删除人员可在90天内恢复')

# Remove the obsolete per-second updater that still queried manual-delete buttons.
start=s.find("function refreshDeletedCountdowns(){")
end=s.find("\\nlet deletedCountdownTimer",start)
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
