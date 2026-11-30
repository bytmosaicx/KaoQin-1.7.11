from pathlib import Path
import re,sys

root=Path(sys.argv[1])
h=root/'app/src/main/assets/index.html'
g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

old="function isGlobalEventInteractive71(e){return e.type==='工资发放'||(e.type==='导出汇总'&&!!e.exportSnapshot)}"
new="""function isGlobalEventInteractive71(e){
 return e.type==='添加人员'||e.type==='工资发放'||e.type==='导出考勤'||e.type==='导出工资'||(e.type==='导出汇总'&&!!e.exportSnapshot);
}"""
if old not in s:
    raise SystemExit('1.7.82: cannot locate event interaction classifier')
s=s.replace(old,new,1)

a=s.find('function renderGlobalEventHistory(){')
b=s.find('\nfunction showHistoryPaymentDetail',a)
if a<0 or b<0:
    raise SystemExit('1.7.82: cannot isolate global history renderer')
renderer=s[a:b]
start=renderer.find('  function renderRows(items){')
if start<0:
    raise SystemExit('1.7.82: renderRows function not found')
brace=renderer.find('{',start)
depth=0
end=None
for i in range(brace,len(renderer)):
    if renderer[i]=='{': depth+=1
    elif renderer[i]=='}':
        depth-=1
        if depth==0:
            end=i+1
            break
if end is None:
    raise SystemExit('1.7.82: malformed renderRows function')

rows="""  function renderRows(items){
    return items.map(e=>{
      const when=formatServerBeijingTime72(e.date||e.paymentDate||'');
      const p=e.personId?people.find(x=>x.id===e.personId):null;
      const interactive=isGlobalEventInteractive71(e);
      const isUnread=interactive&&!read[e.id];
      let label=e.type;
      if(e.type==='添加人员') label='添加了成员';
      else if(e.type==='删除人员'||e.type==='永久删除人员') label='删除了成员';
      else if(e.type==='恢复人员'||e.type==='恢复删除人员') label='恢复了成员';
      else if(e.type==='停用人员') label='停用了成员';
      else if(e.type==='工资发放') label='发放工资';
      else if(e.type==='导出汇总'){
        const snap=e.exportSnapshot||{};
        const meta=[snap.type,snap.kind,snap.category,snap.title,snap.name,e.detail].filter(Boolean).join(' ');
        label=/工资|薪资|payroll/i.test(meta)?'导出工资':'导出考勤';
      } else if(e.type==='导出考勤') label='导出考勤';
      else if(e.type==='导出工资') label='导出工资';
      const who=(e.name||p&&p.name||'');
      let extra='';
      if(e.type==='工资发放') extra=[who,money(e.amount),e.method||''].filter(Boolean).join(' · ');
      else if(e.type==='导出汇总'||e.type==='导出考勤'||e.type==='导出工资') extra=e.detail||'';
      else extra=who;
      const content=label+(extra?'（'+extra+'）':'');
      const action=e.type==='工资发放'
        ?'showGlobalPaymentDetail72(\\''+esc(e.id)+'\\')'
        :(e.type==='导出汇总'||e.type==='导出考勤'||e.type==='导出工资')
          ?'markGlobalEventRead71(\\''+esc(e.id)+'\\');renderGlobalEventHistory();openExportHistoryDetail(\\''+esc(e.id)+'\\')'
          :'markGlobalEventRead71(\\''+esc(e.id)+'\\');renderGlobalEventHistory();alert(\\'添加成员详情\\\\n\\\\n成员：'+esc(who)+'\\\\n添加时间：'+esc(when)+'\\')';
      return '<div class="history-event history-event-compact '+(interactive?'history-event-interactive':'history-event-static')+'" '+(interactive?'onclick="'+action+'" role="button" tabindex="0"':'')+'><span class="history-event-compact-time">'+esc(when)+'</span><span class="history-event-compact-label">'+esc(content)+(isUnread?'<i class="history-unread-tag">未读</i>':'')+'</span>'+(interactive?'<span class="history-event-compact-arrow">›</span>':'')+'</div>';
    }).join('');
  }"""
renderer=renderer.slice(0,start)+rows+renderer.slice(end)
s=s.slice(0,a)+renderer+s.slice(b)

css = """<style id="history-compact-color-182">
#history .history-category-174 .history-event-list{gap:7px}
#history .history-event-compact{display:grid;grid-template-columns:minmax(142px,43%) minmax(0,1fr) auto;align-items:center;gap:8px;min-height:48px;padding:9px 10px;border:1px solid #e3e8e4;border-radius:14px;background:#fff;box-sizing:border-box}
#history .history-event-compact-time{font-size:12px;color:#89918c;white-space:nowrap;font-variant-numeric:tabular-nums}
#history .history-event-compact-label{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px;color:#858d88}
#history .history-event-compact.history-event-interactive{cursor:pointer}
#history .history-event-compact.history-event-interactive .history-event-compact-time,
#history .history-event-compact.history-event-interactive .history-event-compact-label{color:#16845f;font-weight:700}
#history .history-event-compact.history-event-static .history-event-compact-time,
#history .history-event-compact.history-event-static .history-event-compact-label{color:#89918c}
#history .history-event-compact-arrow{color:#16845f;font-size:23px;font-weight:700;line-height:1}
#history .history-event-compact .history-unread-tag{margin-left:5px;font-size:9px;font-style:normal}
@media(max-width:380px){#history .history-event-compact{grid-template-columns:minmax(130px,42%) minmax(0,1fr) auto;gap:6px;padding:8px}#history .history-event-compact-time{font-size:11px}#history .history-event-compact-label{font-size:12px}}
</style>"""
s=s.replace('</head>',css+'\\n</head>',1)

if 'history-compact-color-182' not in s or "e.type==='添加人员'" not in s or "e.type==='导出考勤'" not in s or "e.type==='导出工资'" not in s:
    raise SystemExit('1.7.82: compact history or interaction rules missing')
for token in ('data-manual-delete-after','满1个月后可删','删除满30天可手动永久删除'):
    if token in s: raise SystemExit('1.7.82: obsolete 30-day control reappeared: '+token)

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+91','versionCode 92',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.81'","versionName '1.7.82'",gt,count=1)
if a!=1 or b!=1:
    raise SystemExit('1.7.82: expected 1.7.81 / versionCode 91 base')
h.write_text(s,encoding='utf-8')
g.write_text(gt,encoding='utf-8')
print('1.7.82 compact history rows and event interactions applied')
