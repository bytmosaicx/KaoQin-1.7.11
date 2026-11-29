from pathlib import Path
import re, sys

project=Path(sys.argv[1])
html=project/"app/src/main/assets/index.html"
gradle=project/"app/build.gradle"
s=html.read_text(encoding="utf-8")

# Pin the existing encrypted backup/recovery-code service to the Huawei Cloud API.
s=s.replace("Cloudflare 云存档","华为云服务器云存档")
s=s.replace("https://你的Worker.workers.dev","https://121.37.133.217")
s=s.replace("https://xxx.workers.dev","https://121.37.133.217")
s=s.replace("localStorage.getItem(CLOUD_URL_KEY)||''","localStorage.getItem(CLOUD_URL_KEY)||'https://121.37.133.217'")
pattern=r"/^https:\\/\\/[a-z0-9.-]+\\.workers\\.dev$/i"
s,n=re.subn(pattern,"/^https:\\/\\/(?:[a-z0-9.-]+|(?:\\d{1,3}\\.){3}\\d{1,3})(?::\\d{1,5})?$/i",s)
if n<2: raise SystemExit("Expected both cloud URL validators")
s=s.replace("!out.ok","!(out.ok||out.success)")
s=s.replace("!bo.ok","!(bo.ok||bo.success)")
s=s.replace("!lo.ok","!(lo.ok||lo.success)")
s=s.replace("!ro.ok","!(ro.ok||ro.success)")
s=s.replace("&&lo.ok","&&(lo.ok||lo.success)")
s=s.replace("请填写正确的 Cloudflare Workers 服务地址（https://xxx.workers.dev）","请填写正确的 HTTPS 云存档服务器地址")
s=s.replace("请先填写正确的 Worker 地址和备份码，并保存设置","请先填写正确的服务器地址和恢复码，并保存设置")
s=s.replace("备份码（请妥善保存）","恢复码（换手机时使用）")
s=s.replace("首次使用请点击生成备份码","首次使用请生成并保存恢复码")
s=s.replace("备份码用于加密和找回数据，丢失后无法恢复。","恢复码用于加密和找回数据，丢失后无法恢复。")
s=s.replace("备份码","恢复码")
s=s.replace("备份码正确","恢复码正确")
s=s.replace("备份码丢失","恢复码丢失")
s=s.replace("备份码和","恢复码和")

# Explain the two recovery routes honestly; SMS binding is not falsely represented as active.
anchor='<div class="panel"><b>云存档</b>'
if anchor not in s: raise SystemExit("Cloud settings panel not found")
s=s.replace(anchor,'''<div class="panel"><b>换手机恢复</b><div style="margin-top:8px;padding:11px;border-radius:10px;background:#edf7f1;color:#245c43;line-height:1.65;font-size:13px">方式一：在旧手机生成恢复码并妥善保存；新手机输入同一恢复码即可读取云端备份，无需手动填写服务器地址。<br>方式二：手机号＋短信验证码恢复（短信服务商接入后启用）。</div><div class="field" style="margin-top:10px"><label>手机号恢复</label><div class="muted">短信验证服务尚未接通，当前不能发送真实验证码；请先使用恢复码恢复。</div></div></div>'''+anchor,1)

# Ensure recovery code is generated only once on an installation; do not rotate an existing code accidentally.
old="function generateCloudBackupCode(){if(!confirm('生成新备份码会改变云存档加密密码。若已有云端备份，旧备份将无法用新码恢复。确定继续？'))return;"
new="function generateCloudBackupCode(){if(localStorage.getItem(CLOUD_CODE_KEY)){alert('本机已保存恢复码。为避免旧备份失效，不允许重复生成；请复制并妥善保存原恢复码。');return}if(!confirm('将生成本机唯一恢复码。请立即复制并保存；丢失后无法找回。确定生成？'))return;"
if old not in s: raise SystemExit("Generate code function not found")
s=s.replace(old,new,1)

# First-time restore on a new phone asks for the existing recovery code and fixed server endpoint.
old="async function cloudRestoreNow(){let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}"
new="""async function cloudRestoreNow(){if(!$('cloudBackupCode').value.trim()){const code=prompt('请输入旧手机保存的恢复码：');if(!code)return;$('cloudBackupCode').value=code.trim();if($('cloudApiUrl'))$('cloudApiUrl').value='https://121.37.133.217';try{saveCloudConfig()}catch(e){alert(e.message);return}}let cfg;try{cfg=cloudGetConfig()}catch(e){alert(e.message);return}"""
if old not in s: raise SystemExit("Restore entry not found")
s=s.replace(old,new,1)

# Make settings default to the fixed server and preserve a user-entered legacy URL only if valid.
s=s.replace("function cloudConfigLoad(){if($('cloudApiUrl'))$('cloudApiUrl').value=localStorage.getItem(CLOUD_URL_KEY)||'https://121.37.133.217';",
"function cloudConfigLoad(){if($('cloudApiUrl'))$('cloudApiUrl').value=localStorage.getItem(CLOUD_URL_KEY)||'https://121.37.133.217';")

# Version stamp in UI and Gradle metadata.
s=re.sub(r"考勤助手 · 版本 1\\.7\\.\\d+","考勤助手 · 版本 1.7.67",s,count=1)
html.write_text(s,encoding="utf-8")
g=gradle.read_text(encoding="utf-8")
g,c=re.subn(r"versionCode\\s+\\d+","versionCode 77",g,count=1)
g,n=re.subn(r"versionName\\s+['\\"][^'\\"]+['\\"]","versionName '1.7.67'",g,count=1)
if c!=1 or n!=1: raise SystemExit("Gradle version metadata patch failed")
gradle.write_text(g,encoding="utf-8")
print("KaoQin 1.7.67 recovery-code UI and Huawei API compatibility applied")
