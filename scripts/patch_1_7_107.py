from pathlib import Path
import sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
# Reset only on a real hidden -> visible transition of the independent history page.
# This avoids wiping the query while the user is typing or while results re-render.
helper = r"""
function resetHistoryPageEntry107(){
 if(window.historySearchTimer102){clearTimeout(window.historySearchTimer102);window.historySearchTimer102=null;}
 window.historySearchComposing100=false;
 window.historySearchQuery88='';
 window.historyQuickTag102='全部';
 const input=document.getElementById('historyEventSearch88');
 if(input){input.value='';try{input.blur()}catch(e){}}
 if(document.activeElement&&typeof document.activeElement.blur==='function'){
  try{document.activeElement.blur()}catch(e){}
 }
 try{
  const active=document.activeElement;
  if(active&&active.tagName==='INPUT'&&typeof active.blur==='function')active.blur();
 }catch(e){}
 if(typeof syncHistorySearchChipState88==='function')syncHistorySearchChipState88();
 if(typeof renderGlobalEventHistory==='function')renderGlobalEventHistory();
}
function bindHistoryPageEntryLifecycle107(){
 if(window.historyPageEntryLifecycle107Bound)return;
 window.historyPageEntryLifecycle107Bound=true;
 let wasVisible=false;
 const isVisible=function(){
  const page=document.getElementById('history');
  if(!page)return false;
  const style=window.getComputedStyle(page);
  const rect=page.getBoundingClientRect();
  return style.display!=='none'&&style.visibility!=='hidden'&&rect.width>0&&rect.height>0;
 };
 const check=function(){
  const visible=isVisible();
  if(visible&&!wasVisible)resetHistoryPageEntry107();
  wasVisible=visible;
 };
 const observer=new MutationObserver(check);
 observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,attributeFilter:['class','style','hidden','aria-hidden']});
 document.addEventListener('visibilitychange',check,true);
 window.addEventListener('pageshow',check,true);
 check();
}
"""
if 'function resetHistoryPageEntry107' not in s:
 pos=s.find('function renderGlobalEventHistory(){')
 if pos<0: raise SystemExit('1.7.107: history renderer anchor missing')
 s=s[:pos]+helper+'\n'+s[pos:]
# Bind once after DOM is available, independent of whether the history page was initially hidden.
boot = """
(function(){
 const start=function(){bindHistoryPageEntryLifecycle107()};
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});
 else start();
})();
"""
if 'bindHistoryPageEntryLifecycle107()' not in s[s.find('function bindHistoryPageEntryLifecycle107'):]:
 raise SystemExit('1.7.107: lifecycle binding definition missing')
if 'history-page-entry-lifecycle-107' not in s:
 s=s.replace('</body>','<script id="history-page-entry-lifecycle-107">\n'+boot+'\n</script>\n</body>',1)
if 'history-page-entry-lifecycle-107' not in s: raise SystemExit('1.7.107: boot insertion failed')
for token in ('resetHistoryPageEntry107','window.historyQuickTag102=\'全部\'','input.value=\'\'','input.blur()','new MutationObserver(check)','history-page-entry-lifecycle-107'):
 if token not in s: raise SystemExit('1.7.107: verification marker missing '+token)
gt=g.read_text(encoding='utf-8')
if gt.count("versionName '1.7.106'")!=1 or gt.count('versionCode 116')!=1:
 raise SystemExit('1.7.107: expected 1.7.106/versionCode 116 base')
gt=gt.replace("versionName '1.7.106'","versionName '1.7.107'",1).replace('versionCode 116','versionCode 117',1)
h.write_text(s,encoding='utf-8'); g.write_text(gt,encoding='utf-8')
print('1.7.107: reset history search, focus/keyboard and quick tags on each hidden-to-visible page entry')
