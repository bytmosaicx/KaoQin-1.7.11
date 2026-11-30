from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Replace legacy category dropdown with independent quick-chip AND free-text filtering.
a=s.find('function historyEventMatchesSearch88(e){')
b=s.find('\nfunction historySearchMarkup88(){',a)
if a<0 or b<0: raise SystemExit('1.7.102: history matcher bounds missing')
matcher="""function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const tag=String(window.historyQuickTag102||'全部');
 const type=String(e.type||'');
 let tagMatch=true;
 if(tag==='添加')tagMatch=type==='添加人员';
 else if(tag==='删除')tagMatch=type==='删除人员'||type==='永久删除人员'||type==='恢复删除人员'||/删除/.test(type);
 else if(tag==='停用')tagMatch=type==='停用人员'||/停用/.test(type);
 if(!tagMatch)return false;
 if(!q)return true;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const visibleTime=typeof formatServerBeijingTime72==='function'?formatServerBeijingTime72(e.date||e.paymentDate||''):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,visibleTime,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);
}"""
s=s[:a]+matcher+s[b:]

a=s.find('function historySearchMarkup88(){')
b=s.find('\nfunction setHistorySearch88',a)
if a<0 or b<0: raise SystemExit('1.7.102: search markup bounds missing')
markup="""function historySearchMarkup88(){
 const q=esc(window.historySearchQuery88||'');
 const selected=String(window.historyQuickTag102||'全部');
 const tags=['全部','添加','删除','停用'];
 const chips='<div class="history-quick-tags-102">'+tags.map(x=>'<button type="button" data-history-tag="'+x+'" class="history-quick-chip-102 '+(selected===x?'active':'')+'" onclick="setHistoryQuickTag102(this.dataset.historyTag)">'+x+'</button>').join('')+'</div>';
 return '<div class="history-search-wrap-188"><div class="history-search-input-wrap-188"><span class="history-search-icon-188">⌕</span><input id="historyEventSearch88" type="search" value="'+q+'" placeholder="搜索：成员 / 操作类型 / 关键词" oncompositionstart="historySearchCompositionStart100()" oncompositionend="historySearchCompositionEnd100(this)" oninput="setHistorySearch88(this.value)"></div>'+chips+'</div>';
}"""
s=s[:a]+markup+s[b:]

# Keep chip selection independent from the query and never recreate the input node on tap.
s=s.replace("window.historyTypeFilter88=window.historyTypeFilter88||'';","window.historyTypeFilter88='';\nwindow.historyQuickTag102=window.historyQuickTag102||'全部';\nwindow.historySearchTimer102=window.historySearchTimer102||null;",1)
a=s.find('function setHistorySearch88(value){')
b=s.find('\nfunction historySearchCompositionStart100',a)
if a<0 or b<0: raise SystemExit('1.7.102: search setter bounds missing')
handlers="""function setHistoryQuickTag102(value){
 const allowed=['全部','添加','删除','停用'];
 window.historyQuickTag102=allowed.includes(String(value))?String(value):'全部';
 historyPages174.events=1;
 document.querySelectorAll('.history-quick-chip-102').forEach(button=>{
  button.classList.toggle('active',button.getAttribute('data-history-tag')===window.historyQuickTag102);
 });
 renderGlobalEventHistory();
}
function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');
 if(window.historySearchComposing100)return;
 if(window.historySearchTimer102)clearTimeout(window.historySearchTimer102);
 window.historySearchTimer102=setTimeout(function(){
  window.historySearchTimer102=null;
  historyPages174.events=1;
  renderGlobalEventHistory();
 },300);
}"""
s=s[:a]+handlers+s[b:]

# IME composition end schedules the same debounce instead of forcing an immediate redraw/refocus.
a=s.find('function historySearchCompositionEnd100(input){')
b=s.find('\n}',a)
if a<0 or b<0: raise SystemExit('1.7.102: IME composition end bounds missing')
ime="""function historySearchCompositionEnd100(input){
 window.historySearchComposing100=false;
 window.historySearchQuery88=String(input&&input.value||'');
 setHistorySearch88(window.historySearchQuery88);
}"""
s=s[:a]+ime+s[b+2:]

# Render a centered, friendly empty state when no records match both filters.
old="""  resultsHost.innerHTML=section('events','全部操作事件',filteredEvents,eventPages);"""
new="""  resultsHost.innerHTML=filteredEvents.length?section('events','全部操作事件',filteredEvents,eventPages):'<div class="history-empty-state-102"><div class="history-empty-icon-102">⌕</div><div class="history-empty-title-102">暂无匹配的操作记录</div></div>';"""
if old not in s: raise SystemExit('1.7.102: result render anchor missing')
s=s.replace(old,new,1)

# Hide Android keyboard when the user starts scrolling the result list.
helper="""function bindHistoryKeyboardDismiss102(){
 const host=document.getElementById('historySearchResults101');
 if(!host||host.dataset.keyboardDismissBound102==='1')return;
 host.dataset.keyboardDismissBound102='1';
 const dismiss=function(){const input=document.getElementById('historyEventSearch88');if(input&&document.activeElement===input)input.blur()};
 host.addEventListener('touchstart',dismiss,{passive:true});
 host.addEventListener('wheel',dismiss,{passive:true});
 host.addEventListener('scroll',dismiss,{passive:true});
}
"""
if 'function bindHistoryKeyboardDismiss102' not in s:
 pos=s.find('function renderGlobalEventHistory(){')
 if pos<0: raise SystemExit('1.7.102: history renderer missing')
 s=s[:pos]+helper+s[pos:]
oldcall="""  resultsHost.innerHTML=filteredEvents.length?section('events','全部操作事件',filteredEvents,eventPages):'<div class="history-empty-state-102"><div class="history-empty-icon-102">⌕</div><div class="history-empty-title-102">暂无匹配的操作记录</div></div>';
  refreshDeletedCountdowns();"""
newcall=oldcall.replace('  refreshDeletedCountdowns();','  bindHistoryKeyboardDismiss102();\n  refreshDeletedCountdowns();')
if oldcall not in s: raise SystemExit('1.7.102: result refresh anchor missing')
s=s.replace(oldcall,newcall,1)

s=re.sub(r'<style id="history-chinese-filter-198">.*?</style>','',s,flags=re.S)
css="""<style id="history-quick-tags-102">
#history .history-search-wrap-188{display:flex!important;flex-direction:column!important;align-items:stretch!important;gap:9px!important;width:100%!important;margin:0 0 12px!important}
#history .history-search-input-wrap-188{width:100%!important;min-width:0!important;flex:0 0 44px!important;box-sizing:border-box!important}
#history .history-quick-tags-102{display:flex;align-items:center;gap:8px;width:100%;overflow-x:auto;padding:1px 0 4px;scrollbar-width:none}
#history .history-quick-tags-102::-webkit-scrollbar{display:none}
#history .history-quick-chip-102{flex:1 0 0;min-width:0;height:38px;padding:0 8px;border:0;border-radius:22px;background:#edf6f1;color:#176b55;font-size:13px;font-weight:700;white-space:nowrap}
#history .history-quick-chip-102.active{background:#08795b;color:#fff}
#history .history-empty-state-102{min-height:260px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;text-align:center;color:#7f8983}
#history .history-empty-icon-102{width:76px;height:76px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:#edf6f1;color:#7cad91;font-size:48px;line-height:1}
#history .history-empty-title-102{font-size:15px;font-weight:700;color:#4d5952}
</style>"""
s=re.sub(r'<style id="history-quick-tags-102">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)

for token in ('historyQuickTag102','historySearchTimer102','history-quick-tags-102','history-empty-state-102','bindHistoryKeyboardDismiss102','},300);'):
 if token not in s: raise SystemExit('1.7.102: missing verification marker '+token)
s=s.replace('筛选⌄','')
if '筛选⌄' in s: raise SystemExit('1.7.102: legacy dropdown markup remains')

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 111');b=gt.count("versionName '1.7.101'")
if a!=1 or b!=1: raise SystemExit(f'1.7.102: expected 1.7.101/versionCode 111 base ({a},{b})')
gt=gt.replace('versionCode 111','versionCode 112',1).replace("versionName '1.7.101'","versionName '1.7.102'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.102: 300ms debounce, centered empty state, stable search node, keyboard dismissal and additive quick chips applied')
