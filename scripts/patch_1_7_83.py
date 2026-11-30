from pathlib import Path
import re,sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

if 'function showDeletedRetentionDetail(id)' not in s:
    raise SystemExit('1.7.83: deleted retention detail dialog missing from baseline')
old="""      const content=label+(extra?'（'+extra+'）':'');
      const action=e.type==='工资发放'"""
new="""      const content=label+(extra?'（'+extra+'）':'');
      const retentionLink=(e.type==='删除人员'&&p&&p.deleted)
        ?label+'（<button type="button" class="deleted-retention-person deleted-retention-person-compact" onclick="event.stopPropagation();showDeletedRetentionDetail(\\''+esc(p.id)+'\\')">'+esc(who)+'</button>）'
        :esc(content);
      const action=e.type==='工资发放'"""
if old not in s:
    raise SystemExit('1.7.83: compact event content insertion point not found')
s=s.replace(old,new,1)
oldhtml="""'<span class="history-event-compact-label">'+esc(content)+(isUnread?"""
newhtml="""'<span class="history-event-compact-label">'+retentionLink+(isUnread?"""
if oldhtml not in s:
    raise SystemExit('1.7.83: compact event label output not found')
s=s.replace(oldhtml,newhtml,1)

css="""<style id="deleted-retention-compact-183">
#history .deleted-retention-person-compact{display:inline;border:0;padding:0;margin:0;background:transparent;color:#16845f;font:inherit;font-weight:700;text-decoration:underline;text-decoration-color:#9bbca9;text-underline-offset:3px;cursor:pointer;vertical-align:baseline}
#history .history-event-static .deleted-retention-person-compact{color:#16845f}
</style>"""
s=re.sub(r'<style id="deleted-retention-compact-183">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\\n</head>',1)

if 'deleted-retention-person-compact' not in s or "showDeletedRetentionDetail(" not in s:
    raise SystemExit('1.7.83: clickable retention rule name missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+92','versionCode 93',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.82'","versionName '1.7.83'",gt,count=1)
if a!=1 or b!=1:
    raise SystemExit('1.7.83: expected 1.7.82 / versionCode 92 base')
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.83: deleted member name opens the 90-day retention detail; row remains a grey non-interactive event')
