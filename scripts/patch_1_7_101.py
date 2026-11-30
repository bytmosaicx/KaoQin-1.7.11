from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# 1) Keep the search input in a stable DOM node. Only the result list is redrawn
# while typing; Android WebView IME focus/cursor is never destroyed per keystroke.
old="""  $('historyList').innerHTML='<div class="history-unread-jump-wrap"><button type="button" class="history-unread-jump" onclick="jumpToNextUnreadHistoryEvent84()" '+(unread?'':'disabled')+'>未读 '+unread+' 条</button><button type="button" class="history-clear-top" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button></div>'+historySearchMarkup88()+section('events','全部操作事件',filteredEvents,eventPages);
  refreshDeletedCountdowns();"""
new="""  const historyRoot=$('historyList');
  let searchHost=document.getElementById('historySearchHost101');
  let resultsHost=document.getElementById('historySearchResults101');
  if(!searchHost||!resultsHost||searchHost.parentNode!==historyRoot){
    historyRoot.innerHTML='<div id="historySearchHost101"></div><div id="historySearchResults101"></div>';
    searchHost=document.getElementById('historySearchHost101');
    resultsHost=document.getElementById('historySearchResults101');
    searchHost.innerHTML='<div class="history-unread-jump-wrap"><button type="button" class="history-unread-jump" onclick="jumpToNextUnreadHistoryEvent84()" '+(unread?'':'disabled')+'>未读 '+unread+' 条</button><button type="button" class="history-clear-top" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button></div>'+historySearchMarkup88();
  }else{
    const unreadButton=searchHost.querySelector('.history-unread-jump');
    if(unreadButton){unreadButton.textContent='未读 '+unread+' 条';unreadButton.disabled=!unread}
    const clearButton=searchHost.querySelector('.history-clear-top');
    if(clearButton)clearButton.disabled=!unread;
  }
  resultsHost.innerHTML=section('events','全部操作事件',filteredEvents,eventPages);
  refreshDeletedCountdowns();"""
if old not in s: raise SystemExit('1.7.101: history root render anchor missing')
s=s.replace(old,new,1)

# 2) Search against the same visible labels and timestamps used by each rendered row,
# plus all structured fields/snapshot data.
oldhay=""" const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
newhay=""" const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const snap=e.exportSnapshot&&typeof e.exportSnapshot==='object'?e.exportSnapshot:{};
 const meta=[snap.type,snap.kind,snap.category,snap.title,snap.name,e.detail].filter(Boolean).join(' ');
 const visibleLabel=e.type==='导出汇总'?(/工资|薪资|payroll/i.test(meta)?'导出工资':'导出考勤'):String(e.type||'');
 const visibleTime=typeof formatServerBeijingTime72==='function'?formatServerBeijingTime72(e.date||e.paymentDate||''):'';
 const hay=[visibleLabel,e.type,e.name,p&&p.name,e.date,e.paymentDate,visibleTime,e.detail,e.note,e.amount,e.method,snapshot,meta].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
if oldhay not in s: raise SystemExit('1.7.101: search matcher haystack anchor missing')
s=s.replace(oldhay,newhay,1)

# 3) Re-render only results on typing; preserve search input node and Android IME state.
start=s.find('function setHistorySearch88(value){')
end=s.find('\nfunction historySearchCompositionStart100',start)
if start<0 or end<0: raise SystemExit('1.7.101: search handler bounds missing')
newfn="""function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');
 if(window.historySearchComposing100)return;
 historyPages174.events=1;
 renderGlobalEventHistory();
}"""
s=s[:start]+newfn+s[end:]

# 4) Filter menu interactions explicitly refresh the stable search host, while search typing does not.
oldtoggle="function toggleHistoryTypeFilter88(){window.historyFilterOpen88=!window.historyFilterOpen88;renderGlobalEventHistory()}"
newtoggle="""function toggleHistoryTypeFilter88(){window.historyFilterOpen88=!window.historyFilterOpen88;const host=document.getElementById('historySearchHost101');if(host){const u=host.querySelector('.history-unread-jump-wrap');const unread=u?u.outerHTML:'';host.innerHTML=unread+historySearchMarkup88()}else renderGlobalEventHistory()}"""
if oldtoggle not in s: raise SystemExit('1.7.101: filter toggle anchor missing')
s=s.replace(oldtoggle,newtoggle,1)
oldset="function setHistoryTypeFilter88(value){window.historyTypeFilter88=String(value||'全部事件');window.historyFilterOpen88=false;historyPages174.events=1;renderGlobalEventHistory()}"
newset="""function setHistoryTypeFilter88(value){window.historyTypeFilter88=String(value||'全部事件');window.historyFilterOpen88=false;historyPages174.events=1;const host=document.getElementById('historySearchHost101');if(host){const u=host.querySelector('.history-unread-jump-wrap');const unread=u?u.outerHTML:'';host.innerHTML=unread+historySearchMarkup88()}renderGlobalEventHistory()}"""
if oldset not in s: raise SystemExit('1.7.101: filter selection anchor missing')
s=s.replace(oldset,newset,1)

for token in ('historySearchHost101','historySearchResults101','visibleLabel','function setHistorySearch88(value)'):
 if token not in s: raise SystemExit('1.7.101: missing verification '+token)

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 110');b=gt.count("versionName '1.7.100'")
if a!=1 or b!=1: raise SystemExit(f'1.7.101: wrong base version ({a},{b})')
gt=gt.replace('versionCode 110','versionCode 111',1).replace("versionName '1.7.100'","versionName '1.7.101'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.101: stable search DOM, category-preserving live results, visible-text search applied')
