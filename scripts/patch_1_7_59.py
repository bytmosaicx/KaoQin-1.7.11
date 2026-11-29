from pathlib import Path
import re, sys

project = Path(sys.argv[1])
html = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
s = html.read_text(encoding="utf-8")

helper = r"""
function cloudPickModal(title, message, buttons) {
  return new Promise(resolve => {
    const overlay=document.createElement('div');
    overlay.style.cssText='position:fixed;inset:0;z-index:99999;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:22px;box-sizing:border-box';
    const panel=document.createElement('div');
    panel.style.cssText='width:100%;max-width:520px;background:#fff;border-radius:18px;padding:22px;box-sizing:border-box;color:#17211e;box-shadow:0 12px 40px rgba(0,0,0,.24);font-size:16px';
    const h=document.createElement('div');h.textContent=title;h.style.cssText='font-size:21px;font-weight:700;margin-bottom:12px';
    const p=document.createElement('div');p.textContent=message;p.style.cssText='white-space:pre-line;line-height:1.6;color:#53615b;margin-bottom:20px';
    const actions=document.createElement('div');actions.style.cssText='display:flex;flex-direction:column;gap:12px';
    function close(value){overlay.remove();resolve(value)}
    buttons.forEach(b=>{
      const el=document.createElement('button');el.type='button';el.textContent=b.text;
      el.style.cssText='width:100%;min-height:54px;border:0;border-radius:12px;padding:12px 16px;font-size:17px;font-weight:600;color:#fff;background:'+(b.color||'#16856d')+';text-align:center';
      el.addEventListener('click',()=>close(b.value));actions.appendChild(el);
    });
    panel.append(h,p,actions);overlay.appendChild(panel);document.body.appendChild(overlay);
  });
}

function cloudFirstRestoreSetup() {
  return new Promise(resolve => {
    const overlay=document.createElement('div');
    overlay.style.cssText='position:fixed;inset:0;z-index:100000;background:rgba(0,0,0,.58);display:flex;align-items:center;justify-content:center;padding:18px;box-sizing:border-box';
    const panel=document.createElement('div');
    panel.style.cssText='width:100%;max-width:520px;background:#fff;border-radius:20px;padding:22px;box-sizing:border-box;color:#17211e;box-shadow:0 14px 44px rgba(0,0,0,.28);font-size:16px';
    const title=document.createElement('div');title.textContent='首次使用云端恢复';title.style.cssText='font-size:22px;font-weight:800;margin-bottom:8px;text-align:center';
    const desc=document.createElement('div');desc.textContent='请填写旧手机使用的服务器地址和备份码。确认后会自动保存并加载云端备份记录。';desc.style.cssText='line-height:1.6;color:#53615b;margin-bottom:18px';
    function field(label,placeholder,value,type){const wrap=document.createElement('label');wrap.style.cssText='display:block;font-weight:700;margin:12px 0 6px';wrap.textContent=label;const input=document.createElement('input');input.type=type||'text';input.value=value||'';input.placeholder=placeholder;input.autocomplete='off';input.style.cssText='display:block;width:100%;box-sizing:border-box;margin-top:7px;padding:13px 12px;border:1px solid #d7dfda;border-radius:11px;font-size:16px;background:#fff;color:#17211e';wrap.appendChild(input);panel.appendChild(wrap);return input}
    const url=field('服务器地址','例如：https://121.37.133.217','https://121.37.133.217','url');
    const code=field('备份码','请输入旧手机的备份码','','text');
    const note=document.createElement('div');note.textContent='请使用旧手机原来的备份码，不要在新手机重新生成。';note.style.cssText='margin:12px 0 18px;padding:11px 12px;border-radius:10px;background:#edf7f1;color:#245c43;line-height:1.5';panel.appendChild(note);
    const actions=document.createElement('div');actions.style.cssText='display:flex;gap:10px';
    function btn(text,color,fn){const b=document.createElement('button');b.type='button';b.textContent=text;b.style.cssText='flex:1;min-height:50px;border:0;border-radius:12px;padding:10px;font-size:16px;font-weight:700;background:'+color+';color:#fff';b.onclick=fn;actions.appendChild(b)}
    btn('取消','#87918c',()=>{overlay.remove();resolve(false)});
    btn('确定并加载','#087a57',()=>{const u=url.value.trim().replace(/\/+$/,'');const c=code.value.trim();if(!/^https:\/\/(?:[a-z0-9.-]+|(?:\d{1,3}\.){3}\d{1,3})(?::\d{1,5})?$/i.test(u)){alert('请输入正确的 HTTPS 服务器地址');return}if(!c){alert('请输入旧手机的备份码');return}localStorage.setItem(CLOUD_URL_KEY,u);localStorage.setItem(CLOUD_CODE_KEY,c);if($('cloudApiUrl'))$('cloudApiUrl').value=u;if($('cloudBackupCode'))$('cloudBackupCode').value=c;overlay.remove();resolve(true)});
    panel.prepend(desc);panel.prepend(title);panel.appendChild(actions);overlay.appendChild(panel);document.body.appendChild(overlay);
  });
}
"""

backup = r"""async function cloudBackupNow(){let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}const defaultName=new Date().toLocaleDateString('zh-CN',{year:'numeric',month:'2-digit'})+'考勤备份';let name=prompt('请为本次云备份命名：',defaultName);if(name===null)return;name=name.trim();if(!name||name.length>40){alert('备份名称不能为空且不能超过40个字符');return}let replaceId=null;try{const lr=await fetch(cfg.url+'/backups',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code})});const lo=await lr.json();if(!lr.ok||!(lo.ok||lo.success))throw new Error(lo.message||lo.error||'读取现有备份记录失败');const rows=Array.isArray(lo.backups)?lo.backups:[];if(rows.length>=5){const options=rows.map((r,i)=>({text:'替换：'+(r.name||'未命名备份')+' · '+(r.createdAt?new Date(r.createdAt).toLocaleString('zh-CN',{hour12:false}):'时间未知'),value:String(i),color:'#c47a24'}));options.push({text:'取消，不进行备份',value:'cancel',color:'#78827e'});const picked=await cloudPickModal('备份已满（5/5）','请选择一条旧备份，由本次新备份替换。未选中的四条会保留：',options);if(picked==='cancel'||picked===null)return;const selected=rows[Number(picked)];if(!selected||selected.id==='legacy'){alert('这条旧版备份暂不支持替换，请先保留它并联系维护人员。');return}if(!confirm('确定用本次新备份替换这条记录吗？\n'+(selected.name||'未命名备份')+'\n'+(selected.createdAt||'')+'\n其他四条备份不会改变。'))return;replaceId=selected.id}}catch(e){alert('读取备份列表失败，已取消本次备份：'+(e.message||e));return}if(!confirm('即将把本机考勤数据加密后上传云端。继续吗？'))return;try{const snapshot={format:'kaoqin-cloud-backup-v1',createdAt:new Date().toISOString(),appVersion:'1.7.65',storage:{}};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&!k.startsWith('jigong_cloud_'))snapshot.storage[k]=localStorage.getItem(k)}const encryptedData=await cloudEncrypt(snapshot,cfg.code);const body={code:cfg.code,encryptedData,name};if(replaceId!==null)body.replaceId=replaceId;const res=await fetch(cfg.url+'/backup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const out=await res.json();if(!res.ok||!(out.ok||out.success))throw new Error(out.message||out.error||'云端备份失败');localStorage.setItem(CLOUD_TIME_KEY,String(Date.now()));cloudStatusRefresh();alert('云备份成功！\n备份名称：'+name)}catch(e){alert('备份失败：'+(e.message||e))}}"""

restore = r"""async function cloudRestoreNow(){let savedUrl=localStorage.getItem(CLOUD_URL_KEY)||"";let savedCode=localStorage.getItem(CLOUD_CODE_KEY)||"";if(!savedUrl||!savedCode){const ok=await cloudFirstRestoreSetup();if(!ok)return}let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}const choice=await cloudPickModal('选择恢复方式','请选择如何处理本机现有考勤数据。',[{text:'备份当前数据（推荐）',value:'backup',color:'#16856d'},{text:'直接覆盖恢复（不备份本机）',value:'overwrite',color:'#c7473d'},{text:'取消',value:'cancel',color:'#78827e'}]);if(choice==='cancel'||!choice)return;if(choice==='overwrite'&&!confirm('警告：直接覆盖后，本机当前考勤数据将被云端数据替换，且不会先备份本机数据。确定继续吗？'))return;if(choice==='backup'){let name=prompt('请为恢复前的本机备份命名：',new Date().toLocaleDateString('zh-CN',{year:'numeric',month:'2-digit'})+'恢复前备份');if(name===null)return;name=name.trim();if(!name||name.length>40){alert('备份名称不能为空且不能超过40个字符');return}try{const snapshot={format:'kaoqin-cloud-backup-v1',createdAt:new Date().toISOString(),appVersion:'1.7.60',storage:{}};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&!k.startsWith('jigong_cloud_'))snapshot.storage[k]=localStorage.getItem(k)}const encryptedData=await cloudEncrypt(snapshot,cfg.code);const br=await fetch(cfg.url+'/backup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code,encryptedData,name})});const bo=await br.json();if(!br.ok||!bo.ok)throw new Error(bo.message||bo.error||'当前数据备份失败');localStorage.setItem(CLOUD_TIME_KEY,String(Date.now()));cloudStatusRefresh()}catch(e){alert('当前数据备份失败，已停止恢复：'+(e.message||e));return}}try{let rows=[],legacyData=null;const lr=await fetch(cfg.url+'/backups',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code})});let lo={};try{lo=await lr.json()}catch(e){}if(lr.ok&&lo.ok&&Array.isArray(lo.backups)){rows=lo.backups.slice(0,5)}else if(lr.status===404||String(lo.error||lo.message||'').includes('NOT_FOUND')){const rr=await fetch(cfg.url+'/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code})});let ro={};try{ro=await rr.json()}catch(e){}if(!rr.ok||!ro.ok)throw new Error(ro.message||ro.error||'旧版云端备份接口也无法读取，请检查云存档地址');legacyData=ro;rows=[{id:'__legacy__',name:'原有云端备份',createdAt:null}]}else{throw new Error(lo.message||lo.error||'云端历史备份读取失败')}if(!rows.length)throw new Error('没有可恢复的云端备份');const opts=rows.map((r,i)=>({text:(r.name||'未命名备份')+'  ·  '+(r.createdAt?new Date(r.createdAt).toLocaleString('zh-CN',{hour12:false}):'原有备份'),value:String(i),color:'#16856d'}));opts.push({text:'取消',value:'cancel',color:'#78827e'});const picked=await cloudPickModal('选择云端备份','点击一条记录即可选择恢复：',opts);if(picked==='cancel'||picked===null)return;const selected=rows[Number(picked)];let ro;if(selected.id==='__legacy__'){ro=legacyData}else{const rr=await fetch(cfg.url+'/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:cfg.code,id:selected.id})});ro=await rr.json();if(!rr.ok||!ro.ok)throw new Error(ro.message||ro.error||'读取所选备份失败')}const encrypted=ro.encryptedData||ro.data;if(typeof encrypted!=='string')throw new Error('云端返回的数据格式不正确');const snapshot=await cloudDecrypt(encrypted,cfg.code);if(!snapshot||snapshot.format!=='kaoqin-cloud-backup-v1'||!snapshot.storage)throw new Error('备份内容校验失败');pendingCloudRestoreSnapshot=snapshot;const rawTime=snapshot.createdAt||selected.createdAt;let backupTime='云端未提供备份时间';if(rawTime){const d=new Date(rawTime);if(!Number.isNaN(d.getTime()))backupTime=d.toLocaleString('zh-CN',{hour12:false})}$('cloudRestoreTime').textContent='备份名称：'+(selected.name||'原有云端备份')+'\n备份时间：'+backupTime;$('cloudRestoreDialog').style.display='flex'}catch(e){alert('读取云端备份失败：'+(e.message||e))}}"""

def replace_function(source, name, replacement):
    pattern = re.compile(r"^async function " + re.escape(name) + r"\(\)\{.*$", re.M)
    source, count = pattern.subn(lambda _: replacement, source, count=1)
    if count != 1:
        raise SystemExit("未找到唯一函数：" + name)
    return source

if "function cloudPickModal(" not in s:
    marker = "async function cloudBackupNow()"
    if marker not in s:
        raise SystemExit("未找到云备份入口")
    s = s.replace(marker, helper + "\n" + marker, 1)
s = replace_function(s, "cloudBackupNow", backup)
s = replace_function(s, "cloudRestoreNow", restore)
html.write_text(s, encoding="utf-8")

g = gradle.read_text(encoding="utf-8")
g, c = re.subn(r"versionCode\s+68", "versionCode 75", g, count=1)
g, n = re.subn(r"versionName\s+'1\.7\.58'", "versionName '1.7.65'", g, count=1)
if c != 1 or n != 1:
    raise SystemExit("版本号不是预期的 1.7.58，停止修改")
gradle.write_text(g, encoding="utf-8")

# Huawei Cloud compatibility patch for the 1.7.58 source line.
# The API returns {success:true}; older UI code expected {ok:true}.
s = html.read_text(encoding="utf-8")
s = s.replace("Cloudflare 云存档", "华为云服务器云存档")
s = s.replace("https://你的Worker.workers.dev", "https://121.37.133.217")
s = s.replace("localStorage.getItem(CLOUD_URL_KEY)||''", "localStorage.getItem(CLOUD_URL_KEY)||'https://121.37.133.217'")
old_validation = r"/^https:\/\/[a-z0-9.-]+\.workers\.dev$/i.test(url)"
new_validation = r"/^https:\/\/(?:[a-z0-9.-]+|(?:\d{1,3}\.){3}\d{1,3})(?::\d{1,5})?$/i.test(url)"
s, validation_count = s.replace(old_validation, new_validation), s.count(old_validation)
if validation_count < 2:
    raise SystemExit("Huawei patch stopped: expected both cloud URL validators, found " + str(validation_count))
s = s.replace("!out.ok", "!(out.ok||out.success)")
s = s.replace("!bo.ok", "!(bo.ok||bo.success)")
s = s.replace("!lo.ok", "!(lo.ok||lo.success)")
s = s.replace("&&lo.ok", "&&(lo.ok||lo.success)")
s = s.replace("!ro.ok", "!(ro.ok||ro.success)")
html.write_text(s, encoding="utf-8")

# Correct visible release metadata and migrate the previously persisted Cloudflare URL.
s = html.read_text(encoding="utf-8")
s = s.replace("考勤助手 · 版本 1.7.58", "考勤助手 · 版本 1.7.64")
s = s.replace("请填写正确的 Cloudflare Workers 服务地址（https://xxx.workers.dev）", "请填写正确的 HTTPS 云存档服务地址")
s = s.replace("请先填写正确的 Worker 地址和备份码，并保存设置", "请先填写正确的云存档服务器地址和备份码，并保存设置")
s = s.replace("placeholder=\"https://121.37.133.217\"", "placeholder=\"https://121.37.133.217\"")
cloud_load = r"""function cloudConfigLoad(){let saved=localStorage.getItem(CLOUD_URL_KEY)||'';if(/\.workers\.dev$/i.test(saved)){saved='https://121.37.133.217';localStorage.setItem(CLOUD_URL_KEY,saved)}if($('cloudApiUrl'))$('cloudApiUrl').value=saved||'https://121.37.133.217';if($('cloudBackupCode'))$('cloudBackupCode').value=localStorage.getItem(CLOUD_CODE_KEY)||'';cloudStatusRefresh()}"""
s, cloud_load_count = re.subn(r"function cloudConfigLoad\(\)\{.*?\}", lambda _: cloud_load, s, count=1)
if cloud_load_count != 1:
    raise SystemExit("未找到唯一 cloudConfigLoad，停止构建")
html.write_text(s, encoding="utf-8")
print("Applied visible version, Huawei endpoint migration, and Cloudflare validation text fix")

# Make phone migration instructions short and highly visible; preserve existing backup code.
s = html.read_text(encoding="utf-8")
old_cloud_code = '<label for="cloudBackupCode">备份码（请妥善保存）</label><input id="cloudBackupCode" type="text" autocomplete="off" placeholder="首次使用请点击生成备份码">'
new_cloud_code = '<div style="margin:10px 0 14px;padding:12px 14px;border:1px solid #e6a23c;background:#fff7e6;color:#8a4b08;border-radius:10px;font-weight:700;line-height:1.55">换手机恢复：新手机填写相同服务器地址和原备份码，再点“从云端恢复”。<br>⚠️ 备份码丢失将无法恢复，切勿重新生成。</div><label for="cloudBackupCode">备份码（换手机请使用原码）</label><input id="cloudBackupCode" type="text" autocomplete="off" placeholder="输入原备份码；首次使用再生成">'
if s.count(old_cloud_code) != 1:
    raise SystemExit("未找到唯一备份码输入区域，停止修改")
s = s.replace(old_cloud_code, new_cloud_code)
html.write_text(s, encoding="utf-8")

print("Added prominent, concise cross-phone restore warning")

# Add a live one-month manual-delete countdown that alternates with its eligibility label.
s = html.read_text(encoding="utf-8")
old_btn_attr = 'data-manual-delete-after="${deletedManualDeleteTimestamp(p.deletedAt)||0}"'
new_btn_attr = 'data-manual-delete-after="${deletedManualDeleteTimestamp(p.deletedAt)||0}" data-manual-delete-countdown="${esc(p.deletedAt||\'\')}"'
if s.count(old_btn_attr) < 2:
    raise SystemExit("未找到历史记录和已删除人员列表中的删除按钮，停止修改")
s = s.replace(old_btn_attr, new_btn_attr)
old_refresh = """function refreshDeletedCountdowns(){document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'))});document.querySelectorAll('[data-manual-delete-after]').forEach(btn=>{const allowed=Date.now()>=Number(btn.getAttribute('data-manual-delete-after'));btn.disabled=!allowed;btn.textContent=allowed?'永久删除':'满1个月后可删'})}"""
new_refresh = """function manualDeleteCountdownText(value){const ts=deletedManualDeleteTimestamp(value);if(ts===null)return '时间未记录';let ms=Math.max(0,ts-Date.now());const days=Math.floor(ms/86400000);ms%=86400000;const hours=Math.floor(ms/3600000);ms%=3600000;const minutes=Math.floor(ms/60000);const seconds=Math.floor(ms%60000/1000);return '还需'+days+'天 '+String(hours).padStart(2,'0')+':'+String(minutes).padStart(2,'0')+':'+String(seconds).padStart(2,'0')}function refreshDeletedCountdowns(){document.querySelectorAll('[data-deleted-countdown]').forEach(el=>{el.textContent=deletedCountdownText(el.getAttribute('data-deleted-countdown'))});document.querySelectorAll('[data-manual-delete-after]').forEach(btn=>{const ts=Number(btn.getAttribute('data-manual-delete-after'));const allowed=Date.now()>=ts;btn.disabled=!allowed;if(allowed){btn.textContent='永久删除';btn.style.opacity='1'}else{const countdown=manualDeleteCountdownText(btn.getAttribute('data-manual-delete-countdown'));const showCountdown=Math.floor(Date.now()/1500)%2===1;btn.textContent=showCountdown?countdown:'满1个月后可删';btn.style.opacity=showCountdown?'1':'.62'}})}"""
if old_refresh not in s:
    raise SystemExit("未找到倒计时刷新函数，停止修改")
s = s.replace(old_refresh, new_refresh)
html.write_text(s, encoding="utf-8")
print("Added alternating one-month manual-delete countdown")

print("Applied Huawei Cloud URL and API success-field compatibility patch")

print("Applied 1.7.60 clickable restore and legacy fallback patch")



# 1.7.68: app-only restore priority; server-side lifecycle integration is deferred.
s = html.read_text(encoding="utf-8")

# All interactive text inside the history screen is green; font sizes remain untouched.
history_css = '<style id="history-interactive-green">#history button,#history a,#history .history-group-head,#history .history-deleted-main,#history .hist-row button{color:#16845f}</style>'
if 'history-interactive-green' not in s:
    s = s.replace('</head>', history_css + '</head>', 1)

# A previously saved code (including one entered on a new phone) must hide code generation.
if 'id="generateCloudBackupCodeBtn"' not in s:
    s = s.replace('onclick="generateCloudBackupCode()"', 'id="generateCloudBackupCodeBtn" onclick="generateCloudBackupCode()"', 1)
start = s.find('function cloudConfigLoad(){')
end = s.find('\nfunction saveCloudConfig(){', start)
if start < 0 or end < 0:
    raise SystemExit("无法定位 cloudConfigLoad 函数")
load_fn = """function cloudConfigLoad(){let saved=localStorage.getItem(CLOUD_URL_KEY)||'';if(/\\.workers\\.dev$/i.test(saved)){saved='https://121.37.133.217';localStorage.setItem(CLOUD_URL_KEY,saved)}if($('cloudApiUrl'))$('cloudApiUrl').value=saved||'https://121.37.133.217';const code=localStorage.getItem(CLOUD_CODE_KEY)||'';if($('cloudBackupCode'))$('cloudBackupCode').value=code;const g=$('generateCloudBackupCodeBtn');if(g)g.style.display=code?'none':'';cloudStatusRefresh()}"""
s = s[:start] + load_fn + s[end:]

# History screen: keep the top-left Back control high-contrast and make touch actions obvious.
old_css = "#history button,#history a,#history .history-group-head,#history .history-deleted-main,#history .hist-row button{color:#16845f}"
new_css = "#history button:not(.screenhead button),#history a,#history .history-group-head,#history .history-deleted-main,#history .hist-row button{color:#16845f}#history .screenhead button{color:#fff!important;background:rgba(255,255,255,.14);border-radius:12px;padding:10px 16px}#history .history-group-head{border:1px solid #d8e9e0;border-radius:12px;padding:14px 16px;font-weight:700}#history .history-person-card,#history .history-deleted-main{cursor:pointer;position:relative}#history .history-person-card:after{content:'点击查看 ›';font-size:13px;color:#16845f;margin-left:10px}#history .history-deleted-main small{display:block}#history .history-footer-hint{padding:12px;border-radius:10px;background:#edf7f1;color:#286b50;font-size:14px;text-align:center}"
if old_css not in s:
    raise SystemExit("无法定位历史记录绿色样式")
s=s.replace(old_css,new_css,1)
old_groups = "$('historyList').innerHTML=group('active','在职人员',active,cards(active))+group('inactive','停用人员',inactive,cards(inactive))+group('deleted','已删除人员',deleted,deletedCards(deleted))"
new_groups = "$('historyList').innerHTML='<div class=\\\"history-footer-hint\\\" style=\\\"margin-bottom:12px\\\">操作提示：点击人员姓名可查看个人历史；点击分组标题可展开或收起；已删除人员可点击恢复或永久删除。</div>'+group('active','在职人员',active,cards(active))+group('inactive','停用人员',inactive,cards(inactive))+group('deleted','已删除人员',deleted,deletedCards(deleted))"
if old_groups not in s:
    raise SystemExit("无法定位历史记录分组渲染位置")
s=s.replace(old_groups,new_groups,1)

# Add an explicit copy action beside the backup code input (works in Android WebView).
old_code_field = '<input id="cloudBackupCode" type="text" autocomplete="off" placeholder="输入原备份码；首次使用再生成"></div>'
new_code_field = '<div style="display:flex;gap:8px;align-items:stretch;margin-top:7px"><input id="cloudBackupCode" type="text" autocomplete="off" placeholder="输入原备份码；首次使用再生成" style="flex:1;min-width:0"><button type="button" class="light" onclick="copyCloudBackupCode()" style="white-space:nowrap;min-width:82px">复制</button></div></div>'
if old_code_field not in s:
    raise SystemExit("无法定位备份码输入框，停止添加复制按钮")
s = s.replace(old_code_field, new_code_field, 1)
copy_fn = """function copyCloudBackupCode(){const el=$('cloudBackupCode');const code=el?el.value.trim():'';if(!code){alert('当前没有可复制的备份码');return}if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(code).then(()=>alert('备份码已复制')).catch(()=>fallbackCopyCloudCode(code));return}fallbackCopyCloudCode(code)}function fallbackCopyCloudCode(code){const t=document.createElement('textarea');t.value=code;t.setAttribute('readonly','');t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();let ok=false;try{ok=document.execCommand('copy')}catch(e){}t.remove();alert(ok?'备份码已复制':'复制失败，请长按备份码输入框并选择复制')}"""
if 'function copyCloudBackupCode()' not in s:
    s=s.replace("function saveCloudConfig(){", copy_fn+"\nfunction saveCloudConfig(){", 1)
# Keep an explicit save-settings action in the cloud settings panel, and make its label clear.
s=s.replace('onclick="saveCloudConfig()">保存设置</button>', 'onclick="saveCloudConfig()">保存设置</button>', 1)

# Saved old codes hide the generate button immediately after manual save or first-phone setup.
start = s.find('function saveCloudConfig(){')
end = s.find('\nfunction generateCloudBackupCode()', start)
if start < 0 or end < 0:
    raise SystemExit("无法定位 saveCloudConfig 函数")
save_fn = """function saveCloudConfig(){const url=$('cloudApiUrl').value.trim().replace(/\\/$/,'');const code=$('cloudBackupCode').value.trim();if(!/^https:\\/\\/(?:[a-z0-9.-]+|(?:\\d{1,3}\\.){3}\\d{1,3})(?::\\d{1,5})?$/i.test(url)){alert('请填写正确的 HTTPS 云存档服务地址');return}if(!/^[A-Za-z0-9_-]{32,100}$/.test(code)){alert('请填写有效备份码，或先点击“生成备份码”');return}localStorage.setItem(CLOUD_URL_KEY,url);localStorage.setItem(CLOUD_CODE_KEY,code);const g=$('generateCloudBackupCodeBtn');if(g)g.style.display='none';cloudStatusRefresh();alert('云存档设置已保存。请妥善保存备份码。')}"""
s = s[:start] + save_fn + s[end:]
s = s.replace("localStorage.setItem(CLOUD_CODE_KEY,c);if($('cloudApiUrl'))", "localStorage.setItem(CLOUD_CODE_KEY,c);const g=$('generateCloudBackupCodeBtn');if(g)g.style.display='none';if($('cloudApiUrl'))", 1)

# Replace the complete restore function. This version is deliberately local-only:
# the server member lifecycle API is deferred as requested.
start = s.find('function confirmCloudRestore(){')
end = s.find('\nasync function cloudRestoreNow()', start)
if start < 0 or end < 0:
    raise SystemExit("无法定位完整的 confirmCloudRestore 函数")
restore_fn = r"""async function confirmCloudRestore(){
 if(!pendingCloudRestoreSnapshot)return;
 const snapshot=pendingCloudRestoreSnapshot;
 try{
   if(!snapshot.storage||typeof snapshot.storage!=='object')throw new Error('备份数据格式不正确');
   const multiKey=MULTI;
   const currentNormal=people.filter(p=>!p.deleted).map(p=>JSON.parse(JSON.stringify(p)));
   let multiData={};
   try{multiData=JSON.parse(snapshot.storage[multiKey]||'{}')}catch(e){multiData={}}
   if(!multiData||typeof multiData!=='object')multiData={};
   const backupPeople=Array.isArray(multiData.people)?multiData.people:[];
   const restored=new Map();
   backupPeople.forEach(p=>{if(p&&p.id!==undefined&&p.id!==null)restored.set(String(p.id),JSON.parse(JSON.stringify(p)))});
   // The pre-restore normal roster always wins, including inactive (active=false) members.
   currentNormal.forEach(p=>{
     p.deleted=false;
     delete p.deletedAt;
     delete p.deletedReminder48h;
     restored.set(String(p.id),p);
   });
   multiData.people=Array.from(restored.values());
   snapshot.storage[multiKey]=JSON.stringify(multiData);
   // Restore all backed-up app data, preserving cloud connection settings on this device.
   const keepCloud={};
   for(let i=0;i<localStorage.length;i++){
     const k=localStorage.key(i);
     if(k&&k.startsWith('jigong_cloud_'))keepCloud[k]=localStorage.getItem(k);
   }
   for(let i=localStorage.length-1;i>=0;i--){
     const k=localStorage.key(i);
     if(k&&!k.startsWith('jigong_cloud_'))localStorage.removeItem(k);
   }
   for(const [k,v] of Object.entries(snapshot.storage)){
     if(typeof v==='string'&&!k.startsWith('jigong_cloud_'))localStorage.setItem(k,v);
   }
   for(const [k,v] of Object.entries(keepCloud))localStorage.setItem(k,v);
   // Apply restored storage to live JavaScript state immediately; WebView reload alone is unreliable.
   people=Array.isArray(multiData.people)?multiData.people:[];
   settings=read(SK,{wage:0});
   eventLog=read(EVENTS,[]);
   if(typeof activeId!=='undefined'&&!people.some(p=>p.id===activeId))activeId=people.find(p=>!p.deleted)?.id||people[0]?.id||null;
   if(typeof renderPeople==='function')renderPeople();
   if(typeof renderPerson==='function'&&typeof activeId!=='undefined'&&activeId)renderPerson();
   closeCloudRestoreDialog();
   alert('云端数据已应用到当前程序。已优先保留恢复前所有未删除成员（包括停用成员），其他成员按备份状态恢复。');
 }catch(e){
   closeCloudRestoreDialog();
   alert('恢复未执行：'+(e.message||e));
 }
}"""
s = s[:start] + restore_fn + s[end:]
# Show the restore-priority rules before the user confirms the restore.
modal_start = s.find('<div class="cloud-restore-overlay" id="cloudRestoreDialog"')
modal_end = s.find('</body></html>', modal_start)
if modal_start < 0 or modal_end < 0:
    raise SystemExit("无法定位云恢复确认弹窗")
restore_modal = """<div class="cloud-restore-overlay" id="cloudRestoreDialog" onclick="if(event.target===this)closeCloudRestoreDialog()"><div class="cloud-restore-dialog" role="dialog" aria-modal="true" aria-labelledby="cloudRestoreTitle"><h3 class="cloud-restore-title" id="cloudRestoreTitle">恢复前请确认</h3><div class="cloud-restore-time" id="cloudRestoreTime">备份名称和时间</div><div class="cloud-restore-warning" style="text-align:left;line-height:1.65">• 本机当前所有未删除成员优先保留，包括停用成员。<br>• 备份中其他成员按备份里的删除状态恢复。<br>• 已删除成员的删除时间和保留倒计时以备份记录为准；旧备份可能不包含服务器后来发生的变更。<br>• 删除满1个月后可手动永久删除，满3个月后按本机记录时间自动永久删除。<br><span style="color:#16845f;font-weight:700">请确认备份内容正确，再继续恢复。</span></div><div class="cloud-restore-actions"><button class="light" onclick="closeCloudRestoreDialog()">取消</button><button onclick="confirmCloudRestore()">我知道了，继续恢复</button></div></div></div>"""
s = s[:modal_start] + restore_modal + s[modal_end:]
html.write_text(s, encoding="utf-8")
print("Applied 1.7.68 app-only restore priority, saved-code visibility, and pre-restore warning")


# 1.7.66: force a clean app re-initialization after applying restored local storage.
# The live-render helper names differ across source revisions; reload is the reliable
# way to make every screen and derived state read the restored persistent data.
s = html.read_text(encoding="utf-8")
restore_start = s.find("function confirmCloudRestore(){")
restore_end = s.find("\nasync function cloudRestoreNow()", restore_start)
if restore_start < 0 or restore_end < 0:
    raise SystemExit("1.7.66 restore patch: cannot locate restore confirmation function")
restore_body = s[restore_start:restore_end]
old_live = """   if(typeof renderPeople==='function')renderPeople();
   if(typeof renderPerson==='function'&&typeof activeId!=='undefined'&&activeId)renderPerson();
   closeCloudRestoreDialog();
   alert('云端数据已应用到当前程序。已优先保留恢复前所有未删除成员（包括停用成员），其他成员按备份状态恢复。');"""
new_live = """   closeCloudRestoreDialog();
   alert('云端数据已写入本机，程序即将重新加载并应用恢复结果。');
   location.reload();"""
if old_live not in restore_body:
    raise SystemExit("1.7.66 restore patch: expected live-render block not found")
restore_body = restore_body.replace(old_live, new_live, 1)
s = s[:restore_start] + restore_body + s[restore_end:]
s = s.replace("考勤助手 · 版本 1.7.64", "考勤助手 · 版本 1.7.66")
html.write_text(s, encoding="utf-8")
g = gradle.read_text(encoding="utf-8")
g, c = re.subn(r"versionCode\s+75", "versionCode 76", g, count=1)
g, n = re.subn(r"versionName\s+'1\.7\.65'", "versionName '1.7.66'", g, count=1)
if c != 1 or n != 1:
    raise SystemExit("1.7.66 version bump failed")
gradle.write_text(g, encoding="utf-8")
print("Applied 1.7.66 restore reload and version bump")

# Rebuild trigger: verify the current 1.7.66 release APK from the maintained patch pipeline.
