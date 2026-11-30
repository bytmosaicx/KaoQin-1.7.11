from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
a=s.find('function renderGlobalEventHistory(){')
b=s.find(chr(10)+'function showHistoryPaymentDetail',a)
if a<0 or b<0: raise SystemExit('1.7.88: cannot isolate history renderer')
renderer=s[a:b]

# Search across the full operation log, including member, operation, time and detail fields.
helper=r"""
window.historySearchQuery88=window.historySearchQuery88||'';
window.historyTypeFilter88=window.historyTypeFilter88||'';
window.historyFilterOpen88=!!window.historyFilterOpen88;
function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const type=String(window.historyTypeFilter88||'');
 if(type&&e.type!==type)return false;
 if(!q)return true;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,JSON.stringify(e.exportSnapshot||{})].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);
}
function historySearchMarkup88(){
 const q=esc(window.historySearchQuery88||'');
 const options=['添加人员','删除人员','永久删除人员','恢复人员','恢复删除人员','停用人员','工资发放','导出考勤','导出工资','导出汇总'];
 return '<div class="history-search-wrap-188"><div class="history-search-input-wrap-188"><span class="history-search-icon-188">⌕</span><input id="historyEventSearch88" type="search" value="'+q+'" placeholder="搜索：成员 / 操作类型 / 关键词" oninput="setHistorySearch88(this.value)"></div><button type="button" class="history-search-filter-188" onclick="toggleHistoryTypeFilter88()" aria-label="筛选">☷</button>'+(window.historyFilterOpen88?'<select class="history-type-filter-188" aria-label="操作类型筛选" onchange="setHistoryTypeFilter88(this.value)"><option value="">全部操作类型</option>'+options.map(x=>'<option value="'+x+'" '+(window.historyTypeFilter88===x?'selected':'')+'>'+x+'</option>').join('')+'</select>':'')+'</div>';
}
function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');historyPages174.events=1;renderGlobalEventHistory();
 const input=document.getElementById('historyEventSearch88');
 if(input){input.focus();input.setSelectionRange(input.value.length,input.value.length)}
}
function toggleHistoryTypeFilter88(){window.historyFilterOpen88=!window.historyFilterOpen88;renderGlobalEventHistory()}
function setHistoryTypeFilter88(value){window.historyTypeFilter88=String(value||'');historyPages174.events=1;renderGlobalEventHistory()}
"""
if 'function historyEventMatchesSearch88(e)' not in s:
 pos=s.find('function renderGlobalEventHistory(){')
 s=s[:pos]+helper+s[pos:]

# Recalculate offsets because the helper was inserted before the renderer.
a=s.find('function renderGlobalEventHistory(){')
b=s.find('\\nfunction showHistoryPaymentDetail',a)
if a<0 or b<0: raise SystemExit('1.7.88: renderer offsets invalid after helper insertion')
renderer=s[a:b]

renderer=renderer.replace(
 "const events=all;",
 "const events=all;" + chr(10) + "  const filteredEvents=events.filter(historyEventMatchesSearch88);",
 1)
renderer=renderer.replace("Math.ceil(events.length/pageSize)","Math.ceil(filteredEvents.length/pageSize)",1)
renderer=renderer.replace("section('events','全部操作事件',events,eventPages)","section('events','全部操作事件',filteredEvents,eventPages)",1)
if "const filteredEvents=events.filter(historyEventMatchesSearch88);" not in renderer:
 raise SystemExit('1.7.88: event list filtering insertion failed')
if "section('events','全部操作事件',filteredEvents,eventPages)" not in renderer:
 raise SystemExit('1.7.88: filtered event section not found')
# Insert search controls directly below unread and clear controls.
needle="</div>'+section('events'"
if needle not in renderer:
 raise SystemExit('1.7.88: unread/clear header insertion point not found')
renderer=renderer.replace(needle,"</div>'+historySearchMarkup88()+section('events'",1)
s=s[:a]+renderer+s[b:]

css="""<style id="history-search-font-188">
#history .history-search-wrap-188{position:relative;display:flex;align-items:center;gap:8px;margin:0 0 12px;flex-wrap:wrap}
#history .history-search-input-wrap-188{flex:1;min-width:0;height:44px;display:flex;align-items:center;gap:8px;padding:0 12px;border:1px solid #dfe7e2;border-radius:14px;background:#fff;box-sizing:border-box}
#history .history-search-icon-188{font-size:23px;line-height:1;color:#548b74}
#history .history-search-input-wrap-188 input{width:100%;min-width:0;border:0;outline:0;background:transparent;color:#34483d;font-size:12px}
#history .history-search-input-wrap-188 input::placeholder{color:#89938d}
#history .history-search-filter-188{height:44px;min-width:48px;border:0;border-radius:14px;background:#eef6f1;color:#176b55;font-size:22px}
#history .history-type-filter-188{flex-basis:100%;width:100%;height:40px;padding:0 12px;border:1px solid #dfe7e2;border-radius:12px;background:#fff;color:#176b55;font-size:12px}
#history .history-event-compact-time{font-size:8px!important}
#history .history-event-compact-label{font-size:9px!important}
#history .history-event-compact-arrow{font-size:19px!important}
#history .history-category-174 .history-category-head-174{font-size:12px}
#history .history-unread-jump,#history .history-clear-top{font-size:10px!important}
#history .history-category-174 .history-pager-174 span,
#history .history-category-174 .history-pager-174 button{font-size:10px}
</style>"""
s=re.sub(r'<style id="history-search-font-188">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)

for token in ('historySearchMarkup88()','historyEventMatchesSearch88','setHistorySearch88','history-search-font-188'):
 if token not in s: raise SystemExit('1.7.88: required search/font marker missing: '+token)

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+97','versionCode 98',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.87'","versionName '1.7.88'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.88: expected 1.7.87 / versionCode 97 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.88: history search/filter and two-step smaller typography applied')
