from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Earlier V1/V2 migrations marked legacy events as read. Reset once so the
# unread counter can be rebuilt from the current interactive-event classifier.
if 'GLOBAL_EVENT_READ_INIT_V4' not in s:
    old="GLOBAL_EVENT_READ_INIT_V3='jigong_global_event_read_init_v3'"
    new=old+",GLOBAL_EVENT_READ_INIT_V4='jigong_global_event_read_init_v4'"
    if old not in s: raise SystemExit('1.7.87: read-state V3 key not found')
    s=s.replace(old,new,1)

pat=r"function globalEventReadMap71\(\)\{.*?\}\nfunction markGlobalEventRead71"
m=re.search(pat,s,re.S)
if not m: raise SystemExit('1.7.87: cannot locate read-state function')
fn="""function globalEventReadMap71(){
 let m={};try{m=JSON.parse(localStorage.getItem(GLOBAL_EVENT_READ_KEY)||'{}')||{}}catch(e){m={}}
 if(localStorage.getItem(GLOBAL_EVENT_READ_INIT_V4)!=='1'){
  m={};
  globalEvents().filter(isGlobalEventInteractive71).forEach(e=>{m[e.id]=false});
  localStorage.setItem(GLOBAL_EVENT_READ_KEY,JSON.stringify(m));
  localStorage.setItem(GLOBAL_EVENT_READ_INIT_V4,'1');
 }
 return m;
}
function markGlobalEventRead71"""
s=s[:m.start()]+fn+s[m.end():]

# Keep the unread quantity visibly rendered, including a zero count.
s=re.sub(r'(<button type="button" class="history-unread-jump"[^>]*>)[^<]*(</button>)',
         r'\g<1>未读 '+ "'+unread+'" + r' 条\g<2>',s,count=1)
if 'GLOBAL_EVENT_READ_INIT_V4' not in s or '未读 '+ "'+unread+'" + ' 条' not in s:
    raise SystemExit('1.7.87: unread counter label verification failed')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+96','versionCode 97',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.86'","versionName '1.7.87'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.87: expected 1.7.86 / versionCode 96 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.87: rebuild unread state from interactive events and always show unread quantity')
