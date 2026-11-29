from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
# Put deletion lifecycle events into the single chronological operation-event list.
old="""  const deletedTypes=['删除人员','永久删除人员'];
  const events=all.filter(e=>!deletedTypes.includes(e.type));
  const deleted=all.filter(e=>deletedTypes.includes(e.type));
"""
new="""  const events=all;
"""
if old not in s: raise SystemExit('1.7.77: cannot locate split deleted-event categories')
s=s.replace(old,new,1)
s=s.replace("  const deletedPages=Math.max(1,Math.ceil(deleted.length/pageSize));\n","",1)
s=s.replace("  historyPages174.deleted=Math.min(historyPages174.deleted,deletedPages);\n","",1)
oldret="""  $('historyList').innerHTML='<div class="history-event-summary"><b>全部操作事件</b><div class="history-event-summary-actions">'+(unread?'<span class="history-unread-count">未读 '+unread+'</span>':'<span class="history-read-count">全部已读</span>')+'<button type="button" class="history-clear-unread" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button><small>共 '+all.length+' 条</small></div></div>'+section('events','操作记录',events,eventPages)+section('deleted','删除人员',deleted,deletedPages);
"""
newret="""  $('historyList').innerHTML='<div class="history-event-summary"><b>全部操作事件</b><div class="history-event-summary-actions">'+(unread?'<span class="history-unread-count">未读 '+unread+'</span>':'<span class="history-read-count">全部已读</span>')+'<button type="button" class="history-clear-unread" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button><small>共 '+all.length+' 条</small></div></div>'+section('events','全部操作事件',events,eventPages);
"""
if oldret not in s: raise SystemExit('1.7.77: cannot locate history list output')
s=s.replace(oldret,newret,1)
# Make the deleted member name a dedicated retention-rule interaction, without breaking the row's existing event behavior.
oldname="""return '<div class="history-event '+(interactive?'history-event-interactive':'')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><div class="history-event-top"><b>'+esc(e.type)+(isUnread?'<span class="history-unread-tag">未读</span>':'')+'</b><span>'+esc(when)+'</span></div><div class="history-event-detail">'+esc(e.name||'未知人员')+(detail?' · '+detail:'')+'</div>'+del+'</div>';"""
newname="""const personLabel=(e.type==='删除人员'&&p&&p.deleted)?'<button type="button" class="deleted-retention-person" onclick="event.stopPropagation();showDeletedRetentionDetail(\\''+esc(p.id)+'\\')">'+esc(e.name||'未知人员')+'</button>':esc(e.name||'未知人员');
      return '<div class="history-event '+(interactive?'history-event-interactive':'')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><div class="history-event-top"><b>'+esc(e.type)+(isUnread?'<span class="history-unread-tag">未读</span>':'')+'</b><span>'+esc(when)+'</span></div><div class="history-event-detail">'+personLabel+(detail?' · '+detail:'')+'</div>'+del+'</div>';"""
if oldname not in s: raise SystemExit('1.7.77: cannot locate event person label')
s=s.replace(oldname,newname,1)
# Retention detail modal is created on demand and keeps the existing restore operation.
if 'function showDeletedRetentionDetail(id)' not in s:
    modal = r"""
function showDeletedRetentionDetail(id){
  const p=people.find(x=>x.id===id&&x.deleted);if(!p)return;
  const expiry=deletedExpiryTimestamp(p.deletedAt,3);
  const expiryText=expiry===null?'时间未记录':new Date(expiry).toLocaleString('zh-CN',{hour12:false});
  const overlay=document.createElement('div');overlay.className='deleted-retention-overlay';
  overlay.innerHTML='<div class="deleted-retention-dialog" role="dialog" aria-modal="true"><div class="deleted-retention-head"><b>删除人员保留规则</b><button type="button" aria-label="关闭" onclick="this.closest(\'.deleted-retention-overlay\').remove()">×</button></div><div class="deleted-retention-name">'+esc(p.name)+'</div><div class="deleted-retention-row"><span>删除时间</span><b>'+esc(p.deletedAt||'未记录')+'</b></div><div class="deleted-retention-row"><span>剩余保留时间</span><b class="deleted-countdown" data-deleted-countdown="'+esc(p.deletedAt||'')+'">'+esc(deletedCountdownText(p.deletedAt))+'</b></div><div class="deleted-retention-row"><span>自动永久删除时间</span><b>'+esc(expiryText)+'</b></div><p>删除后保留90天，期间可以随时恢复；满90天后系统自动永久删除。</p><div class="deleted-retention-actions"><button type="button" class="light" onclick="restoreDeletedPerson(\''+esc(p.id)+'\');this.closest(\'.deleted-retention-overlay\').remove()">恢复人员</button><button type="button" onclick="this.closest(\'.deleted-retention-overlay\').remove()">关闭</button></div></div>';
  overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});document.body.appendChild(overlay);refreshDeletedCountdowns();
}
"""
    s=s.replace("function restoreDeletedPerson(id){",modal+"\nfunction restoreDeletedPerson(id){",1)
css = r"""
<style id="deleted-retention-modal-177">
.deleted-retention-person{border:0;padding:0;background:transparent;color:inherit;font:inherit;font-weight:700;text-decoration:underline;text-decoration-color:#9bbca9;text-underline-offset:3px;cursor:pointer}
.deleted-retention-overlay{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(18,35,28,.48)}
.deleted-retention-dialog{width:min(420px,100%);box-sizing:border-box;border-radius:18px;padding:18px;background:#fff;box-shadow:0 16px 48px rgba(0,0,0,.22);color:#34443b}
.deleted-retention-head{display:flex;align-items:center;justify-content:space-between;color:#176b55;font-size:16px}
.deleted-retention-head button{border:0;background:transparent;color:#78857e;font-size:26px}
.deleted-retention-name{margin:14px 0;padding:11px 12px;border-radius:12px;background:#eef6f1;font-size:17px;font-weight:700}
.deleted-retention-row{display:flex;justify-content:space-between;gap:12px;padding:10px 2px;border-bottom:1px solid #edf0ed;font-size:13px}
.deleted-retention-row span{color:#87918b}.deleted-retention-row b{text-align:right}
.deleted-retention-dialog p{margin:14px 0;color:#6e7a73;font-size:12px;line-height:1.6}
.deleted-retention-actions{display:flex;justify-content:flex-end;gap:10px;margin-top:14px}
.deleted-retention-actions button{border:0;border-radius:18px;padding:9px 16px;background:#176b55;color:#fff;font-weight:700}
.deleted-retention-actions button.light{background:#eaf4ee;color:#176b55}
</style>
"""
s=re.sub(r'<style id="deleted-retention-modal-177">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
# Remove now-unused deleted category state from the history renderer's UI state declaration.
s=s.replace("let historyPages174={events:1,deleted:1},historyFold174={events:false,deleted:false};","let historyPages174={events:1},historyFold174={events:false};",1)
gtext=g.read_text(encoding='utf-8')
gtext,a=re.subn(r'versionCode\s+86','versionCode 87',gtext,count=1)
gtext,b=re.subn(r"versionName\s+['\"]1\.7\.76['\"]","versionName '1.7.77'",gtext,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.77: expected 1.7.76 / versionCode 86 base')
g.write_text(gtext,encoding='utf-8');h.write_text(s,encoding='utf-8')
print('1.7.77 patch applied')
