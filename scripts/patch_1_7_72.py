from pathlib import Path
import re, sys

project = Path(sys.argv[1])
html = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
s = html.read_text(encoding="utf-8")

# Keep the 1.7.71 event feed, but reconcile payroll history against live person.payments.
if "PAYROLL_HISTORY_SYNC_172" not in s:
    marker = "function showGlobalPaymentDetail71(id)"
    if marker not in s:
        raise SystemExit("1.7.71 payroll detail handler missing")
    sync = r"""
// PAYROLL_HISTORY_SYNC_172
const globalEventsBefore72=globalEvents;
globalEvents=function(){
  const base=globalEventsBefore72();
  const live=[];let changed=false;
  (people||[]).forEach(p=>{
    (p.payments||[]).forEach((x,index)=>{
      const pid=x.id!==undefined&&x.id!==null?String(x.id):null;
      const date=String(x.paidAt||x.date||'');
      let old=pid!==null?eventLog.find(e=>e.type==='工资发放'&&e.personId===p.id&&String(e.paymentId)===pid):null;
      if(!old)old=eventLog.find(e=>e.type==='工资发放'&&e.personId===p.id&&!live.includes(e.id)&&String(e.paymentDate||e.date||'')===String(x.date||x.paidAt||''));
      if(!old){
        old={id:uid(),type:'工资发放',name:p.name,personId:p.id,date,paymentId:pid||undefined,paymentDate:x.date||date,amount:x.amount,method:x.method,note:x.note};
        eventLog.push(old);changed=true;
      }else{
        if(old.name!==p.name||old.date!==date||old.paymentDate!==(x.date||date)||String(old.amount)!==String(x.amount)||old.method!==x.method||old.note!==x.note)changed=true;
        old.name=p.name;old.date=date;old.paymentDate=x.date||date;old.amount=x.amount;old.method=x.method;old.note=x.note;
        if(pid!==null)old.paymentId=pid;
      }
      live.push(old.id);
    });
  });
  const stale=eventLog.filter(e=>e.type==='工资发放'&&!live.includes(e.id));
  if(stale.length){changed=true;
    const gone=new Set(stale.map(e=>e.id));
    eventLog=eventLog.filter(e=>!gone.has(e.id));
    try{
      const key=GLOBAL_EVENT_READ_KEY;
      const read=JSON.parse(localStorage.getItem(key)||'{}')||{};
      gone.forEach(id=>delete read[id]);
      localStorage.setItem(key,JSON.stringify(read));
    }catch(_){}
  }
  if(changed||live.length!==base.filter(e=>e.type==='工资发放').length)persist();
  return eventLog.slice().sort((a,b)=>String(b.date||'').localeCompare(String(a.date||'')));
};
function formatServerBeijingTime72(value){
  if(!value)return '时间未记录';
  const raw=String(value);\n  if(/^\\d{4}-\\d{2}-\\d{2}[T ]\\d{2}:\\d{2}:\\d{2}(?:\\.\\d+)?$/.test(raw))return raw.replace('T',' ').slice(0,19);\n  const d=new Date(value);
  if(Number.isNaN(d.getTime()))return raw;
  const parts=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(d);
  const v={};parts.forEach(p=>v[p.type]=p.value);
  return v.year+'-'+v.month+'-'+v.day+' '+v.hour+':'+v.minute+':'+v.second;
}
function showGlobalPaymentDetail72(id){
  const e=globalEvents().find(x=>x.id===id);
  if(!e)return;
  markGlobalEventRead71(id);
  renderGlobalEventHistory();
  alert('工资发放详情\n\n成员：'+(e.name||'未知人员')+'\n发放时间：'+formatServerBeijingTime72(e.date||e.paymentDate)+'\n发放金额：'+money(e.amount)+'\n发放方式：'+(e.method||'未记录')+'\n备注：'+(e.note||'无'));
}
"""
    s = s.replace(marker, sync + "\n" + marker, 1)

# Replace the history renderer to split deleted-person records into their own section,
# shrink typography by about two points, and use red unread indicators.
a = s.find("function renderGlobalEventHistory(){")
b = s.find("\nfunction showGlobalPaymentDetail71", a)
if a < 0 or b < 0:
    # 1.7.71 script ends the renderer immediately before the legacy payment detail function.
    b = s.find("\nfunction showGlobalPaymentDetail71", a)
if a < 0 or b < 0:
    raise SystemExit("Could not locate global history renderer")
renderer = r"""
function renderGlobalEventHistory(){
  const all=globalEvents(),read=globalEventReadMap71(),u=all.filter(isGlobalEventInteractive71).filter(e=>!read[e.id]).length;
  const sz=20,pages=Math.max(1,Math.ceil(all.length/sz));globalEventPage71=Math.min(globalEventPage71,pages);
  const page=all.slice((globalEventPage71-1)*sz,globalEventPage71*sz);
  const normal=page.filter(e=>!['删除人员','永久删除人员'].includes(e.type)),deleted=page.filter(e=>['删除人员','永久删除人员'].includes(e.type));
  function row(e){
    let when='时间未记录';
    if(e.type==='工资发放')when=formatServerBeijingTime72(e.date||e.paymentDate);
    else if(e.date)when=formatServerBeijingTime72(e.date);
    const detail=e.type==='工资发放'?money(e.amount)+(e.method?' · '+esc(e.method):'')+(e.note?' · 备注：'+esc(e.note):''):(e.detail?esc(e.detail):'');
    const p=e.personId?people.find(x=>x.id===e.personId):null;
    const can=p&&p.deleted&&deletedManualDeleteAllowed(p.deletedAt);
    const del=e.type==='删除人员'&&p&&p.deleted?'<div class="history-deleted-actions history-event-actions"><div><span class="deleted-countdown" data-deleted-countdown="'+esc(p.deletedAt||'')+'">'+esc(deletedCountdownText(p.deletedAt))+'</span><small class="deleted-countdown-note">后永久自动删除</small></div><button class="light" onclick="event.stopPropagation();restoreDeletedPerson(\''+esc(p.id)+'\')">恢复</button><button class="permanent" data-manual-delete-after="'+(deletedManualDeleteTimestamp(p.deletedAt)||0)+'" '+(can?'':'disabled')+' onclick="event.stopPropagation();permanentlyDeletePerson(\''+esc(p.id)+'\')">'+(can?'永久删除':'满1个月后可删')+'</button></div>':'';
    const click=isGlobalEventInteractive71(e),un=click&&!read[e.id];
    const act=e.type==='工资发放'?'showGlobalPaymentDetail72(\''+esc(e.id)+'\')':('markGlobalEventRead71(\''+esc(e.id)+'\');renderGlobalEventHistory();openExportHistoryDetail(\''+esc(e.id)+'\')');
    return '<div class="history-event '+(click?'history-event-interactive':'')+'" '+(click?'onclick="'+act+'" role="button" tabindex="0"':'')+'><div class="history-event-top"><b>'+esc(e.type)+(un?'<span class="history-unread-tag">未读</span>':'')+'</b><span>'+esc(when)+'</span></div><div class="history-event-detail">'+esc(e.name||'未知人员')+(detail?' · '+detail:'')+'</div>'+del+'</div>';
  }
  const normalRows=normal.map(row).join(''),deletedRows=deleted.map(row).join('');
  $('historyTitle').textContent='历史记录';$('historyStats').style.display='none';$('historyMonth').parentElement.style.display='none';$('historySearch').style.display='none';$('historyExportBtn').style.display='none';$('historyViewTabs').style.display='none';
  $('historyList').innerHTML='<div class="history-event-summary"><b>全部操作事件</b><div class="history-event-summary-actions">'+(u?'<span class="history-unread-count">未读 '+u+'</span>':'<span class="history-read-count">全部已读</span>')+'<button type="button" class="history-clear-unread" onclick="clearGlobalUnread71()" '+(u?'':'disabled')+'>清除</button><small>共 '+all.length+' 条</small></div></div><div class="history-event-list">'+(normalRows||'<div class="empty">暂无操作事件</div>')+'</div>'+(deleted.length?'<div class="history-deleted-category"><b>删除人员（'+deleted.length+'）</b><div class="history-event-list">'+deletedRows+'</div></div>':'')+(pages>1?'<div class="history-pager"><button '+(globalEventPage71<=1?'disabled':'')+' onclick="globalEventPage71--;renderGlobalEventHistory()">上一页</button><span>第 '+globalEventPage71+'/'+pages+' 页</span><button '+(globalEventPage71>=pages?'disabled':'')+' onclick="globalEventPage71++;renderGlobalEventHistory()">下一页</button></div>':'');
  refreshDeletedCountdowns();
}
"""
s = s[:a] + renderer + s[b:]
if "PAYROLL_HISTORY_SYNC_172" not in s:
    marker = "function showGlobalPaymentDetail71(id)"
    if marker not in s:
        raise SystemExit("1.7.71 payroll detail handler missing after renderer replacement")
    s = s.replace(marker, sync + "\n" + marker, 1)

css = r"""<style id="history-event-feed-172">
#history .history-event-summary>b{font-size:16px}
#history .history-event-top>b{font-size:14px;color:#87918b}
#history .history-event-top>span{font-size:10px}
#history .history-event-detail{font-size:12px;color:#87918b;line-height:1.45}
#history .history-event-interactive .history-event-top>b{color:#176b55}
#history .history-event-interactive .history-event-detail{color:#16845f}
#history .history-unread-count{background:#fff0ef;color:#d93636;animation:historyUnreadPulseRed172 1.8s ease-in-out infinite}
#history .history-unread-tag{background:#fff0ef;color:#d93636;font-size:10px}
@keyframes historyUnreadPulseRed172{0%,100%{opacity:1;box-shadow:0 0 0 0 rgba(217,54,54,0)}50%{opacity:.82;box-shadow:0 0 0 4px rgba(217,54,54,.12)}}
#history .history-deleted-category{margin-top:14px;padding:12px;border:1px solid #e2e8e4;border-radius:14px;background:#f8faf8}
#history .history-deleted-category> b{display:block;margin-bottom:9px;color:#68756e;font-size:14px}
#history .history-deleted-category .history-event{background:#fff}
@media(prefers-reduced-motion:reduce){#history .history-unread-count{animation:none}}
</style>"""
if 'id="history-event-feed-172"' not in s:
    s = s.replace("</head>", css + "\n</head>", 1)
if "PAYROLL_HISTORY_SYNC_172" not in s or "history-event-feed-172" not in s:
    raise SystemExit("1.7.72 required markers missing")
html.write_text(s, encoding="utf-8")

g = gradle.read_text(encoding="utf-8")
g, c1 = re.subn(r"versionCode\s+81", "versionCode 82", g, count=1)
g, c2 = re.subn(r"versionName\s+['\"]1\.7\.71['\"]", "versionName '1.7.72'", g, count=1)
if c1 != 1 or c2 != 1:
    raise SystemExit("Expected 1.7.71 / versionCode 81 before 1.7.72 bump")
gradle.write_text(g, encoding="utf-8")
print("Applied 1.7.72 payroll synchronization, unread decrement, event categories, colors, and compact typography.")
