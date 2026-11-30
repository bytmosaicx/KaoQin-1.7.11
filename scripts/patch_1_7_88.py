from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Every event in the operation history participates in interaction and unread count.
old="function isGlobalEventInteractive71(e){return e.type==='添加人员'||e.type==='工资发放'||e.type==='导出考勤'||e.type==='导出工资'||(e.type==='导出汇总'&&!!e.exportSnapshot);}"
new="function isGlobalEventInteractive71(e){return true;}"
if old not in s:
    old2="function isGlobalEventInteractive71(e){return e.type==='工资发放'||(e.type==='导出汇总'&&!!e.exportSnapshot)}"
    if old2 not in s: raise SystemExit('1.7.88: event interaction classifier not found')
    s=s.replace(old2,new,1)
else:
    s=s.replace(old,new,1)

# Reset read state once so older events excluded by earlier classifiers become unread.
if 'GLOBAL_EVENT_READ_INIT_V5' not in s:
    oldkey="GLOBAL_EVENT_READ_INIT_V4='jigong_global_event_read_init_v4'"
    if oldkey not in s: raise SystemExit('1.7.88: V4 read-state key not found')
    s=s.replace(oldkey,oldkey+",GLOBAL_EVENT_READ_INIT_V5='jigong_global_event_read_init_v5'",1)

pat=r"function globalEventReadMap71\\(\\)\\{.*?\\}\\nfunction markGlobalEventRead71"
m=re.search(pat,s,re.S)
if not m: raise SystemExit('1.7.88: read-state function not found')
fn="""function globalEventReadMap71(){
 let m={};try{m=JSON.parse(localStorage.getItem(GLOBAL_EVENT_READ_KEY)||'{}')||{}}catch(e){m={}}
 if(localStorage.getItem(GLOBAL_EVENT_READ_INIT_V5)!=='1'){
  m={};
  globalEvents().forEach(e=>{m[e.id]=false});
  localStorage.setItem(GLOBAL_EVENT_READ_KEY,JSON.stringify(m));
  localStorage.setItem(GLOBAL_EVENT_READ_INIT_V5,'1');
 }
 return m;
}
function markGlobalEventRead71"""
s=s[:m.start()]+fn+s[m.end():]

# Generic detail view for all non-payment, non-export events.
if 'function showGlobalEventDetail88(id)' not in s:
    helper="""function showGlobalEventDetail88(id){
 const e=globalEvents().find(x=>String(x.id)===String(id));if(!e)return;
 markGlobalEventRead71(id);
 renderGlobalEventHistory();
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 const when=formatServerBeijingTime72(e.date||e.paymentDate||'');
 const detail=[e.name||p&&p.name,e.detail,e.note].filter(Boolean).join('\\n');
 alert('操作记录详情\\n\\n操作：'+(e.type||'操作')+'\\n成员：'+(e.name||p&&p.name||'未记录')+'\\n时间：'+(when||'未记录')+(detail?'\\n详情：'+detail:''));
}
"""
    pos=s.find('function renderGlobalEventHistory(){')
    if pos<0: raise SystemExit('1.7.88: history renderer not found for detail helper')
    s=s[:pos]+helper+s[pos:]

a=s.find('function renderGlobalEventHistory(){')
b=s.find('\\nfunction showHistoryPaymentDetail',a)
if a<0 or b<0: raise SystemExit('1.7.88: cannot isolate history renderer')
renderer=s[a:b]
start=renderer.find('      const action=')
end=renderer.find(';\\n      return',start)
if start<0 or end<0: raise SystemExit('1.7.88: row action expression not found')
action="""      const action=retentionClickable
        ?'showDeletedRetentionEventDetail86(\\''+esc(e.id)+'\\')'
        :e.type==='工资发放'
          ?'showGlobalPaymentDetail72(\\''+esc(e.id)+'\\')'
          :(e.type==='导出汇总'||e.type==='导出考勤'||e.type==='导出工资')
            ?'markGlobalEventRead71(\\''+esc(e.id)+'\\');renderGlobalEventHistory();openExportHistoryDetail(\\''+esc(e.id)+'\\')'
            :'showGlobalEventDetail88(\\''+esc(e.id)+'\\')'"""
renderer=renderer[:start]+action+renderer[end:]
s=s[:a]+renderer+s[b:]

# Deletion click also marks that event read before opening its retention information.
oldhelper="""function showDeletedRetentionEventDetail86(id){
 const e=globalEvents().find(x=>String(x.id)===String(id));if(!e)return;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;"""
newhelper="""function showDeletedRetentionEventDetail86(id){
 const e=globalEvents().find(x=>String(x.id)===String(id));if(!e)return;
 markGlobalEventRead71(id);renderGlobalEventHistory();
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;"""
if oldhelper not in s: raise SystemExit('1.7.88: deletion detail helper not found')
s=s.replace(oldhelper,newhelper,1)

if 'function showGlobalEventDetail88(id)' not in s or 'GLOBAL_EVENT_READ_INIT_V5' not in s or 'function isGlobalEventInteractive71(e){return true;}' not in s:
    raise SystemExit('1.7.88: required all-event unread/click markers missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\\s+97','versionCode 98',gt,count=1)
gt,b=re.subn(r"versionName\\s+'1\\.7\\.87'","versionName '1.7.88'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.88: expected 1.7.87 / versionCode 97 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.88: all operation rows interactive and included in unread count')
