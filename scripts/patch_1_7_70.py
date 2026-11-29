from pathlib import Path
import re,sys
p=Path(sys.argv[1]); h=p/"app/src/main/assets/index.html"; g=p/"app/build.gradle"
s=h.read_text(encoding="utf-8")
# Remove save settings and make restore full width.
s=re.sub(r'<button\b[^>]*onclick="saveCloudConfig\(\)"[^>]*>.*?</button>','',s,count=1,flags=re.S)
css="""<style id="cloud-panel-170">
.cloud-panel-169 .cloud-secondary-actions{display:block!important;margin-top:10px}
.cloud-panel-169 .cloud-secondary-actions button{display:block;width:100%;min-height:52px}
.cloud-backup-list{display:flex;flex-direction:column;gap:9px;max-height:62vh;overflow:auto}
.cloud-backup-row{display:grid;grid-template-columns:minmax(0,1fr) 42px;gap:8px;align-items:center}
.cloud-backup-pick{min-width:0;text-align:left!important;display:flex;flex-direction:column;align-items:flex-start;gap:3px!important;padding:11px 14px!important;min-height:60px!important}
.cloud-backup-pick .backup-name{font-size:15px;font-weight:700;line-height:1.35}
.cloud-backup-pick .backup-time{font-size:11px;font-weight:400;opacity:.75;line-height:1.3}
.cloud-backup-delete{width:42px;height:42px;border:0;border-radius:10px;background:#fff0ee;color:#c4473d;font-size:18px;font-weight:700}
.cloud-restore-summary{margin:14px 0;padding:13px;border-radius:13px;background:#f4f8f5;color:#45534b;font-size:14px;line-height:1.65}
.cloud-restore-summary b{display:block;margin-bottom:6px;color:#176b55;font-size:15px}
.cloud-restore-rules{margin-top:10px;padding:10px 12px;border-radius:10px;background:#fff7e5;color:#795719;font-size:13px;line-height:1.55}
</style>"""
s=re.sub(r'<style id="cloud-panel-170">.*?</style>','',s,flags=re.S).replace("</head>",css+"</head>",1)
helper=r"""
function cloudApplyRestoreSummary(){const dlg=$('cloudRestoreDialog');if(!dlg)return;const title=dlg.querySelector('h1,h2,h3,.modal-title');if(title)title.textContent='确认恢复备份？';let box=$('cloudRestoreSummary');if(!box){box=document.createElement('div');box.id='cloudRestoreSummary';box.className='cloud-restore-summary';const t=$('cloudRestoreTime');if(t&&t.parentNode)t.insertAdjacentElement('afterend',box);else dlg.appendChild(box)}box.innerHTML='<b>恢复后会：</b><div>✓ 用这份备份还原本机考勤数据。</div><div>✓ 保留本机未删除成员（含停用成员）。</div><div>✓ 其他成员按备份内容恢复。</div><div>✓ 已删除成员的删除时间和倒计时按备份记录恢复。</div><div class="cloud-restore-rules">删除满30天可手动永久删除；满90天自动永久删除。</div>'}
"""
mark="$('cloudRestoreDialog').style.display='flex'"
if mark not in s: raise SystemExit("restore dialog marker missing")
s=s.replace(mark,"cloudApplyRestoreSummary();"+mark,1)
if "function cloudApplyRestoreSummary(" not in s:s=s.replace("async function cloudBackupNow",helper+"\nasync function cloudBackupNow",1)
chooser=r"""
async function cloudBackupChooser(rows,cfg){while(true){const result=await new Promise(resolve=>{const o=document.createElement('div');o.style.cssText='position:fixed;inset:0;z-index:100001;background:rgba(0,0,0,.58);display:flex;align-items:center;justify-content:center;padding:18px;box-sizing:border-box';const p=document.createElement('div');p.style.cssText='width:100%;max-width:520px;max-height:86vh;overflow:auto;background:#fff;border-radius:20px;padding:20px;box-sizing:border-box;color:#17211e';const h=document.createElement('div');h.textContent='选择云端备份';h.style.cssText='font-size:22px;font-weight:800;margin-bottom:8px';const sub=document.createElement('div');sub.textContent='点备份名称进行恢复；点右侧删除图标删除记录。';sub.style.cssText='color:#65736c;font-size:14px;margin-bottom:14px';const list=document.createElement('div');list.className='cloud-backup-list';function close(v){o.remove();resolve(v)}rows.forEach((r,i)=>{const row=document.createElement('div');row.className='cloud-backup-row';const b=document.createElement('button');b.type='button';b.className='cloud-backup-pick';b.style.cssText='border:0;border-radius:12px;background:#16856d;color:#fff;width:100%';const n=document.createElement('span');n.className='backup-name';n.textContent=r.name||'未命名备份';const t=document.createElement('span');t.className='backup-time';const d=r.createdAt?new Date(r.createdAt):null;t.textContent=d&&!Number.isNaN(d.getTime())?d.toLocaleString('zh-CN',{hour12:false}):'时间未知';b.append(n,t);b.onclick=()=>close({index:i});row.append(b);const del=document.createElement('button');del.type='button';del.className='cloud-backup-delete';del.textContent='×';if(r.id==='legacy'){del.disabled=true;del.style.opacity='.35'}else del.onclick=()=>close({deleteId:r.id,name:r.name||'未命名备份'});row.append(del);list.append(row)});const c=document.createElement('button');c.textContent='取消';c.style.cssText='width:100%;min-height:48px;margin-top:14px;border:0;border-radius:12px;background:#7d8983;color:#fff;font-size:16px;font-weight:700';c.onclick=()=>close(null);p.append(h,sub,list,c);o.append(p);document.body.append(o)});if(!result)return null;if(result.index!==undefined)return result.index;if(result.deleteId!==undefined){if(!confirm('确定永久删除这条云端备份吗？\n'+result.name+'\n删除后无法恢复。'))continue;try{const r=await fetch(cfg.url+'/backups/delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code,id:result.deleteId})});const j=await r.json();if(!r.ok||!(j.success||j.ok))throw new Error(j.message||j.error||'删除失败');const lr=await fetch(cfg.url+'/backups',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code})});const lj=await lr.json();if(!lr.ok||!(lj.success||lj.ok))throw new Error(lj.message||lj.error||'刷新列表失败');rows=Array.isArray(lj.backups)?lj.backups:[];if(!rows.length){alert('备份已删除，目前没有可恢复的备份。');return null}}catch(e){alert('删除备份失败：'+(e.message||e))}}}}
"""
if "async function cloudBackupChooser(" not in s:s=s.replace("async function cloudBackupNow",chooser+"\nasync function cloudBackupNow",1)
pat=r"const opts=rows\.map\(.*?const picked=await cloudPickModal\('选择云端备份','点击一条记录即可选择恢复：',opts\);if\(picked==='cancel'\|\|picked===null\)return;const selected=rows\[Number\(picked\)\];"
s,n=re.subn(pat,"const picked=await cloudBackupChooser(rows,cfg);if(picked===null)return;const selected=rows[Number(picked)];",s,count=1,flags=re.S)
if n!=1:raise SystemExit("backup list chooser not found for replacement")
if 'onclick="saveCloudConfig()"' in s:raise SystemExit("save settings button still present")
if "function cloudPickModal(" not in s:raise SystemExit("cloudPickModal missing")
gtext=g.read_text(encoding="utf-8");gtext=re.sub(r"versionCode\s*=?\s*\d+","versionCode 80",gtext,count=1)
if not re.search(r"versionCode\s*=?\s*80",gtext):
 gtext,n=re.subn(r"(defaultConfig\s*\{)","\\1\\n        versionCode 80",gtext,count=1)
 if n!=1: raise SystemExit("defaultConfig block missing; cannot set versionCode")
gtext=re.sub(r"versionName\s+['\"][^'\"]+['\"]","versionName '1.7.70'",gtext,count=1);g.write_text(gtext,encoding="utf-8")
s=s.replace("考勤助手 · 版本 1.7.69","考勤助手 · 版本 1.7.70").replace("appVersion:'1.7.69'","appVersion:'1.7.70'")
h.write_text(s,encoding="utf-8")
print("Applied 1.7.70 UI patch")
