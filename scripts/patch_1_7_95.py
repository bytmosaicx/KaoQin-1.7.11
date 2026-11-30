from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

start=s.find('function purgeExpiredDeletedPeople(){')
end=s.find('\n',start)
if start<0: raise SystemExit('1.7.95: purge function missing')
old=s[start:end]
new="""function purgeExpiredDeletedPeople(){let changed=false;const now=Date.now();people.forEach(p=>{if(!p.deleted||!p.deletedAt)return;const expiry=deletedExpiryTimestamp(p.deletedAt,3);if(expiry===null)return;const remaining=expiry-now;if(remaining>0&&remaining<=48*3600000&&!p.deletedReminder48h){p.deletedReminder48h=true;changed=true;alert('删除到期提醒：人员「'+p.name+'」的3个月保留期将在48小时内结束。若需要保留，请及时点击“恢复”。')}});const expired=people.filter(p=>p.deleted&&p.deletedAt&&deletedExpiryTimestamp(p.deletedAt,3)!==null&&deletedExpiryTimestamp(p.deletedAt,3)<=now);if(expired.length){const ids=new Set(expired.map(p=>p.id));expired.forEach(p=>upsertDeletionLifecycle('永久删除人员',p,new Date(now).toISOString()));const audit=eventLog.filter(e=>ids.has(e.personId)&&e.type==='永久删除人员');eventLog=eventLog.filter(e=>!ids.has(e.personId));audit.forEach(e=>{e.detail='删除保留期满90天，成员资料及关联历史考勤、工资、备注已永久清理。';eventLog.push(e)});people=people.filter(p=>!ids.has(p.id));changed=true;}if(changed)persist()}"""
s=s[:start]+new+s[end:]

# Match the renderer by replacing its precise final row template.
needle="""const clickable=e.type==='删除人员'&&p&&p.deleted;const exportClick=e.type==='导出汇总'&&e.exportSnapshot;return `<div class="history-event" ${(clickable||exportClick)?'onclick="'+(exportClick?`openExportHistoryDetail('${esc(e.id)}')`:'showDeletedRetentionRule()')+'" style="cursor:pointer"':''}><div class="history-event-top"><b>${esc(e.type)}</b><span>${esc(when)}</span></div><div class="history-event-detail">${esc(e.name||'未知人员')}${detail?' · '+detail:''}</div>${deletedActions}</div>`"""
if needle not in s:
    # simpler locate exact return string and replace via indices
    a=s.find("const clickable=e.type==='删除人员'&&p&&p.deleted;",s.find('function renderGlobalEventHistory'))
    b=s.find("}).join('');return",a)
    if a<0 or b<0: raise SystemExit('1.7.95: history renderer row bounds missing')
    oldrow=s[a:b]
    newrow="""const autoPurged=e.type==='永久删除人员';const clickable=e.type==='删除人员'&&p&&p.deleted;const exportClick=e.type==='导出汇总'&&e.exportSnapshot;const rowAction=autoPurged?`showAutoDeletedDetail95('${esc(e.id)}')`:exportClick?`openExportHistoryDetail('${esc(e.id)}')`:'showDeletedRetentionRule()';const rowClickable=autoPurged||clickable||exportClick;return `<div class="history-event" ${rowClickable?'onclick="'+rowAction+'" role="button" tabindex="0" style="cursor:pointer"':''}><div class="history-event-top"><b>${autoPurged?'系统自动删除':esc(e.type)}</b><span>${esc(when)}</span></div><div class="history-event-detail">${autoPurged?esc(e.name||'未知人员')+' 已被系统自动删除':esc(e.name||'未知人员')}${autoPurged?' · 点击查看详情':detail?' · '+detail:''}</div>${deletedActions}</div>`"""
    s=s[:a]+newrow+s[b:]
else:
    s=s.replace(needle,needle.replace("const clickable=", "const autoPurged=e.type==='永久删除人员';const clickable="),1)

helper="""function showAutoDeletedDetail95(id){const e=eventLog.find(x=>String(x.id)===String(id)&&x.type==='永久删除人员');if(!e)return;const raw=String(e.date||'');let when=raw||'时间未记录';if(raw.includes('T')){const d=new Date(raw);if(!Number.isNaN(d.getTime()))when=d.toLocaleString('zh-CN',{hour12:false})}alert('系统自动删除详情\\n\\n成员：'+(e.name||'未知人员')+'\\n自动删除时间：'+when+'\\n删除原因：删除保留期满90天。\\n清理结果：成员资料及关联历史考勤、工资、备注已永久清理。\\n\\n此操作不可恢复。')}"""
if 'function showAutoDeletedDetail95' not in s:
    pos=s.find('function renderGlobalEventHistory')
    if pos<0: raise SystemExit('1.7.95: detail insertion point missing')
    s=s[:pos]+helper+'\n'+s[pos:]

# Remove legacy manual permanent-delete controls from the history row.
s=s.replace("""<button class="permanent" data-manual-delete-after="${deletedManualDeleteTimestamp(p.deletedAt)||0}" ${canDelete?'':'disabled'} onclick="event.stopPropagation();permanentlyDeletePerson('${esc(p.id)}')">${canDelete?'永久删除':'满1个月后可删'}</button>""","")

# Make the initial delete confirmation more compact and mention history restore.
if 'deleted-confirm-compact-195' not in s:
    s=s.replace('</head>',"""<style id="deleted-confirm-compact-195">#dangerConfirmText{font-size:12px!important;line-height:1.55!important}</style>\n</head>""",1)
gtext=g.read_text(encoding='utf-8')
gtext,a=re.subn(r'versionCode\\s+104','versionCode 105',gtext,count=1)
gtext,b=re.subn(r"versionName\\s+'1\\.7\\.94'","versionName '1.7.95'",gtext,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.95: Gradle version base mismatch')
h.write_text(s,encoding='utf-8');g.write_text(gtext,encoding='utf-8')
print('1.7.95 applied')
