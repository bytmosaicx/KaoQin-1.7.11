from pathlib import Path
import re, sys

project = Path(sys.argv[1])
html = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
s = html.read_text(encoding="utf-8")

# 1) The Huawei API endpoint is an internal app constant, not a user-editable field.
if "const CLOUD_API_URL" not in s:
    s = s.replace(
        "const CLOUD_URL_KEY='jigong_cloud_api_url_v1',CLOUD_CODE_KEY=",
        "const CLOUD_API_URL='https://121.37.133.217';\nconst CLOUD_URL_KEY='jigong_cloud_api_url_v1',CLOUD_CODE_KEY=",
        1
    )
if "const CLOUD_API_URL" not in s:
    raise SystemExit("Could not add fixed cloud API endpoint")
s = s.replace("localStorage.getItem(CLOUD_URL_KEY)||''", "localStorage.getItem(CLOUD_URL_KEY)||CLOUD_API_URL")
s = s.replace("saved='https://121.37.133.217'", "saved=CLOUD_API_URL")
s = s.replace("saved||'https://121.37.133.217'", "saved||CLOUD_API_URL")

# Replace the cloud panel with a compact version that contains no server URL input.
start_token = '<div class="panel cloud-panel-168">'
end_token = '<div class="panel"><b>软件信息</b>'
start = s.find(start_token)
end = s.find(end_token, start + len(start_token))
if start < 0 or end < 0:
    raise SystemExit("Could not locate current cloud panel")
panel = """<div class="panel cloud-panel-169">
  <div class="cloud-head"><div><b>云存档</b><p class="muted">本机考勤数据加密备份至华为云；换手机时只需输入原恢复码。</p></div><span class="cloud-secure-tag" title="此标识仅表示加密存储，不是按钮">加密存储</span></div>
  <div class="cloud-recovery-card" id="cloudRecovery">
    <div class="cloud-recovery-title"><b>恢复码</b><span>换手机时使用旧手机的原恢复码</span></div>
    <div class="cloud-code-row"><input id="cloudBackupCode" type="password" autocomplete="off" placeholder="首次备份生成，换手机时输入原码"><button type="button" class="light cloud-mini-btn" onclick="toggleCloudCodeVisibility()" id="cloudCodeVisibilityBtn">显示</button><button type="button" class="light cloud-mini-btn" onclick="copyCloudBackupCode()" id="cloudCodeCopyBtn">复制</button></div>
    <div class="cloud-code-hint">恢复码用于加密和解密云端数据。请妥善保存；丢失后无法找回，原手机切勿重新生成。</div>
    <div class="cloud-code-actions"><button type="button" class="light smallbtn" id="generateCloudBackupCodeBtn" onclick="generateCloudBackupCode()">首次生成恢复码</button></div>
  </div>
  <div class="cloud-status-card"><span class="cloud-status-dot" id="cloudStatusDot"></span><div><b>备份状态</b><div class="muted" id="cloudBackupStatus">正在读取本机备份状态…</div></div></div>
  <button class="cloud-primary-action" onclick="cloudBackupNow()">立即备份<span>加密上传当前手机考勤数据</span></button>
  <div class="cloud-secondary-actions"><button class="light" onclick="cloudRestoreNow()">从云端恢复</button><button class="light" onclick="saveCloudConfig()">保存设置</button></div>
  <div class="cloud-restore-note"><b>换手机恢复</b><br>新手机点击“从云端恢复”，输入旧手机的原恢复码，即可验证、下载并解密云端备份。恢复前会确认是否覆盖本机数据。</div>
  <p class="muted cloud-independent-note">云存档使用独立的华为云服务。</p>
</div>
"""
s = s[:start] + panel + s[end:]

css = """<style id="cloud-panel-169">
.cloud-panel-169{padding:18px!important}
.cloud-panel-169 .cloud-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:14px}
.cloud-panel-169 .cloud-head b{font-size:21px}
.cloud-panel-169 .cloud-head p{margin:7px 0 0;line-height:1.55}
.cloud-panel-169 .cloud-secure-tag{flex:none;padding:5px 9px;border-radius:20px;background:#eaf5ef;color:#176b55;font-size:12px;font-weight:700;pointer-events:none}
.cloud-panel-169 .cloud-recovery-card{margin:14px 0;padding:14px;border:1px solid #dce9e1;border-radius:14px;background:#f8fbf9}
.cloud-panel-169 .cloud-recovery-title{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}
.cloud-panel-169 .cloud-recovery-title b{font-size:17px;color:#176b55}
.cloud-panel-169 .cloud-recovery-title span{font-size:12px;color:#74827b}
.cloud-panel-169 .cloud-code-row{display:flex;gap:7px;align-items:stretch}
.cloud-panel-169 .cloud-code-row input{flex:1;min-width:0;width:0;box-sizing:border-box;font-size:15px}
.cloud-panel-169 .cloud-mini-btn{flex:none;min-width:52px;padding:8px 10px!important;cursor:pointer;position:relative;z-index:2}
.cloud-panel-169 .cloud-code-hint{margin-top:9px;color:#77847d;font-size:12px;line-height:1.55}
.cloud-panel-169 .cloud-code-actions{margin-top:9px;display:flex;justify-content:flex-end}
.cloud-panel-169 .cloud-code-actions button{font-size:13px}
.cloud-panel-169 .cloud-status-card{display:flex;gap:10px;align-items:flex-start;margin:14px 0;padding:12px;border-radius:12px;background:#f2f6f3}
.cloud-panel-169 .cloud-status-dot{width:9px;height:9px;margin-top:5px;border-radius:50%;background:#9aa79f;flex:none}
.cloud-panel-169 .cloud-status-dot.ok{background:#19965b}.cloud-panel-169 .cloud-status-dot.bad{background:#d34d43}
.cloud-panel-169 .cloud-status-card b{font-size:14px}
.cloud-panel-169 .cloud-status-card .muted{margin-top:3px;font-size:13px;line-height:1.5}
.cloud-panel-169 .cloud-primary-action{width:100%;min-height:58px;border:0;border-radius:13px;background:var(--g,#176b55);color:#fff;font-size:18px;font-weight:700;cursor:pointer}
.cloud-panel-169 .cloud-primary-action span{display:block;margin-top:3px;font-size:11px;font-weight:400;opacity:.88}
.cloud-panel-169 .cloud-secondary-actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.cloud-panel-169 .cloud-secondary-actions button{min-height:48px;border-radius:12px;font-weight:650;cursor:pointer}
.cloud-panel-169 .cloud-restore-note{margin-top:15px;padding:12px 13px;border:1px solid #e8d7a7;border-radius:12px;background:#fff8e8;color:#77551a;font-size:13px;line-height:1.65}
.cloud-panel-169 .cloud-independent-note{margin:10px 0 0;font-size:12px}
@media(max-width:380px){.cloud-panel-169 .cloud-recovery-title{align-items:flex-start;flex-direction:column}.cloud-panel-169 .cloud-code-row{gap:5px}.cloud-panel-169 .cloud-mini-btn{min-width:44px;padding:7px!important;font-size:12px}}
</style>
"""
s = re.sub(r'<style id="cloud-panel-168">.*?</style>', '', s, flags=re.S)
s = s.replace("</head>", css + "</head>", 1)

# Rewire settings to fixed server URL; preserve the existing recovery code on the old phone.
a = s.find("function cloudConfigLoad(){")
b = s.find("\nfunction generateCloudBackupCode(){", a)
if a < 0 or b < 0:
    raise SystemExit("Could not locate cloud config functions")
config = """function cloudConfigLoad(){localStorage.setItem(CLOUD_URL_KEY,CLOUD_API_URL);if($('cloudBackupCode'))$('cloudBackupCode').value=localStorage.getItem(CLOUD_CODE_KEY)||'';const g=$('generateCloudBackupCodeBtn');if(g)g.style.display=localStorage.getItem(CLOUD_CODE_KEY)?'none':'';cloudStatusRefresh()}
function saveCloudConfig(){const code=$('cloudBackupCode').value.trim();if(!/^[a-f0-9]{48}$/i.test(code)){alert('请输入有效的48位恢复码，或首次备份前生成恢复码');return}localStorage.setItem(CLOUD_URL_KEY,CLOUD_API_URL);localStorage.setItem(CLOUD_CODE_KEY,code);const g=$('generateCloudBackupCodeBtn');if(g)g.style.display='none';cloudStatusRefresh();alert('恢复码已保存在本机。请妥善保存原恢复码。')}
"""
s = s[:a] + config + s[b:]

# Make sure both buttons have real implementations and a clipboard fallback.
helpers = """function toggleCloudCodeVisibility(){const el=$('cloudBackupCode'),btn=$('cloudCodeVisibilityBtn');if(!el)return;const show=el.type==='password';el.type=show?'text':'password';if(btn)btn.textContent=show?'隐藏':'显示'}
async function copyCloudBackupCode(){const el=$('cloudBackupCode');const code=(el?.value||localStorage.getItem(CLOUD_CODE_KEY)||'').trim();if(!code){alert('当前没有恢复码，请先生成或输入原恢复码');return}try{if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(code)}else{const t=document.createElement('textarea');t.value=code;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();if(!document.execCommand('copy'))throw new Error('复制操作未获系统允许');t.remove()}alert('恢复码已复制，请妥善保存。')}catch(e){alert('自动复制失败，请点击“显示”后长按恢复码手动复制。')}}
"""
s = re.sub(r'function toggleCloudCodeVisibility\(\).*?\}', '', s)
s = re.sub(r'async function copyCloudBackupCode\(\).*?\}', '', s)
marker = "function generateCloudBackupCode(){"
if marker not in s: raise SystemExit("generateCloudBackupCode function missing")
s = s.replace(marker, helpers + marker, 1)

# The first-time new-phone flow asks for ONLY the original 48-hex recovery code.
a = s.find("function cloudFirstRestoreSetup")
b = s.find("async function cloudBackupNow", a)
if a < 0 or b < 0: raise SystemExit("Could not locate first-restore dialog")
picker = """function cloudPickModal(title,message,buttons){return new Promise(resolve=>{const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;z-index:99999;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:22px;box-sizing:border-box';const panel=document.createElement('div');panel.style.cssText='width:100%;max-width:520px;background:#fff;border-radius:18px;padding:22px;box-sizing:border-box;color:#17211e;box-shadow:0 12px 40px rgba(0,0,0,.24);font-size:16px';const h=document.createElement('div');h.textContent=title;h.style.cssText='font-size:21px;font-weight:700;margin-bottom:12px';const p=document.createElement('div');p.textContent=message;p.style.cssText='white-space:pre-line;line-height:1.6;color:#53615b;margin-bottom:20px';const actions=document.createElement('div');actions.style.cssText='display:flex;flex-direction:column;gap:12px';function close(value){overlay.remove();resolve(value)}buttons.forEach(b=>{const el=document.createElement('button');el.type='button';el.textContent=b.text;el.style.cssText='width:100%;min-height:54px;border:0;border-radius:12px;padding:12px 16px;font-size:17px;font-weight:600;color:#fff;background:'+(b.color||'#16856d')+';text-align:center';el.addEventListener('click',()=>close(b.value));actions.appendChild(el)});panel.append(h,p,actions);overlay.appendChild(panel);document.body.appendChild(overlay)})}"""
first_restore = """function cloudFirstRestoreSetup(){return new Promise(resolve=>{const code=prompt('请输入旧手机保存的48位恢复码。无需填写服务器地址。');if(!code){resolve(false);return}const value=code.trim();if(!/^[a-f0-9]{48}$/i.test(value)){alert('恢复码格式不正确，应为48位字符。');resolve(false);return}localStorage.setItem(CLOUD_URL_KEY,CLOUD_API_URL);localStorage.setItem(CLOUD_CODE_KEY,value);if($('cloudBackupCode'))$('cloudBackupCode').value=value;resolve(true)})}
"""
s = s[:a] + picker + "\\n" + first_restore + s[b:]

# New-phone restore must default to the fixed Huawei endpoint, ask for code if absent, then verify before download.
old = 'async function cloudRestoreNow(){let savedUrl=localStorage.getItem(CLOUD_URL_KEY)||"";let savedCode=localStorage.getItem(CLOUD_CODE_KEY)||"";if(!savedUrl||!savedCode){const ok=await cloudFirstRestoreSetup();if(!ok)return}let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}'
new = 'async function cloudRestoreNow(){localStorage.setItem(CLOUD_URL_KEY,CLOUD_API_URL);let savedCode=localStorage.getItem(CLOUD_CODE_KEY)||($("cloudBackupCode")?.value||"").trim();if(!savedCode){const ok=await cloudFirstRestoreSetup();if(!ok)return;savedCode=localStorage.getItem(CLOUD_CODE_KEY)||""}let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}'
if old not in s: raise SystemExit("Could not patch restore entry point")
s = s.replace(old,new,1)

# cloudGetConfig must not depend on a removed URL input.
a = s.find("function cloudGetConfig(){")
b = s.find("function cloudFirstRestoreSetup", a)
if a < 0 or b < 0: raise SystemExit("Could not locate cloudGetConfig")
get_config = """function cloudGetConfig(){const code=($('cloudBackupCode')?.value||localStorage.getItem(CLOUD_CODE_KEY)||'').trim();if(!/^[a-f0-9]{48}$/i.test(code))throw new Error('请输入有效的48位恢复码');localStorage.setItem(CLOUD_URL_KEY,CLOUD_API_URL);localStorage.setItem(CLOUD_CODE_KEY,code);return {url:CLOUD_API_URL,code}}"""
s = s[:a] + get_config + s[b:]

# Show actual server reachability separately from backup timestamp.
a = s.find("function cloudStatusRefresh(){")
b = s.find("\nasync function cloudCryptoKey",a)
if a < 0 or b < 0: raise SystemExit("Could not locate cloudStatusRefresh")
status_fn = """async function cloudStatusRefresh(){const t=Number(localStorage.getItem(CLOUD_TIME_KEY)||0);if($('cloudBackupStatus'))$('cloudBackupStatus').textContent=t?'最近一次云备份：'+new Date(t).toLocaleString('zh-CN'):'尚未进行云备份';const dot=$('cloudStatusDot');if(dot){dot.className='cloud-status-dot';try{const r=await fetch(CLOUD_API_URL+'/health',{cache:'no-store'});const j=await r.json();dot.classList.add(r.ok&&j.success?'ok':'bad')}catch(e){dot.classList.add('bad')}}}"""
s = s[:a] + status_fn + s[b:]

# Fix app version marker and Android package version.
s = s.replace("appVersion:'1.7.65'", "appVersion:'1.7.69'")
s = s.replace("appVersion:'1.7.60'", "appVersion:'1.7.69'")
s = s.replace("考勤助手 · 版本 1.7.68", "考勤助手 · 版本 1.7.69")
g = gradle.read_text(encoding="utf-8")
g = re.sub(r"versionCode\s+\d+", "versionCode 79", g, count=1)
g = re.sub(r"versionName\s+['\"][^'\"][^'\"]*['\"]", "versionName '1.7.69'", g, count=1)
if "versionCode 79" not in g or "versionName '1.7.69'" not in g:
    raise SystemExit("Could not set Android version 1.7.69")
gradle.write_text(g, encoding="utf-8")
if "function cloudPickModal(" not in s:
    insert_at = s.find("async function cloudBackupNow")
    if insert_at < 0: raise SystemExit("Could not locate backup handler for modal helper")
    s = s[:insert_at] + picker + "\\n" + s[insert_at:]
html.write_text(s, encoding="utf-8")

# Structural checks; JavaScript syntax is checked in a separate build step.
checks = ["cloud-panel-169", "CLOUD_API_URL", "toggleCloudCodeVisibility", "copyCloudBackupCode", "function cloudFirstRestoreSetup", "无需填写服务器地址", "function cloudGetConfig", "async function cloudBackupNow", "async function cloudRestoreNow"]
missing = [x for x in checks if x not in s]
if missing: raise SystemExit("1.7.69 patch missing: " + ", ".join(missing))
print("Applied 1.7.69 fixed-endpoint UI, recovery-code-only new-device restore, and functional show/copy controls.")
