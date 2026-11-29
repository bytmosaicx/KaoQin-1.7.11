from pathlib import Path
import re, sys

project = Path(sys.argv[1])
html = project / "app/src/main/assets/index.html"
gradle = project / "app/build.gradle"
s = html.read_text(encoding="utf-8")

start_token = '<div class="panel"><b>云存档</b>'
end_token = '<div class="panel"><b>软件信息</b>'
start = s.find(start_token)
end = s.find(end_token, start + len(start_token))
if start < 0 or end < 0:
    raise SystemExit("1.7.68 UI patch: cloud panel or software information boundary not found")
if s.find(start_token, start + 1) >= 0:
    raise SystemExit("1.7.68 UI patch: duplicate cloud panels found")

panel = """<div class="panel cloud-panel-168">
  <div class="cloud-head"><div><b>云存档</b><p class="muted">将本机考勤数据加密备份至华为云，更换手机后可使用原恢复码找回数据。</p></div><span class="cloud-secure-tag">加密存储</span></div>
  <div class="field"><label for="cloudApiUrl">云服务器地址</label><input id="cloudApiUrl" type="url" value="https://121.37.133.217" placeholder="https://121.37.133.217" autocomplete="url"></div>
  <div class="cloud-recovery-card" id="cloudRecovery">
    <div class="cloud-recovery-title"><b>恢复码</b><span>换手机时必须使用原恢复码</span></div>
    <div class="cloud-code-row"><input id="cloudBackupCode" type="password" autocomplete="off" placeholder="输入或粘贴原恢复码"><button type="button" class="light cloud-mini-btn" onclick="toggleCloudCodeVisibility()" id="cloudCodeVisibilityBtn">显示</button><button type="button" class="light cloud-mini-btn" onclick="copyCloudBackupCode()">复制</button></div>
    <div class="cloud-code-hint">恢复码用于加密和解密云端数据。请妥善保存；丢失后无法找回，切勿在原手机重新生成。</div>
    <div class="cloud-code-actions"><button type="button" class="light smallbtn" id="generateCloudBackupCodeBtn" onclick="generateCloudBackupCode()">首次生成恢复码</button></div>
  </div>
  <div class="cloud-status-card"><span class="cloud-status-dot"></span><div><b>备份状态</b><div class="muted" id="cloudBackupStatus">尚未进行云备份。完成首次备份后会显示时间。</div></div></div>
  <button class="cloud-primary-action" onclick="cloudBackupNow()">立即备份<span>加密上传当前手机考勤数据</span></button>
  <div class="cloud-secondary-actions"><button class="light" onclick="cloudRestoreNow()">从云端恢复</button><button class="light" onclick="saveCloudConfig()">保存设置</button></div>
  <div class="cloud-restore-note"><b>换手机恢复</b><br>在新手机填写相同服务器地址和旧手机的恢复码，再点击“从云端恢复”。恢复前会再次确认；恢复可能覆盖本机数据，建议先备份。</div>
  <p class="muted cloud-independent-note">云存档与 GitHub 仓库相互独立。</p>
</div>
"""
s = s[:start] + panel + s[end:]

css = """<style id="cloud-panel-168">
.cloud-panel-168{padding:18px!important}
.cloud-panel-168 .cloud-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:14px}
.cloud-panel-168 .cloud-head>b,.cloud-panel-168 .cloud-head b{font-size:21px}
.cloud-panel-168 .cloud-head p{margin:7px 0 0;line-height:1.55}
.cloud-secure-tag{flex:none;padding:5px 9px;border-radius:20px;background:#eaf5ef;color:#176b55;font-size:12px;font-weight:700}
.cloud-panel-168 .field{margin:12px 0}
.cloud-panel-168 .field label{display:block;margin-bottom:7px;color:#64736c;font-size:14px}
.cloud-panel-168 input{width:100%;min-width:0;box-sizing:border-box}
.cloud-recovery-card{margin:14px 0;padding:14px;border:1px solid #dce9e1;border-radius:14px;background:#f8fbf9}
.cloud-recovery-title{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}
.cloud-recovery-title b{font-size:17px;color:#176b55}
.cloud-recovery-title span{font-size:12px;color:#74827b}
.cloud-code-row{display:flex;gap:7px;align-items:stretch}
.cloud-code-row input{flex:1;font-size:15px}
.cloud-mini-btn{flex:none;min-width:52px;padding:8px 10px!important}
.cloud-code-hint{margin-top:9px;color:#77847d;font-size:12px;line-height:1.55}
.cloud-code-actions{margin-top:9px;display:flex;justify-content:flex-end}
.cloud-code-actions button{font-size:13px}
.cloud-status-card{display:flex;gap:10px;align-items:flex-start;margin:14px 0;padding:12px;border-radius:12px;background:#f2f6f3}
.cloud-status-dot{width:9px;height:9px;margin-top:5px;border-radius:50%;background:#9aa79f;flex:none}
.cloud-status-card b{font-size:14px}
.cloud-status-card .muted{margin-top:3px;font-size:13px;line-height:1.5}
.cloud-primary-action{width:100%;min-height:58px;border:0;border-radius:13px;background:var(--g,#176b55);color:#fff;font-size:18px;font-weight:700}
.cloud-primary-action span{display:block;margin-top:3px;font-size:11px;font-weight:400;opacity:.88}
.cloud-secondary-actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.cloud-secondary-actions button{min-height:48px;border-radius:12px;font-weight:650}
.cloud-restore-note{margin-top:15px;padding:12px 13px;border:1px solid #e8d7a7;border-radius:12px;background:#fff8e8;color:#77551a;font-size:13px;line-height:1.65}
.cloud-independent-note{margin:10px 0 0;font-size:12px}
@media(max-width:380px){.cloud-recovery-title{align-items:flex-start;flex-direction:column}.cloud-code-row{gap:5px}.cloud-mini-btn{min-width:44px;padding:7px!important;font-size:12px}}
</style>
"""
if 'id="cloud-panel-168"' not in s:
    s = s.replace("</head>", css + "</head>", 1)

# Password visibility toggle keeps the recovery code hidden by default.
toggle_fn = """function toggleCloudCodeVisibility(){const el=$('cloudBackupCode');const btn=$('cloudCodeVisibilityBtn');if(!el)return;const show=el.type==='password';el.type=show?'text':'password';if(btn)btn.textContent=show?'隐藏':'显示'}"""
if "function toggleCloudCodeVisibility()" not in s:
    marker = "function copyCloudBackupCode()"
    if marker not in s:
        raise SystemExit("1.7.68 UI patch: copyCloudBackupCode function missing")
    s = s.replace(marker, toggle_fn + "\n" + marker, 1)

# Ensure legacy saved codes and default server address remain intact; never regenerate an existing code.
load_fn = """function cloudConfigLoad(){let saved=localStorage.getItem(CLOUD_URL_KEY)||'';if(/\\.workers\\.dev$/i.test(saved)){saved='https://121.37.133.217';localStorage.setItem(CLOUD_URL_KEY,saved)}if($('cloudApiUrl'))$('cloudApiUrl').value=saved||'https://121.37.133.217';const code=localStorage.getItem(CLOUD_CODE_KEY)||'';if($('cloudBackupCode'))$('cloudBackupCode').value=code;const g=$('generateCloudBackupCodeBtn');if(g)g.style.display=code?'none':'';cloudStatusRefresh()}"""
a=s.find("function cloudConfigLoad(){")
b=s.find("\nfunction saveCloudConfig(){",a)
if a<0 or b<0: raise SystemExit("1.7.68 UI patch: cloudConfigLoad boundaries missing")
s=s[:a]+load_fn+s[b:]

# Correct UI labels and version metadata.
s=s.replace("生成备份码","首次生成恢复码").replace("备份码","恢复码")
s=s.replace("考勤助手 · 版本 1.7.67","考勤助手 · 版本 1.7.68")
s=s.replace("appVersion:'1.7.67'","appVersion:'1.7.68'")
html.write_text(s, encoding="utf-8")

g=gradle.read_text(encoding="utf-8")
if not re.search(r"versionCode\s+78",g) or not re.search(r"versionName\s+['\\\"]1\\.7\\.68['\\\"]",g):
    g=re.sub(r"versionCode\s+\d+","versionCode 78",g,count=1)
    g=re.sub(r"versionName\s+['\\\"][^'\\\"]+['\\\"]","versionName '1.7.68'",g,count=1)
if "versionCode 78" not in g or "versionName '1.7.68'" not in g:
    raise SystemExit("1.7.68 UI patch: failed to set Android version metadata")
gradle.write_text(g, encoding="utf-8")

# Fail the build if the new panel, interactions, or version markers are absent.
check=html.read_text(encoding="utf-8")
required=["cloud-panel-168","cloudRecovery","cloudBackupCode","toggleCloudCodeVisibility","立即备份","从云端恢复","保存设置","换手机恢复"]
missing=[x for x in required if x not in check]
if missing: raise SystemExit("1.7.68 UI verification failed: "+", ".join(missing))
print("Applied and verified redesigned cloud archive panel and 1.7.68 UI.")
