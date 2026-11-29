from pathlib import Path
import re, sys

root = Path(sys.argv[1])
html = root / "app/src/main/assets/index.html"
gradle = root / "app/build.gradle"
s = html.read_text(encoding="utf-8")

# Use exact 30-day and 90-day retention windows, matching the server's
# timedelta(days=30/90) rules; calendar-month arithmetic drifts by month length.
old_expiry = """function deletedExpiryTimestamp(value,months=3){if(!value||!/\\d{4}-\\d{2}-\\d{2}/.test(String(value)))return null;const raw=String(value);const start=new Date(raw.includes('T')?raw:raw.slice(0,10)+'T00:00:00');if(Number.isNaN(start.getTime()))return null;const day=start.getDate();start.setDate(1);start.setMonth(start.getMonth()+months);const lastDay=new Date(start.getFullYear(),start.getMonth()+1,0).getDate();start.setDate(Math.min(day,lastDay));return start.getTime()}"""
new_expiry = """function deletedExpiryTimestamp(value,months=3){if(!value||!/\\d{4}-\\d{2}-\\d{2}/.test(String(value)))return null;const raw=String(value);const start=new Date(raw.includes('T')?raw:raw.slice(0,10)+'T00:00:00');if(Number.isNaN(start.getTime()))return null;return start.getTime()+(months===1?30:90)*86400000}"""
if old_expiry not in s:
    raise SystemExit("Cannot locate deleted retention calculation")
s = s.replace(old_expiry, new_expiry, 1)

old_attr = """data-manual-delete-after="'+(deletedManualDeleteTimestamp(p.deletedAt)||0)+'" """
new_attr = """data-manual-delete-after="'+(deletedManualDeleteTimestamp(p.deletedAt)||0)+'" data-manual-delete-countdown="'+esc(p.deletedAt||'')+'" """
if old_attr not in s:
    raise SystemExit("Cannot locate manual-delete button in 1.7.74 history renderer")
s = s.replace(old_attr, new_attr, 1)

start = s.find("function refreshDeletedCountdowns(){")
end = s.find("\nlet deletedCountdownTimer", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate deleted countdown refresh function")
refresh = """function refreshDeletedCountdowns(){
  document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{
    el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'));
  });
  document.querySelectorAll('[data-manual-delete-after]').forEach(btn=>{
    const ts=Number(btn.getAttribute('data-manual-delete-after'));
    const allowed=Number.isFinite(ts)&&ts>0&&Date.now()>=ts;
    btn.disabled=!allowed;
    if(allowed){
      btn.textContent='永久删除';
      btn.style.opacity='1';
    }else{
      const countdown=manualDeleteCountdownText(btn.getAttribute('data-manual-delete-countdown'));
      btn.textContent=countdown==='时间未记录'?'删除时间未记录':countdown+'后可删';
      btn.style.opacity='1';
    }
  });
}"""
s = s[:start] + refresh + s[end:]

old_read = """const GLOBAL_EVENT_READ_KEY='jigong_global_event_read_v1',GLOBAL_EVENT_READ_INIT='jigong_global_event_read_init_v1';let globalEventPage71=1;
function isGlobalEventInteractive71(e){return e.type==='工资发放'||(e.type==='导出汇总'&&!!e.exportSnapshot)}
function globalEventReadMap71(){let m={};try{m=JSON.parse(localStorage.getItem(GLOBAL_EVENT_READ_KEY)||'{}')||{}}catch(e){m={}}if(localStorage.getItem(GLOBAL_EVENT_READ_INIT)!=='1'){globalEvents().filter(isGlobalEventInteractive71).forEach(e=>m[e.id]=true);localStorage.setItem(GLOBAL_EVENT_READ_KEY,JSON.stringify(m));localStorage.setItem(GLOBAL_EVENT_READ_INIT,'1')}return m}"""
new_read = """const GLOBAL_EVENT_READ_KEY='jigong_global_event_read_v1',GLOBAL_EVENT_READ_INIT='jigong_global_event_read_init_v1',GLOBAL_EVENT_READ_INIT_V2='jigong_global_event_read_init_v2';let globalEventPage71=1;
function isGlobalEventInteractive71(e){return e.type==='工资发放'||(e.type==='导出汇总'&&!!e.exportSnapshot)}
function globalEventReadMap71(){let m={};try{m=JSON.parse(localStorage.getItem(GLOBAL_EVENT_READ_KEY)||'{}')||{}}catch(e){m={}}if(localStorage.getItem(GLOBAL_EVENT_READ_INIT_V2)!=='1'){m={};localStorage.setItem(GLOBAL_EVENT_READ_KEY,'{}');localStorage.setItem(GLOBAL_EVENT_READ_INIT_V2,'1')}return m}"""
if old_read not in s:
    raise SystemExit("Cannot locate 1.7.74 unread initialization")
s = s.replace(old_read, new_read, 1)

g = gradle.read_text(encoding="utf-8")
g, a = re.subn(r"versionCode\s+84", "versionCode 85", g, count=1)
g, b = re.subn(r"versionName\s+['\"]1\.7\.74['\"]", "versionName '1.7.75'", g, count=1)
if a != 1 or b != 1:
    raise SystemExit("Expected 1.7.74 / versionCode 84 before 1.7.75")
gradle.write_text(g, encoding="utf-8")
html.write_text(s, encoding="utf-8")
print("Applied 1.7.75: accurate 30-day countdown and unread-state migration.")
