from pathlib import Path
import re,sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Replace the summary injected by the 1.7.70 helper. Use balanced braces so
# the complete function is replaced rather than a partial nested block.
marker='function cloudApplyRestoreSummary(){'
start=s.find(marker)
if start<0:
    raise SystemExit('1.7.81: cloudApplyRestoreSummary function not found')
brace=s.find('{',start)
depth=0
end=None
for i in range(brace,len(s)):
    if s[i]=='{': depth+=1
    elif s[i]=='}':
        depth-=1
        if depth==0:
            end=i+1
            break
if end is None:
    raise SystemExit('1.7.81: malformed cloudApplyRestoreSummary function')

new_fn="""function cloudApplyRestoreSummary(){
 const dlg=$('cloudRestoreDialog');if(!dlg)return;
 const title=dlg.querySelector('h1,h2,h3,.modal-title');if(title)title.textContent='确认恢复备份？';
 let box=$('cloudRestoreSummary');
 if(!box){box=document.createElement('div');box.id='cloudRestoreSummary';box.className='cloud-restore-summary';const t=$('cloudRestoreTime');if(t&&t.parentNode)t.insertAdjacentElement('afterend',box);else dlg.appendChild(box)}
 box.innerHTML='<b>恢复后会：</b><div>✓ 本机未删除成员（含停用成员）优先保留。</div><div>✓ 备份中的其他成员按备份记录恢复。</div><div>✓ 已删除成员按备份记录保留删除时间；删除后90天内可恢复，满90天自动永久删除。</div>';
 const oldWarning=dlg.querySelector('.cloud-restore-warning');if(oldWarning)oldWarning.remove();
}"""
s=s[:start]+new_fn+s[end:]

# Remove the duplicate, older static warning list. The concise dynamic summary
# above is now the single source of restore rules.
s,n=re.subn(r'<div class="cloud-restore-warning"[^>]*>.*?</div>','',s,count=1,flags=re.S)
if n!=1:
    raise SystemExit('1.7.81: duplicate static restore warning block not found')

# Ensure the restore confirmation no longer contains obsolete one-month/manual-delete wording.
a=s.find('function cloudApplyRestoreSummary(){')
b=s.find('\n}',a)
summary=s[a:b if b>=0 else len(s)]
for token in ('30天可手动永久删除','删除满1个月','满3个月后按本机'):
    if token in summary or token in s[s.find('id="cloudRestoreDialog"'):s.find('</body></html>')]:
        raise SystemExit('1.7.81: obsolete restore wording remains: '+token)
if '删除后90天内可恢复，满90天自动永久删除' not in summary:
    raise SystemExit('1.7.81: 90-day retention rule missing from restore summary')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+90','versionCode 91',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.80'","versionName '1.7.81'",gt,count=1)
if a!=1 or b!=1:
    raise SystemExit('1.7.81: expected 1.7.80 / versionCode 90 base')
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.81 simplified restore confirmation: one concise 90-day rule summary, no duplicated warning')
