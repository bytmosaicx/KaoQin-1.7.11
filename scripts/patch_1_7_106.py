from pathlib import Path
import re,sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
gt=g.read_text(encoding='utf-8')

# The native clear affordance on type=search can emit a "search" event in
# Android WebView without the same input sequence as typed text. Normalize all
# clear/change paths through one handler and render empty-query state immediately.
a=s.find('function setHistorySearch88(value){')
b=s.find('\nfunction historySearchCompositionStart100',a)
if a<0 or b<0:
    raise SystemExit('1.7.106: search setter bounds missing')
setter="""function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');
 syncHistorySearchChipState88();
 if(window.historySearchComposing100)return;
 if(window.historySearchTimer102){clearTimeout(window.historySearchTimer102);window.historySearchTimer102=null;}
 historyPages174.events=1;
 // Clearing the query must restore the quick chips immediately, not after a
 // delayed repaint or a screen re-entry.
 if(!String(window.historySearchQuery88||'').trim()){
  renderGlobalEventHistory();
  syncHistorySearchChipState88();
  return;
 }
 window.historySearchTimer102=setTimeout(function(){
  window.historySearchTimer102=null;
  historyPages174.events=1;
  renderGlobalEventHistory();
  syncHistorySearchChipState88();
 },300);
}"""
s=s[:a]+setter+s[b:]

# Catch the Android WebView native search-clear event as well as ordinary input.
listener="""
function bindHistorySearchClearEvents106(){
 const host=document.getElementById('history');
 if(!host||host.dataset.searchClearEvents106==='1')return;
 host.dataset.searchClearEvents106='1';
 const sync=function(event){
  const input=event&&event.target;
  if(!input||input.id!=='historyEventSearch88')return;
  const value=String(input.value||'');
  if(value!==String(window.historySearchQuery88||''))setHistorySearch88(value);
 };
 ['input','search','change','keyup'].forEach(type=>host.addEventListener(type,sync,true));
}
"""
if 'function bindHistorySearchClearEvents106' not in s:
    pos=s.find('function historySearchCompositionStart100')
    if pos<0: raise SystemExit('1.7.106: composition handler insertion point missing')
    s=s[:pos]+listener+'\n'+s[pos:]

# Bind after every history render; function is idempotent and preserves the stable input node.
needle='function renderGlobalEventHistory(){'
pos=s.find(needle)
if pos<0: raise SystemExit('1.7.106: history renderer missing')
# Add binding at the start of the renderer body.
brace=s.find('{',pos)
s=s[:brace+1]+"\n  bindHistorySearchClearEvents106();"+s[brace+1:]

# The search field must remain type=search so Android exposes its native clear affordance.
if not re.search(r'<input[^>]*id="historyEventSearch88"[^>]*type="search"',s):
    # Attribute order may differ; accept either order.
    if not re.search(r'<input[^>]*type="search"[^>]*id="historyEventSearch88"',s):
        raise SystemExit('1.7.106: search input/type=search anchor missing')

for token in ('bindHistorySearchClearEvents106','addEventListener(type,sync,true)','if(!String(window.historySearchQuery88||\'\').trim())','syncHistorySearchChipState88();'):
    if token not in s: raise SystemExit('1.7.106: verification marker missing: '+token)

if gt.count("versionName '1.7.103'")!=1 or gt.count('versionCode 113')!=1:
    raise SystemExit('1.7.106: expected 1.7.103/versionCode 113 base')
gt=gt.replace("versionName '1.7.103'","versionName '1.7.106'",1).replace('versionCode 113','versionCode 116',1)
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.106: native search-clear event handling and immediate quick-chip restoration applied')
