from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Replace the combined dropdown filter with independent quick-tag and text predicates.
a=s.find('function historyEventMatchesSearch88(e){')
b=s.find('\nfunction historySearchMarkup88(){',a)
if a<0 or b<0: raise SystemExit('1.7.102: history matcher bounds missing')
matcher="""function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const tag=String(window.historyQuickTag102||'全部');
 const type=String(e.type||'');
 if(tag==='添加'&&type!=='添加人员')return false;
 if(tag==='删除'&&type!=='删除人员'&&type!=='永久删除人员'&&!/删除/.test(type))return false;
 if(tag==='停用'&&type!=='停用人员'&&!/停用/.test(type))return false;
 if(!q)return true;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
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

# The existing 1.7.101 renderer preserves the search DOM; only update the active chip state.
s=s.replace("window.historyTypeFilter88=window.historyTypeFilter88||'';","window.historyTypeFilter88='';\nwindow.historyFilterOpen88=false;\nwindow.historyQuickTag102=window.historyQuickTag102||'全部';",1)
marker='function setHistorySearch88(value){'
if marker not in s: raise SystemExit('1.7.102: search setter missing')
callback="""function setHistoryQuickTag102(value){
 const allowed=['全部','添加','删除','停用'];
 window.historyQuickTag102=allowed.includes(String(value))?String(value):'全部';
 historyPages174.events=1;
 document.querySelectorAll('.history-quick-chip-102').forEach(button=>button.classList.toggle('active',button.getAttribute('data-history-tag')===window.historyQuickTag102));
 renderGlobalEventHistory();
}
"""
s=s.replace(marker,callback+marker,1)

# Remove obsolete dropdown handlers and styles so no hidden filter UI remains.
a=s.find('function toggleHistoryTypeFilter88(){')
b=s.find('function showAutoDeletedDetail95',a)
if a>=0 and b>a:s=s[:a]+s[b:]
s=re.sub(r'<style id="history-chinese-filter-198">.*?</style>','',s,flags=re.S)

css="""<style id="history-quick-tags-102">
#history .history-search-wrap-188{display:flex!important;flex-direction:column!important;align-items:stretch!important;gap:9px!important;width:100%!important;margin:0 0 12px!important}
#history .history-search-input-wrap-188{width:100%!important;min-width:0!important;box-sizing:border-box!important}
#history .history-quick-tags-102{display:flex;align-items:center;gap:8px;width:100%;padding:1px 0 3px}
#history .history-quick-chip-102{flex:1 1 0;min-width:0;height:38px;padding:0 8px;border:0;border-radius:22px;background:#edf6f1;color:#176b55;font-size:13px;font-weight:700;white-space:nowrap}
#history .history-quick-chip-102.active{background:#08795b;color:#fff}
</style>"""
s=re.sub(r'<style id="history-quick-tags-102">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
s=s.replace('筛选⌄','')

for token in ('historyQuickTag102','setHistoryQuickTag102','history-quick-tags-102','全部','添加','删除','停用'):
 if token not in s: raise SystemExit('1.7.102: missing marker '+token)
if 'history-filter-menu-198' in s or '筛选⌄' in s: raise SystemExit('1.7.102: legacy dropdown remains')

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 111'); b=gt.count("versionName '1.7.101'")
if a!=1 or b!=1: raise SystemExit(f'1.7.102: expected 1.7.101/versionCode 111 base ({a},{b})')
gt=gt.replace('versionCode 111','versionCode 112',1).replace("versionName '1.7.101'","versionName '1.7.102'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.102: full-width search plus four quick tags, preserving search DOM and combined filtering')
