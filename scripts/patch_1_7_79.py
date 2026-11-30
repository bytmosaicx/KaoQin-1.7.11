from pathlib import Path
import re,sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Open the history screen first, then render it. A rendering error must not
# leave the home-screen history button appearing unresponsive.
old_open="function openHistory(personId=null){historyReturnToPerson=false;purgeExpiredDeletedPeople();historySelectedPerson=null;globalEventPages={ordinary:1,deleted:1};globalEventFold={ordinary:false,deleted:false};$('historySearch').style.display='none';$('historyExportBtn').style.display='none';renderGlobalEventHistory();show('history')}"
replacement="""function openHistory(personId=null){
  historyReturnToPerson=false;
  purgeExpiredDeletedPeople();
  historySelectedPerson=null;
  if(typeof historyPages174==='object'&&historyPages174)historyPages174.events=1;
  if(typeof historyFold174==='object'&&historyFold174)historyFold174.events=false;
  $('historySearch').style.display='none';
  $('historyExportBtn').style.display='none';
  show('history');
  try{renderGlobalEventHistory()}
  catch(err){
    console.error('History render failed',err);
    const list=$('historyList');
    if(list)list.innerHTML='<div class="empty">历史记录加载失败，请返回后重试</div>';
  }
}"""
if old_open not in s: raise SystemExit('1.7.79: exact original openHistory function not found')
s=s.replace(old_open,replacement,1)

if 'function showDeletedRetentionDetail(id)' not in s:
    raise SystemExit('1.7.79: retention detail interaction missing')
if 'class="deleted-retention-person"' not in s:
    raise SystemExit('1.7.79: deleted person interaction control missing')
if 'history-independent-pages-174' not in s:
    raise SystemExit('1.7.79: unified history renderer missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+88','versionCode 89',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.78'","versionName '1.7.79'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.79: expected 1.7.78 / versionCode 88 base')
g.write_text(gt,encoding='utf-8')
h.write_text(s,encoding='utf-8')
print('Applied 1.7.79 history entry hardening')
