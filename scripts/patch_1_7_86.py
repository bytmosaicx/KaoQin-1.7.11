from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Make read-state migration tolerant of older installs and newly introduced event types.
if 'GLOBAL_EVENT_READ_INIT_V3' not in s:
    s=s.replace("GLOBAL_EVENT_READ_INIT_V2='jigong_global_event_read_init_v2'","GLOBAL_EVENT_READ_INIT_V2='jigong_global_event_read_init_v2',GLOBAL_EVENT_READ_INIT_V3='jigong_global_event_read_init_v3'",1)
pat=r"function globalEventReadMap71\(\)\{.*?\}\nfunction markGlobalEventRead71"
m=re.search(pat,s,re.S)
if not m:
    raise SystemExit('1.7.86: cannot locate global read-state function')
readfn="""function globalEventReadMap71(){
 let m={};try{m=JSON.parse(localStorage.getItem(GLOBAL_EVENT_READ_KEY)||'{}')||{}}catch(e){m={}}
 if(localStorage.getItem(GLOBAL_EVENT_READ_INIT_V3)!=='1'){
  globalEvents().filter(isGlobalEventInteractive71).forEach(e=>{
   if(!Object.prototype.hasOwnProperty.call(m,e.id))m[e.id]=false;
  });
  localStorage.setItem(GLOBAL_EVENT_READ_KEY,JSON.stringify(m));
  localStorage.setItem(GLOBAL_EVENT_READ_INIT_V3,'1');
 }
 return m;
}
function markGlobalEventRead71"""
s=s[:m.start()]+readfn+s[m.end():]

# Every deletion-history row is clickable as a whole, not only the member-name text.
if 'function showDeletedRetentionEventDetail86(id)' not in s:
    helper="""function showDeletedRetentionEventDetail86(id){
 const e=globalEvents().find(x=>String(x.id)===String(id));if(!e)return;
 const p=e.personId?people.find(x=>String(x.id)===String(e.personId)):null;
 if(p){showDeletedRetentionDetail(p.id);return;}
 const raw=String(e.date||'');let expiry='时间未记录';
 if(raw){const d=new Date(raw);if(!Number.isNaN(d.getTime()))expiry=new Date(d.getTime()+90*86400000).toLocaleString('zh-CN',{hour12:false})}
 alert('删除人员保留规则\\n\\n成员：'+(e.name||'未知人员')+'\\n删除时间：'+(raw||'未记录')+'\\n保留规则：删除后90天内可以恢复，满90天自动永久删除。\\n预计自动删除时间：'+expiry);
}
"""
    pos=s.find('function renderGlobalEventHistory(){')
    if pos<0: raise SystemExit('1.7.86: history renderer missing')
    s=s[:pos]+helper+s[pos:]

a=s.find('function renderGlobalEventHistory(){')
b=s.find('\nfunction showHistoryPaymentDetail',a)
if a<0 or b<0: raise SystemExit('1.7.86: cannot isolate compact history renderer')
renderer=s[a:b]
old="""      const retentionLink=(e.type==='删除人员'&&p&&p.deleted)
        ?label+'（<button type="button" class="deleted-retention-person deleted-retention-person-compact" onclick="event.stopPropagation();showDeletedRetentionDetail(\\''+esc(p.id)+'\\')">'+esc(who)+'</button>）'
        :esc(content);
      const action=e.type==='工资发放'"""
new="""      const retentionClickable=e.type==='删除人员';
      const contentHtml=retentionClickable
        ?label+(extra?'（<span class="deleted-retention-person-compact">'+esc(extra)+'</span>）':'')
        :esc(content);
      const rowClickable=interactive||retentionClickable;
      const action=retentionClickable
        ?'showDeletedRetentionEventDetail86(\\''+esc(e.id)+'\\')'
        :e.type==='工资发放'"""
if old not in renderer: raise SystemExit('1.7.86: retention row action insertion point missing')
renderer=renderer.replace(old,new,1)
oldret="""return '<div data-history-event-id="'+esc(e.id)+'" class="history-event history-event-compact '+(interactive?'history-event-interactive':'history-event-static')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><span class="history-event-compact-time">'+esc(when)+'</span><span class="history-event-compact-label">'+retentionLink+(isUnread?"""
newret="""return '<div data-history-event-id="'+esc(e.id)+'" class="history-event history-event-compact '+(interactive?'history-event-interactive':'history-event-static')+(retentionClickable?' history-event-retention-clickable':'')+'" '+(rowClickable?'onclick="'+action+'" role="button" tabindex="0"':'')+'><span class="history-event-compact-time">'+esc(when)+'</span><span class="history-event-compact-label">'+contentHtml+(isUnread?"""
if oldret not in renderer: raise SystemExit('1.7.86: compact row markup insertion point missing')
renderer=renderer.replace(oldret,newret,1)
# Show chevron on deletions too, while preserving their gray text treatment.
renderer=renderer.replace("(interactive?'<span class=\"history-event-compact-arrow\">›</span>':'')","(rowClickable?'<span class=\"history-event-compact-arrow\">›</span>':'')",1)
s=s[:a]+renderer+s[b:]

css="""<style id="history-row-click-font-186">
#history .history-event-compact-time{font-size:10px!important}
#history .history-event-compact-label{font-size:11px!important}
#history .history-event-compact-arrow{font-size:21px!important}
#history .history-event-retention-clickable{cursor:pointer}
#history .history-event-retention-clickable:active{background:#f4f8f5}
#history .deleted-retention-person-compact{color:#16845f;font-weight:700;text-decoration:underline;text-decoration-color:#9bbca9;text-underline-offset:2px}
#history .history-category-174 .history-category-title{font-size:16px}
#history .history-unread-jump{font-size:12px}
#history .history-clear-top{font-size:12px}
</style>"""
s=re.sub(r'<style id="history-row-click-font-186">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)

if 'showDeletedRetentionEventDetail86' not in s or 'history-event-retention-clickable' not in s or 'GLOBAL_EVENT_READ_INIT_V3' not in s:
 raise SystemExit('1.7.86: required row interaction or unread migration missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+95','versionCode 96',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.85'","versionName '1.7.86'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.86: expected 1.7.85 / versionCode 95 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.86: full deleted-row click target, unread-state V3 migration and smaller history typography applied')
