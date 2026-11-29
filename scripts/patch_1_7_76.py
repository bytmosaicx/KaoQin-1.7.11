from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
old="""const p=e.personId?people.find(x=>x.id===e.personId):null;const canDelete=p&&p.deleted&&deletedManualDeleteAllowed(p.deletedAt);const deletedActions=e.type==='删除人员'&&p&&p.deleted?`<div class="history-deleted-actions history-event-actions"><div><span class="deleted-countdown" data-deleted-countdown="${esc(p.deletedAt||'')}">${esc(deletedCountdownText(p.deletedAt))}</span><small class="deleted-countdown-note">后永久自动删除</small></div><button class="light" onclick="event.stopPropagation();restoreDeletedPerson('${esc(p.id)}')">恢复</button><button class="permanent" data-manual-delete-after="${deletedManualDeleteTimestamp(p.deletedAt)||0}" ${canDelete?'':'disabled'} onclick="event.stopPropagation();permanentlyDeletePerson('${esc(p.id)}')">${canDelete?'永久删除':'满1个月后可删'}</button></div>`:'';"""
new="""const p=e.personId?people.find(x=>x.id===e.personId):null;const deletedActions=e.type==='删除人员'&&p&&p.deleted?`<div class="history-deleted-actions history-event-actions"><div><span class="deleted-countdown" data-deleted-countdown="${esc(p.deletedAt||'')}">${esc(deletedCountdownText(p.deletedAt))}</span><small class="deleted-countdown-note">后自动永久删除</small></div><button class="light" onclick="event.stopPropagation();restoreDeletedPerson('${esc(p.id)}')">恢复</button></div>`:'';"""
if old not in s: raise SystemExit('history action markup mismatch')
s=s.replace(old,new,1)
s=s.replace("function deletedManualDeleteTimestamp(value){return deletedExpiryTimestamp(value,1)} function deletedManualDeleteAllowed(value){const ts=deletedManualDeleteTimestamp(value);return ts!==null&&Date.now()>=ts}","")
s=s.replace("function refreshDeletedCountdowns(){document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'))});document.querySelectorAll('[data-manual-delete-after]').forEach(btn=>{const allowed=Date.now()>=Number(btn.getAttribute('data-manual-delete-after'));btn.disabled=!allowed;btn.textContent=allowed?'永久删除':'满1个月后可删'})}","function refreshDeletedCountdowns(){document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'))})}")
s=s.replace('删除满1个月后可手动永久删除；满3个月后自动永久删除','满90天后自动永久删除').replace('已删除人员可恢复或永久删除','已删除人员可在90天内恢复')
s=s.replace('保留期限从删除当天开始计算。','删除后保留90天，期间可以随时恢复。')
oldmodal='''<div class="retention-item auto"><div class="retention-icon">▦</div><div class="retention-copy"><b>3个月</b><p>删除人员后，系统自动保留三个月，期满后自动永久删除。</p></div></div><div class="retention-sep"></div><div class="retention-item manual"><div class="retention-icon">▣</div><div class="retention-copy"><b>1个月</b><p>删除满一个月后，可以手动永久删除。</p><p style="color:var(--muted);font-size:11px">后永久自动删除。</p></div></div><div class="retention-sep"></div><div class="retention-item restore"><div class="retention-icon">✓</div><div class="retention-copy"><b>保留期间可以随时恢复人员。</b></div></div>'''
newmodal='''<div class="retention-item auto"><div class="retention-icon">▦</div><div class="retention-copy"><b>保留90天</b><p>删除人员后，系统会保留90天，期满后自动永久删除。</p></div></div><div class="retention-sep"></div><div class="retention-item restore"><div class="retention-icon">✓</div><div class="retention-copy"><b>90天内可以随时恢复人员。</b></div></div>'''
if oldmodal not in s: raise SystemExit('retention modal mismatch')
s=s.replace(oldmodal,newmodal,1)
olddelete="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').textContent='确定将“'+p.name+'”从首页人员名单删除吗？历史考勤、工资和备注会保留，可在历史记录的“已删除人员”中恢复。';$('dangerConfirm').style.display='flex'}"""
newdelete="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').textContent='确定删除“'+p.name+'”吗？删除后该人员会保留90天，期间可以随时恢复；满90天后系统自动永久删除。历史考勤、工资和备注都会保留。';$('dangerConfirm').style.display='flex'}"""
if olddelete not in s: raise SystemExit('delete interaction mismatch')
s=s.replace(olddelete,newdelete,1)
gtext=g.read_text(encoding='utf-8')
gtext,a=re.subn(r'versionCode\\s+85','versionCode 86',gtext,count=1)
gtext,b=re.subn(r"versionName\\s+['\"]1\\.7\\.75['\"]","versionName '1.7.76'",gtext,count=1)
if a!=1 or b!=1: raise SystemExit('expected 1.7.75 base')
g.write_text(gtext,encoding='utf-8'); h.write_text(s,encoding='utf-8')
print('1.7.76 patch applied')
