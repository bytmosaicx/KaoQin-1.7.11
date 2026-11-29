from pathlib import Path
import re, sys

root = Path(sys.argv[1])
html = root / "app/src/main/assets/index.html"
gradle = root / "app/build.gradle"
s = html.read_text(encoding="utf-8")

# Independent pagination and folding for operation events and deleted people.
start = s.find("function renderGlobalEventHistory(){")
end = s.find("\nfunction showHistoryPaymentDetail", start)
if start < 0 or end < 0:
    end = s.find("\nfunction showGlobalPaymentDetail71", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate history renderer for 1.7.74")

renderer = r"""
let historyPages174={events:1,deleted:1},historyFold174={events:false,deleted:false};
function renderGlobalEventHistory(){
  const all=globalEvents(),read=globalEventReadMap71();
  const unread=all.filter(isGlobalEventInteractive71).filter(e=>!read[e.id]).length;
  const deletedTypes=['删除人员','永久删除人员'];
  const events=all.filter(e=>!deletedTypes.includes(e.type));
  const deleted=all.filter(e=>deletedTypes.includes(e.type));
  const pageSize=10;
  const eventPages=Math.max(1,Math.ceil(events.length/pageSize));
  const deletedPages=Math.max(1,Math.ceil(deleted.length/pageSize));
  historyPages174.events=Math.min(historyPages174.events,eventPages);
  historyPages174.deleted=Math.min(historyPages174.deleted,deletedPages);
  function renderRows(items){
    return items.map(e=>{
      let when=e.type==='工资发放'?formatServerBeijingTime72(e.date||e.paymentDate):formatServerBeijingTime72(e.date);
      const detail=e.type==='工资发放'
        ?money(e.amount)+(e.method?' · '+esc(e.method):'')+(e.note?' · 备注：'+esc(e.note):'')
        :(e.detail?esc(e.detail):'');
      const p=e.personId?people.find(x=>x.id===e.personId):null;
      const can=p&&p.deleted&&deletedManualDeleteAllowed(p.deletedAt);
      const del=e.type==='删除人员'&&p&&p.deleted
        ?'<div class="history-deleted-actions history-event-actions"><div><span class="deleted-countdown" data-deleted-countdown="'+esc(p.deletedAt||'')+'">'+esc(deletedCountdownText(p.deletedAt))+'</span><small class="deleted-countdown-note">后永久自动删除</small></div><button class="light" onclick="event.stopPropagation();restoreDeletedPerson(\''+esc(p.id)+'\')">恢复</button><button class="permanent" data-manual-delete-after="'+(deletedManualDeleteTimestamp(p.deletedAt)||0)+'" '+(can?'':'disabled')+' onclick="event.stopPropagation();permanentlyDeletePerson(\''+esc(p.id)+'\')">'+(can?'永久删除':'满1个月后可删')+'</button></div>':'';
      const interactive=isGlobalEventInteractive71(e),isUnread=interactive&&!read[e.id];
      const action=e.type==='工资发放'
        ?'showGlobalPaymentDetail72(\''+esc(e.id)+'\')'
        :'markGlobalEventRead71(\''+esc(e.id)+'\');renderGlobalEventHistory();openExportHistoryDetail(\''+esc(e.id)+'\')';
      return '<div class="history-event '+(interactive?'history-event-interactive':'')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><div class="history-event-top"><b>'+esc(e.type)+(isUnread?'<span class="history-unread-tag">未读</span>':'')+'</b><span>'+esc(when)+'</span></div><div class="history-event-detail">'+esc(e.name||'未知人员')+(detail?' · '+detail:'')+'</div>'+del+'</div>';
    }).join('');
  }
  function pager(kind,totalPages){
    if(totalPages<=1)return '';
    const current=historyPages174[kind];
    return '<div class="history-pager history-pager-174"><button '+(current<=1?'disabled':'')+' onclick="historyPages174.'+kind+'--;renderGlobalEventHistory()">上一页</button><span>第 '+current+'/'+totalPages+' 页</span><button '+(current>=totalPages?'disabled':'')+' onclick="historyPages174.'+kind+'++;renderGlobalEventHistory()">下一页</button></div>';
  }
  function section(kind,title,items,totalPages){
    const current=historyPages174[kind],slice=items.slice((current-1)*pageSize,current*pageSize);
    const count=items.length,fold=historyFold174[kind];
    return '<section class="history-category-174"><button type="button" class="history-category-head-174" onclick="historyFold174.'+kind+'=!historyFold174.'+kind+';renderGlobalEventHistory()"><span>'+title+'（'+count+' 条）</span><span class="history-category-state-174">'+(fold?'展开⌄':'收起⌃')+'</span></button>'+(fold?'':'<div class="history-event-list">'+(renderRows(slice)||'<div class="empty">暂无记录</div>')+'</div>'+pager(kind,totalPages))+'</section>';
  }
  $('historyTitle').textContent='历史记录';
  $('historyStats').style.display='none';
  $('historyMonth').parentElement.style.display='none';
  $('historySearch').style.display='none';
  $('historyExportBtn').style.display='none';
  $('historyViewTabs').style.display='none';
  $('historyList').innerHTML='<div class="history-event-summary"><b>全部操作事件</b><div class="history-event-summary-actions">'+(unread?'<span class="history-unread-count">未读 '+unread+'</span>':'<span class="history-read-count">全部已读</span>')+'<button type="button" class="history-clear-unread" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button><small>共 '+all.length+' 条</small></div></div>'+section('events','操作记录',events,eventPages)+section('deleted','删除人员',deleted,deletedPages);
  refreshDeletedCountdowns();
}
"""
s = s[:start] + renderer + s[end:]

# The previous global fold control folded both sections together; replace it with the two section controls above.
s = re.sub(r'<script id="history-fold-and-modal-scroll-173">.*?</script>', '', s, flags=re.S)
foldCss = r"""
<style id="history-independent-pages-174">
#history .history-fold-toggle-173{display:none!important}
#history .history-category-174{margin-top:12px;padding:12px;border:1px solid #dfe8e2;border-radius:15px;background:#fff}
#history .history-category-head-174{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px;border:0;border-radius:12px;padding:11px 13px;background:#eef6f1;color:#176b55;font-size:14px;font-weight:700;text-align:left}
#history .history-category-state-174{color:#628276;font-size:12px;white-space:nowrap}
#history .history-category-174 .history-event-list{margin-top:10px;display:flex;flex-direction:column;gap:8px}
#history .history-category-174 .history-event{padding:10px 12px}
#history .history-category-174 .history-event-top>b{font-size:14px}
#history .history-category-174 .history-event-top>span{font-size:10px}
#history .history-category-174 .history-event-detail{font-size:12px}
#history .history-category-174 .history-pager-174{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:10px;padding:0 2px}
#history .history-category-174 .history-pager-174 button{border:0;border-radius:18px;padding:8px 13px;background:#eaf4ee;color:#176b55;font-size:12px;font-weight:700}
#history .history-category-174 .history-pager-174 button:disabled{opacity:.35}
#history .history-category-174 .history-pager-174 span{font-size:12px;color:#7c8781}
#history .history-event:not(.history-event-interactive) .history-event-top>b,
#history .history-event:not(.history-event-interactive) .history-event-detail{color:#89918c!important}
#history .history-event-interactive .history-event-top>b,
#history .history-event-interactive .history-event-detail{color:#16845f}
#history .history-unread-count,#history .history-unread-tag{color:#d93636;background:#fff0ef}
</style>
"""
s = re.sub(r'<style id="history-independent-pages-174">.*?</style>', '', s, flags=re.S)
s = s.replace("</head>", foldCss + "\n</head>", 1)
if "history-independent-pages-174" not in s or "historyPages174" not in s:
    raise SystemExit("1.7.74 history markers missing")

html.write_text(s, encoding="utf-8")
g = gradle.read_text(encoding="utf-8")
g, a = re.subn(r"versionCode\s+83", "versionCode 84", g, count=1)
g, b = re.subn(r"versionName\s+['\"]1\.7\.73['\"]", "versionName '1.7.74'", g, count=1)
if a != 1 or b != 1:
    raise SystemExit("Expected 1.7.73 / versionCode 83 before 1.7.74")
gradle.write_text(g, encoding="utf-8")
print("Applied 1.7.74: separate foldable categories and independent pagination.")
