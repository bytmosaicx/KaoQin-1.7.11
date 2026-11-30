from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Replace the legacy type-dropdown matcher with a single independent quick-tag
# predicate AND the free-text search predicate.
a=s.find('function historyEventMatchesSearch88(e){')
b=s.find('\nfunction historySearchMarkup88(){',a)
if a<0 or b<0: raise SystemExit('1.7.102: history search matcher bounds missing')
matcher="""function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const tag=String(window.historyQuickTag102||'全部');
 const type=String(e.type||'');
 let tagMatch=true;
 if(tag==='添加')tagMatch=type==='添加人员';
 else if(tag==='删除')tagMatch=type==='删除人员'||type==='永久删除人员'||/删除/.test(type);
 else if(tag==='停用')tagMatch=type==='停用人员'||/停用/.test(type);
 if(!tagMatch)return false;
 if(!q)return true;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);
}"""
s=s[:a]+matcher+s[b:]

# Full-width stable search input, followed by four mutually exclusive quick chips.
a=s.find('function historySearchMarkup88(){')
b=s.find('\nfunction setHistorySearch88',a)
if a<0 or b<0: raise SystemExit('1.7.102: search markup bounds missing')
markup="""function historySearchMarkup88(){
 const q=esc(window.historySearchQuery88||'');
 const selected=String(window.historyQuickTag102||'全部');
 const tags=['全部','添加','删除','停用'];
 const chips='<div class="history-quick-tags-102">'+tags.map(x=>'<button type="button" class="history-quick-chip-102 '+(selected===x?'active':'')+'" onclick="setHistoryQuickTag102(\\''+x+'\\')">'+x+'</button>').join('')+'</div>';
 return '<div class="history-search-wrap-188"><div class="history-search-input-wrap-188"><span class="history-search-icon-188">⌕</span><input id="historyEventSearch88" type="search" value="'+q+'" placeholder="搜索：成员 / 操作类型 / 关键词" oncompositionstart="historySearchCompositionStart100()" oncompositionend="historySearchCompositionEnd100(this)" oninput="setHistorySearch88(this.value)"></div>'+chips+'</div>';
}"""
s=s[:a]+markup+s[b:]

# Remove all legacy category dropdown state and install quick-tag state.
s=s.replace("window.historyTypeFilter88=window.historyTypeFilter88||'';","window.historyTypeFilter88='';\nwindow.historyQuickTag102=window.historyQuickTag102||'全部';",1)
# Add chip callback before the existing search setter.
marker='function setHistorySearch88(value){'
if marker not in s: raise SystemExit('1.7.102: search setter insertion point missing')
callback="""function setHistoryQuickTag102(value){
 const allowed=['全部','添加','删除','停用'];
 window.historyQuickTag102=allowed.includes(String(value))?String(value):'全部';
 historyPages174.events=1;
 const host=document.getElementById('historySearchHost101');
 if(host){
  const unread=host.querySelector('.history-unread-jump-wrap');
  const unreadHtml=unread?unread.outerHTML:'';
  host.innerHTML=unreadHtml+historySearchMarkup88();
 }
 renderGlobalEventHistory();
}
"""
if 'function setHistoryQuickTag102(value)' not in s:
 s=s.replace(marker,callback+marker,1)

# Remove legacy dropdown styling and outside-click listener; the chip row has no menu.
s=re.sub(r'<style id=\"history-chinese-filter-198\">.*?</style>','',s,flags=re.S)
s=re.sub(r'function closeHistoryFilterOutside98[(]ev[)][{].*?window.historyFilterOutsideBound98=true[}]', '', s, flags=re.S)
# Replace legacy dropdown styles with compact, touch-friendly chips.
css="""<style id="history-quick-tags-102">
#history .history-search-wrap-188{display:flex;flex-direction:column;align-items:stretch;gap:9px;width:100%;margin:0 0 12px}
#history .history-search-input-wrap-188{width:100%;min-width:0;box-sizing:border-box}
#history .history-quick-tags-102{display:flex;align-items:center;gap:8px;width:100%;overflow-x:auto;scrollbar-width:none;padding:1px 0 3px}
#history .history-quick-tags-102::-webkit-scrollbar{display:none}
#history .history-quick-chip-102{flex:1 0 0;min-width:0;height:36px;padding:0 10px;border:0;border-radius:18px;background:#edf5f0;color:#28765d;font-size:13px;font-weight:600;white-space:nowrap}
#history .history-quick-chip-102.active{background:#176f55;color:#fff;font-weight:700}
</style>"""
s=re.sub(r'<style id="history-quick-tags-102">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)

for token in ('historyQuickTag102','setHistoryQuickTag102','history-quick-tags-102','全部','添加','删除','停用'):
 if token not in s: raise SystemExit('1.7.102: missing quick-tag verification marker '+token)
if 'history-filter-menu-198' in s or '筛选⌄' in s:
 raise SystemExit('1.7.102: legacy dropdown markup still present')

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 111'); b=gt.count("versionName '1.7.101'")
if a!=1 or b!=1: raise SystemExit(f'1.7.102: expected 1.7.101/versionCode 111 base ({a},{b})')
gt=gt.replace('versionCode 111','versionCode 112',1).replace("versionName '1.7.101'","versionName '1.7.102'",1)
h.write_text(s,encoding='utf-8'); g.write_text(gt,encoding='utf-8')
print('1.7.102: full-width search plus All/Add/Delete/Disable quick chips; search and tag work together')
