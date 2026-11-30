from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
old="""  $('historyList').innerHTML='<div class="history-event-summary"><b>全部操作事件</b><div class="history-event-summary-actions">'+(unread?'<span class="history-unread-count">未读 '+unread+'</span>':'<span class="history-read-count">全部已读</span>')+'<button type="button" class="history-clear-unread" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button><small>共 '+all.length+' 条</small></div></div>'+section('events','全部操作事件',events,eventPages);
"""
new="""  $('historyList').innerHTML='<div class="history-unread-jump-wrap"><button type="button" class="history-unread-jump" onclick="jumpToNextUnreadHistoryEvent84()" '+(unread?'':'disabled')+'>未读 '+unread+' 条</button></div>'+section('events','全部操作事件',events,eventPages)+'<div class="history-bottom-actions"><button type="button" onclick="clearGlobalUnread71()">全部已读</button><button type="button" onclick="clearGlobalUnread71()">清除</button></div>';
"""
if old not in s: raise SystemExit('1.7.84: cannot locate history summary output')
s=s.replace(old,new,1)
oldrow="""return '<div class="history-event history-event-compact '+(interactive?'history-event-interactive':'history-event-static')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><span class="history-event-compact-time">"""
newrow="""return '<div data-history-event-id="'+esc(e.id)+'" class="history-event history-event-compact '+(interactive?'history-event-interactive':'history-event-static')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><span class="history-event-compact-time">"""
if oldrow not in s: raise SystemExit('1.7.84: cannot locate compact history row markup')
s=s.replace(oldrow,newrow,1)
jump="""
function jumpToNextUnreadHistoryEvent84(){
 const all=globalEvents(),read=globalEventReadMap71();
 const idx=all.findIndex(e=>isGlobalEventInteractive71(e)&&!read[e.id]);
 if(idx<0)return;
 historyPages174.events=Math.floor(idx/10)+1;
 renderGlobalEventHistory();
 const id=String(all[idx].id);
 setTimeout(()=>{
  const row=Array.from(document.querySelectorAll('[data-history-event-id]')).find(el=>el.getAttribute('data-history-event-id')===id);
  if(row){row.scrollIntoView({behavior:'smooth',block:'center'});row.classList.add('history-unread-focus-184');setTimeout(()=>row.classList.remove('history-unread-focus-184'),1800)}
 },80);
}
"""
if 'function jumpToNextUnreadHistoryEvent84()' not in s:
 pos=s.find('function renderGlobalEventHistory(){')
 if pos<0: raise SystemExit('1.7.84: history renderer missing')
 s=s[:pos]+jump+s[pos:]
css="""<style id="history-unread-top-184">
#history .history-unread-jump-wrap{display:flex;justify-content:flex-start;margin:0 0 10px}
#history .history-unread-jump{border:0;border-radius:20px;padding:9px 16px;background:#e5f4eb;color:#147a53;font-size:14px;font-weight:800}
#history .history-unread-jump:disabled{opacity:.5}
#history .history-bottom-actions{display:flex;gap:10px;justify-content:flex-start;margin:14px 0 4px;padding:12px;border-radius:14px;background:#f5f8f6}
#history .history-bottom-actions button{border:0;border-radius:20px;padding:9px 17px;background:#e5f2e9;color:#176b55;font-size:13px;font-weight:700}
#history .history-unread-focus-184{outline:2px solid #1b9a68;background:#effaf3!important;transition:background .2s}
</style>"""
s=re.sub(r'<style id="history-unread-top-184">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
if 'history-unread-top-184' not in s or 'jumpToNextUnreadHistoryEvent84' not in s:
 raise SystemExit('1.7.84: unread jump UI missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+93','versionCode 94',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.83'","versionName '1.7.84'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.84: expected 1.7.83 / versionCode 93 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.84: top unread jump button, bottom actions, event anchor and highlight applied')
