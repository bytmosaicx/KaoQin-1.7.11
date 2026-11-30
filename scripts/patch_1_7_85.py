from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

old="""  $('historyList').innerHTML='<div class="history-unread-jump-wrap"><button type="button" class="history-unread-jump" onclick="jumpToNextUnreadHistoryEvent84()" '+(unread?'':'disabled')+'>未读 '+unread+' 条</button></div>'+section('events','全部操作事件',events,eventPages)+'<div class="history-bottom-actions"><button type="button" onclick="clearGlobalUnread71()">全部已读</button><button type="button" onclick="clearGlobalUnread71()">清除</button></div>';
"""
new="""  $('historyList').innerHTML='<div class="history-unread-jump-wrap"><button type="button" class="history-unread-jump" onclick="jumpToNextUnreadHistoryEvent84()" '+(unread?'':'disabled')+'>未读 '+unread+' 条</button><button type="button" class="history-clear-top" onclick="clearGlobalUnread71()" '+(unread?'':'disabled')+'>清除</button></div>'+section('events','全部操作事件',events,eventPages);
"""
if old not in s: raise SystemExit('1.7.85: cannot locate 1.7.84 unread header/footer markup')
s=s.replace(old,new,1)
css="""<style id="history-clear-next-to-unread-185">
#history .history-unread-jump-wrap{display:flex;align-items:center;justify-content:flex-start;gap:9px;margin:0 0 10px}
#history .history-clear-top{border:0;border-radius:20px;padding:9px 16px;background:#f0f4f1;color:#75827a;font-size:14px;font-weight:700}
#history .history-clear-top:disabled{opacity:.45}
#history .history-bottom-actions{display:none!important}
</style>"""
s=re.sub(r'<style id="history-clear-next-to-unread-185">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
if 'history-clear-next-to-unread-185' not in s or '>全部已读</button>' in s or 'class="history-bottom-actions"' in s[s.find('function renderGlobalEventHistory(){'):s.find('</script>')]:
 raise SystemExit('1.7.85: old bottom action still present or new top clear missing')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+94','versionCode 95',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.84'","versionName '1.7.85'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.85: expected 1.7.84 / versionCode 94 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.85: moved 清除 beside 未读 and removed 全部已读/bottom actions')
