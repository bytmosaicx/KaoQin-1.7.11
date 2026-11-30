from pathlib import Path
import sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
old="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').innerHTML='确定删除“'+esc(p.name)+'”吗？删除后该人员会保留90天，期间可以在<span class="delete-history-highlight-196">历史记录</span>中恢复；满90天后系统自动永久删除。';$('dangerConfirm').style.display='flex'}"""
new="""function deleteAnyPerson(id){let p=people.find(x=>x.id===id);if(!p)return;pendingDeleteId=id;$('dangerConfirmText').innerHTML='<span style="color:#777!important">确定删除“'+esc(p.name)+'”吗？删除后该人员会保留90天，期间可以在<span style="color:#16845f!important;font-weight:700!important">历史记录</span>中恢复；满90天后系统自动永久删除。</span>';$('dangerConfirm').style.display='flex'}"""
if old not in s: raise SystemExit('1.7.97: expected 1.7.96 delete confirmation not found')
s=s.replace(old,new,1)
# Force the dialog text container itself neutral; the inner spans above own the exact colors.
css="""<style id="delete-history-inline-colors-197">
#dangerConfirmText{font-size:12px!important;line-height:1.55!important;color:#777!important}
</style>"""
if 'delete-history-inline-colors-197' not in s: s=s.replace('</head>',css+'\n</head>',1)
gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 106'); b=gt.count("versionName '1.7.96'")
if a!=1 or b!=1: raise SystemExit(f'1.7.97: wrong base version ({a},{b})')
gt=gt.replace('versionCode 106','versionCode 107',1).replace("versionName '1.7.96'","versionName '1.7.97'",1)
h.write_text(s,encoding='utf-8'); g.write_text(gt,encoding='utf-8')
print('1.7.97 inline color fix applied')
