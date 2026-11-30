from pathlib import Path
import sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

old="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').textContent='确定删除“'+p.name+'”吗？删除后该人员会保留90天，期间可以随时恢复；满90天后系统自动永久删除。历史考勤、工资和备注都会保留。';$('dangerConfirm').style.display='flex'}"""
new="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').innerHTML='确定删除“'+esc(p.name)+'”吗？删除后该人员会保留90天，期间可以在<span class="delete-history-highlight-196">历史记录</span>中恢复；满90天后系统自动永久删除。';$('dangerConfirm').style.display='flex'}"""
if old not in s:
    raise SystemExit('1.7.96: delete confirmation source text mismatch')
s=s.replace(old,new,1)

css="""<style id="delete-history-highlight-196">
#dangerConfirmText{font-size:12px!important;line-height:1.55!important;color:#777!important}
#dangerConfirmText .delete-history-highlight-196{color:#16845f!important;font-weight:700!important}
</style>"""
if 'delete-history-highlight-196' not in s:
    s=s.replace('</head>',css+'\n</head>',1)

a=g.read_text(encoding='utf-8').count('versionCode 105')
b=g.read_text(encoding='utf-8').count("versionName '1.7.95'")
if a!=1 or b!=1:
    raise SystemExit(f'1.7.96: expected 1.7.95/versionCode 105 base ({a},{b})')
gt=g.read_text(encoding='utf-8').replace('versionCode 105','versionCode 106',1).replace("versionName '1.7.95'","versionName '1.7.96'",1)
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.96: compact delete dialog; History Record highlighted green; other copy gray; trailing sentence removed')
