from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# 90-day expiry must remove the complete person object (attendance, payments,
# notes and profile data) while retaining exactly one immutable audit event.
pat=r"function purgeExpiredDeletedPeople\(\)\{.*?\}(?=\s*function historyPager)"
m=re.search(pat,s,re.S)
if not m:
    raise SystemExit('1.7.95: purgeExpiredDeletedPeople function not found')
fn="""function purgeExpiredDeletedPeople(){
 const now=Date.now();
 const expired=people.filter(p=>p.deleted&&p.deletedAt&&deletedExpiryTimestamp(p.deletedAt,3)!==null&&deletedExpiryTimestamp(p.deletedAt,3)<=now);
 if(!expired.length)return;
 expired.forEach(p=>{
  const personId=p.id;
  upsertDeletionLifecycle('永久删除人员',p,new Date(now).toISOString());
  const audit=eventLog.find(e=>e.personId===personId&&e.type==='永久删除人员');
  // Remove all member-linked historical detail records. Keep only the audit
  // event proving the automatic purge succeeded.
  eventLog=eventLog.filter(e=>e.personId!==personId);
  if(audit){audit.type='永久删除人员';audit.name=p.name||'未知人员';audit.date=new Date(now).toISOString();audit.detail='删除保留期满90天，成员资料及关联考勤、工资、备注已永久清理。';eventLog.push(audit)}
 });
 const ids=new Set(expired.map(p=>p.id));
 people=people.filter(p=>!ids.has(p.id));
 persist();
 if(typeof renderHistoryList==='function')renderHistoryList();
 if(typeof renderPeople==='function')renderPeople();
}"""
s=s[:m.start()]+fn+s[m.end():]

# Make the successful automatic purge event explicit and open a read-only detail.
if 'function showAutoDeletedDetail95(id)' not in s:
    marker='function showHistoryPaymentDetail(id)'
    pos=s.find(marker)
    if pos<0: raise SystemExit('1.7.95: history detail insertion point not found')
    helper="""function showAutoDeletedDetail95(id){
 const e=eventLog.find(x=>String(x.id)===String(id)&&x.type==='永久删除人员');
 if(!e)return;
 const raw=String(e.date||'');let when=raw||'时间未记录';
 if(raw.includes('T')){const d=new Date(raw);if(!Number.isNaN(d.getTime()))when=d.toLocaleString('zh-CN',{hour12:false})}
 alert('系统自动删除详情\\n\\n成员：'+(e.name||'未知人员')+'\\n自动删除时间：'+when+'\\n删除原因：删除保留期满90天。\\n清理结果：成员资料及关联历史考勤、工资、备注已永久清理。\\n\\n此操作不可恢复。');
}
"""
    s=s[:pos]+helper+s[pos:]

# Render the audit entry as "X 已被系统自动删除" and make the row open details.
old="""const clickable=e.type==='删除人员'&&p&&p.deleted;const exportClick=e.type==='导出汇总'&&e.exportSnapshot;return `<div class="history-event" ${(clickable||exportClick)?'onclick="'+(exportClick?`openExportHistoryDetail('${esc(e.id)}')`:'showDeletedRetentionRule()')+'" style="cursor:pointer"':''}><div class="history-event-top"><b>${esc(e.type)}</b><span>${esc(when)}</span></div><div class="history-event-detail">${esc(e.name||'未知人员')}${detail?' · '+detail:''}</div>${deletedActions}</div>`"""
new="""const autoPurged=e.type==='永久删除人员';const clickable=e.type==='删除人员'&&p&&p.deleted;const exportClick=e.type==='导出汇总'&&e.exportSnapshot;const rowAction=autoPurged?`showAutoDeletedDetail95('${esc(e.id)}')`:exportClick?`openExportHistoryDetail('${esc(e.id)}')`:'showDeletedRetentionRule()';const rowClickable=autoPurged||(clickable||exportClick);return `<div class="history-event" ${rowClickable?'onclick="'+rowAction+'" role="button" tabindex="0" style="cursor:pointer"':''}><div class="history-event-top"><b>${autoPurged?'系统自动删除':esc(e.type)}</b><span>${esc(when)}</span></div><div class="history-event-detail">${autoPurged?esc(e.name||'未知人员')+' 已被系统自动删除':esc(e.name||'未知人员')}${autoPurged?' · 点击查看详情':detail?' · '+detail:''}</div>${deletedActions}</div>`"""
if old not in s:
    raise SystemExit('1.7.95: history row rendering anchor mismatch')
s=s.replace(old,new,1)

# Tighten the deletion confirmation typography and explain the history restore path.
css="""<style id="deleted-confirm-compact-195">
#dangerConfirmText{font-size:12px!important;line-height:1.55!important}
#dangerConfirm .modal-card,#dangerConfirm .dialog,#dangerConfirm .confirm-card{font-size:13px}
</style>"""
if 'deleted-confirm-compact-195' not in s:
    s=s.replace('</head>',css+'\\n</head>',1)

gtext=g.read_text(encoding='utf-8')
gtext,a=re.subn(r'versionCode\\s+104','versionCode 105',gtext,count=1)
gtext,b=re.subn(r"versionName\\s+'1\\.7\\.94'","versionName '1.7.95'",gtext,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.95: expected 1.7.94 / versionCode 104 base')
h.write_text(s,encoding='utf-8');g.write_text(gtext,encoding='utf-8')
print('1.7.95: 90-day automatic purge, linked-data cleanup, and clickable audit event applied')
