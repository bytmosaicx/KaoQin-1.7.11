from pathlib import Path
import re, sys

project=Path(sys.argv[1])
html=project/"app/src/main/assets/index.html"
gradle=project/"app/build.gradle"
s=html.read_text(encoding="utf-8")

# Replace the legacy Workers-only configuration with the fixed Huawei HTTPS API.
s=s.replace("将本机考勤数据加密后备份到您的 Cloudflare 云存档","将本机考勤数据加密后备份到华为云服务器；换手机可使用恢复码")
s=s.replace('placeholder="https://你的Worker.workers.dev"','value="https://121.37.133.217" placeholder="https://121.37.133.217"')
s=s.replace('云存档服务地址','云服务器地址')
s=s.replace('备份码（请妥善保存）','恢复码（请妥善保存，换手机使用）')
s=s.replace('首次使用请点击生成备份码','首次使用请生成恢复码')
s=s.replace('生成备份码','生成恢复码')
s=s.replace('备份码用于加密和找回数据','恢复码用于加密和找回数据')
s=s.replace('Cloudflare Workers 服务地址（https://xxx.workers.dev）','HTTPS 云服务器地址')
s=s.replace('Worker 地址和备份码','云服务器地址和恢复码')
s=s.replace('Worker 已绑定 D1 数据库','服务器地址正确且恢复码匹配')

# Fixed server URL and allow only HTTPS host/IP with optional port.
s=s.replace("localStorage.getItem(CLOUD_URL_KEY)||''","localStorage.getItem(CLOUD_URL_KEY)||'https://121.37.133.217'")
s=s.replace("/^https:\\/\\/[a-z0-9.-]+\\.workers\\.dev$/i","/^https:\\/\\/(?:[a-z0-9.-]+|(?:\\d{1,3}\\.){3}\\d{1,3})(?::\\d{1,5})?$/i")
s=s.replace("!out.ok","!(out.ok||out.success)")
s=s.replace("!bo.ok","!(bo.ok||bo.success)")
s=s.replace("!lo.ok","!(lo.ok||lo.success)")
s=s.replace("!ro.ok","!(ro.ok||ro.success)")
s=s.replace("&&lo.ok","&&(lo.ok||lo.success)")

# Preserve an existing code on this phone; generate once only.
s=s.replace("function generateCloudBackupCode(){if(!confirm(","function generateCloudBackupCode(){if(localStorage.getItem(CLOUD_CODE_KEY)){alert('本机已有恢复码，请复制并保存原恢复码，不要重新生成。');return}if(!confirm(")
# New device can enter the saved recovery code; server address is prefilled.
s=s.replace("async function cloudRestoreNow(){let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}",
"async function cloudRestoreNow(){if(!$('cloudBackupCode').value.trim()){const code=prompt('请输入旧手机保存的恢复码');if(!code)return;$('cloudBackupCode').value=code.trim();if($('cloudApiUrl'))$('cloudApiUrl').value='https://121.37.133.217';}let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}try{const vr=await fetch(cfg.url+'/recovery/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recoveryCode:cfg.code})});const va=await vr.json();if(!vr.ok||!va.success)throw new Error(va.message||'恢复码验证失败')}catch(e){alert('恢复码验证失败：'+(e.message||e));return}")
# Ensure the post-1.7.60 cloud handlers actually call the recovery API.
backup_gate = "try{const rr=await fetch(cfg.url+'/recovery/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recoveryCode:cfg.code})});const ra=await rr.json();if(!rr.ok||!ra.success)throw new Error(ra.message||'恢复码登记失败')}catch(e){alert('恢复码登记失败：'+(e.message||e));return}"
restore_gate = "try{const vr=await fetch(cfg.url+'/recovery/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({recoveryCode:cfg.code})});const va=await vr.json();if(!vr.ok||!va.success)throw new Error(va.message||'恢复码验证失败')}catch(e){alert('恢复码验证失败：'+(e.message||e));return}"
s, nb = re.subn(r"(async function cloudBackupNow\(\)\{.*?let cfg;try\{cfg=cloudGetConfig\(\)\}catch\(e\)\{alert\(e.message\);return\})", lambda m:m.group(1)+backup_gate, s, count=1, flags=re.S)
s, nr = re.subn(r"(async function cloudRestoreNow\(\)\{.*?let cfg;try\{cfg=cloudGetConfig\(\)\}catch\(e\)\{alert\(e.message\);return\})", lambda m:m.group(1)+restore_gate, s, count=1, flags=re.S)
if nb != 1 or nr != 1: raise SystemExit("Recovery API integration did not match handlers: "+str(nb)+","+str(nr))

s=s.replace("考勤助手 · 版本 1.7.66","考勤助手 · 版本 1.7.67")
html.write_text(s,encoding="utf-8")

g=gradle.read_text(encoding="utf-8")
if re.search(r"versionCode\\s+\\d+", g):
    g = re.sub(r"versionCode\\s+\\d+", "versionCode 77", g, count=1)
else:
    raise SystemExit("versionCode declaration not found")
if re.search(r"versionName\\s+['\\\"][^'\\\"]+['\\\"]", g):
    g = re.sub(r"versionName\\s+['\\\"][^'\\\"]+['\\\"]", "versionName '1.7.67'", g, count=1)
else:
    raise SystemExit("versionName declaration not found")
gradle.write_text(g,encoding="utf-8")
print("Applied fixed Huawei endpoint, cross-phone recovery-code UX, API response compatibility and version 1.7.67")
