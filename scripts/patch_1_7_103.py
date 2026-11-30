from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Search has absolute priority: a non-empty query searches every event, ignoring chips.
a=s.find('function historyEventMatchesSearch88(e){')
b=s.find('\nfunction historySearchMarkup88(){',a)
if a<0 or b<0: raise SystemExit('1.7.103: matcher bounds missing')
matcher="""function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const tag=String(window.historyQuickTag102||'全部');
 const type=String(e.type||'');
 // A typed query is global: never apply the selected category to it.
 if(!q){
  if(tag==='添加'&&type!=='添加人员')return false;
  if(tag==='删除'&&type!=='删除人员'&&type!=='永久删除人员'&&type!=='恢复删除人员'&&!/删除/.test(type))return false;
  if(tag==='停用'&&type!=='停用人员'&&!/停用/.test(type))return false;
  return true;
 }
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const snap=e.exportSnapshot&&typeof e.exportSnapshot==='object'?e.exportSnapshot:{};
 const meta=[snap.type,snap.kind,snap.category,snap.title,snap.name,e.detail,e.note].filter(Boolean).join(' ');
 const visibleLabel=type==='导出汇总'?(/工资|薪资|payroll/i.test(meta)?'导出工资':'导出考勤'):type;
 const visibleTime=typeof formatServerBeijingTime72==='function'?formatServerBeijingTime72(e.date||e.paymentDate||''):'';
 // Explicitly search member name, operation type and event details (including amount/date).
 const hay=[p&&p.name,e.name,visibleLabel,e.type,e.detail,e.note,e.date,e.paymentDate,visibleTime,e.amount,e.method,e.description,e.title,e.content,snapshot,meta].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);
}"""
s=s[:a]+matcher+s[b:]

# Keep the user's chosen chip, but visibly disable all chips during global search.
old="const chips='<div class=\"history-quick-tags-102\">'+tags.map(x=>'<button type=\"button\" data-history-tag=\"'+x+'\" class=\"history-quick-chip-102 '+(selected===x?'active':'')+'\" onclick=\"setHistoryQuickTag102(this.dataset.historyTag)\">'+x+'</button>').join('')+'</div>';"
new="const searching=String(window.historySearchQuery88||'').trim().length>0;\n const chips='<div class=\"history-quick-tags-102 '+(searching?'search-disabled':'')+'\">'+tags.map(x=>'<button type=\"button\" '+(searching?'disabled aria-disabled=\"true\"':'')+' data-history-tag=\"'+x+'\" class=\"history-quick-chip-102 '+(selected===x&&!searching?'active':'')+'\" onclick=\"setHistoryQuickTag102(this.dataset.historyTag)\">'+x+'</button>').join('')+'</div>';"
if old not in s: raise SystemExit('1.7.103: chip markup anchor missing')
s=s.replace(old,new,1)
live="""function syncHistorySearchChipState88(){
 const searching=String(window.historySearchQuery88||'').trim().length>0;
 const wrap=document.querySelector('#history .history-quick-tags-102');
 if(!wrap)return;
 wrap.classList.toggle('search-disabled',searching);
 wrap.querySelectorAll('.history-quick-chip-102').forEach(button=>{
  button.disabled=searching;
  button.setAttribute('aria-disabled',searching?'true':'false');
  button.classList.toggle('active',!searching&&button.getAttribute('data-history-tag')===String(window.historyQuickTag102||'全部'));
 });
}
"""
if 'function syncHistorySearchChipState88' not in s:
 pos=s.find('function openHistory(personId=null){')
 if pos<0: raise SystemExit('1.7.103: openHistory insertion point missing')
 s=s[:pos]+live+s[pos:]
setter="""function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');
 syncHistorySearchChipState88();
 if(window.historySearchComposing100)return;
 if(window.historySearchTimer102)clearTimeout(window.historySearchTimer102);
 window.historySearchTimer102=setTimeout(function(){
  window.historySearchTimer102=null;
  historyPages174.events=1;
  renderGlobalEventHistory();
  syncHistorySearchChipState88();
 },300);
}
"""
a=s.find('function setHistorySearch88(value){')
b=s.find('\nfunction historySearchCompositionStart100',a)
if a<0 or b<0: raise SystemExit('1.7.103: search setter bounds missing')
s=s[:a]+setter+s[b:]
# On query changes, update chip disabled/active UI in place after the debounce render.
old="  historyPages174.events=1;\n  renderGlobalEventHistory();\n },300);"
new="  historyPages174.events=1;\n  renderGlobalEventHistory();\n },300);"
if old not in s: raise SystemExit('1.7.103: debounce handler anchor missing')

# Add immediate UI state synchronization without touching the stable search input node.
oldcss="#history .history-quick-chip-102.active{background:#08795b;color:#fff}"
newcss=oldcss+"\n#history .history-quick-tags-102.search-disabled{opacity:.5!important;filter:grayscale(1)!important}\n#history .history-quick-tags-102.search-disabled .history-quick-chip-102{background:#e5e7eb!important;color:#8a8f98!important;opacity:.5!important;filter:grayscale(1)!important}\n#history .history-quick-tags-102.search-disabled .history-quick-chip-102.active{background:#e5e7eb!important;color:#8a8f98!important}\n#history .history-quick-chip-102:disabled{cursor:default;pointer-events:none}"
if oldcss not in s: raise SystemExit('1.7.103: chip CSS anchor missing')
s=s.replace(oldcss,newcss,1)

# Returning to history always clears query, restores 全部, and clears any pending debounce.
a=s.find('function openHistory(personId=null){')
if a<0: raise SystemExit('1.7.103: openHistory entry point missing')
brace=s.find('{',a); depth=0; end=None
for i in range(brace,len(s)):
 if s[i]=='{': depth+=1
 elif s[i]=='}':
  depth-=1
  if depth==0: end=i+1; break
if end is None: raise SystemExit('1.7.103: malformed openHistory function')
fn=s[a:end]
needle="window.historySearchQuery88='';"
if needle not in fn: raise SystemExit('1.7.103: history entry search reset missing')
if 'window.historyQuickTag102=\'全部\'' not in fn:
 fn=fn.replace(needle,needle+"\n  window.historyQuickTag102='全部';\n  if(window.historySearchTimer102){clearTimeout(window.historySearchTimer102);window.historySearchTimer102=null;}\n  const oldSearch=document.getElementById('historyEventSearch88');if(oldSearch)oldSearch.value='';",1)
s=s[:a]+fn+s[end:]

# Verify key behavior markers and preserve previous 300ms debounce/empty-state/keyboard handlers.
for token in ('if(!q){','const searching=','search-disabled','window.historyQuickTag102=\'全部\'','historySearchTimer102','history-empty-state-102','bindHistoryKeyboardDismiss102','},300);'):
 if token not in s: raise SystemExit('1.7.103: missing verification marker '+token)

gt=g.read_text(encoding='utf-8')
if gt.count('versionCode 112')!=1 or gt.count("versionName '1.7.102'")!=1:
 raise SystemExit('1.7.103: expected 1.7.102/versionCode 112 base')
gt=gt.replace('versionCode 112','versionCode 113',1).replace("versionName '1.7.102'","versionName '1.7.103'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.103: global search priority, member/type/detail matching, disabled chips during search, reset-to-All on history entry applied')
