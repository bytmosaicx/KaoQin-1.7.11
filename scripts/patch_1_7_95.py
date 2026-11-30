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

# Add automatic-purge text and detail interaction to the established compact history renderer.
if "const autoPurged=e.type==='永久删除人员'" not in s:
    marker="const retentionClickable=e.type==='删除人员';"
    if marker not in s: raise SystemExit('1.7.95: compact history retention marker missing')
    s=s.replace(marker,"const autoPurged=e.type==='永久删除人员';"+marker,1)
    s=s.replace("const contentHtml=retentionClickable","const contentHtml=autoPurged?esc(who)+' 已被系统自动删除 · 点击查看详情':retentionClickable",1)
    s=s.replace("const rowClickable=interactive||retentionClickable;","const rowClickable=interactive||retentionClickable||autoPurged;",1)
    s=s.replace("const action=retentionClickable\n        ?'showDeletedRetentionEventDetail86(\\''+esc(e.id)+'\\')'","const action=autoPurged\n        ?'showAutoDeletedDetail95(\\''+esc(e.id)+'\\')'\n        :retentionClickable\n        ?'showDeletedRetentionEventDetail86(\\''+esc(e.id)+'\\')'",1)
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
a=gtext.count('versionCode 104');b=gtext.count("versionName '1.7.94'")
if a!=1 or b!=1: raise SystemExit(f'1.7.95: Gradle version base mismatch ({a},{b})')
gtext=gtext.replace('versionCode 104','versionCode 105',1).replace("versionName '1.7.94'","versionName '1.7.95'",1)
h.write_text(s,encoding='utf-8');g.write_text(gtext,encoding='utf-8')
print('1.7.95 applied')
