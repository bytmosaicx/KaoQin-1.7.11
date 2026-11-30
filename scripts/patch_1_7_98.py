from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Upgrade the existing history filter helper to a Chinese category dropdown.
old="""function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const type=String(window.historyTypeFilter88||'');
 if(type&&e.type!==type)return false;"""
new="""function historyCategoryMatches98(e){
 const f=String(window.historyTypeFilter88||'');
 if(!f||f==='全部事件')return true;
 const t=String(e.type||'');
 const detail=String(e.detail||'');
 const v=(t+' '+detail).toLowerCase();
 if(f==='成员相关')return /人员|成员|停用|恢复|删除人员|添加人员/.test(t);
 if(f==='考勤记录')return /考勤|打卡|签到|签退|工时/.test(v);
 if(f==='工资发放')return /工资|发放|薪资/.test(v);
 if(f==='数据修改')return /修改|编辑|调整|备注|更新/.test(v);
 if(f==='数据删除')return /删除|清除|移除/.test(t);
 if(f==='系统事件')return /系统|自动|云端|备份|恢复/.test(v);
 return true;
}
function historyEventMatchesSearch88(e){
 const q=String(window.historySearchQuery88||'').trim().toLocaleLowerCase();
 const type=String(window.historyTypeFilter88||'');
 if(!historyCategoryMatches98(e))return false;"""
if old not in s: raise SystemExit('1.7.98: event filter predicate anchor missing')
s=s.replace(old,new,1)

start=s.find('function historySearchMarkup88(){')
end=s.find('\nfunction setHistorySearch88',start)
if start<0 or end<0: raise SystemExit('1.7.98: search markup function bounds missing')
markup="""function historySearchMarkup88(){
 const q=esc(window.historySearchQuery88||'');
 const selected=String(window.historyTypeFilter88||'全部事件');
 const opts=['全部事件','成员相关','考勤记录','工资发放','数据修改','数据删除','系统事件'];
 const menu=window.historyFilterOpen88?'<div class="history-filter-menu-198" id="historyFilterMenu198">'+opts.map(x=>'<button type="button" class="history-filter-option-198 '+(selected===x?'active':'')+'" onclick="event.stopPropagation();setHistoryTypeFilter88(\\''+x+'\\')">'+x+(selected===x?'<span>✓</span>':'')+'</button>').join('')+'</div>':'';
 return '<div class="history-search-wrap-188"><div class="history-search-input-wrap-188"><span class="history-search-icon-188">⌕</span><input id="historyEventSearch88" type="search" value="'+q+'" placeholder="搜索：成员 / 操作类型 / 关键词" oninput="setHistorySearch88(this.value)"></div><div class="history-filter-anchor-198"><button type="button" class="history-search-filter-188" onclick="event.stopPropagation();toggleHistoryTypeFilter88()">筛选⌄</button>'+menu+'</div></div>';
}"""
s=s[:start]+markup+s[end:]

# Store human-readable category; clicking outside the menu closes it without changing the selection.
oldtoggle="function toggleHistoryTypeFilter88(){window.historyFilterOpen88=!window.historyFilterOpen88;renderGlobalEventHistory()}"
newtoggle="""function toggleHistoryTypeFilter88(){window.historyFilterOpen88=!window.historyFilterOpen88;renderGlobalEventHistory()}
function closeHistoryFilterOutside98(ev){if(!window.historyFilterOpen88)return;if(ev&&ev.target&&ev.target.closest&&ev.target.closest('.history-filter-anchor-198'))return;window.historyFilterOpen88=false;const m=document.getElementById('historyFilterMenu198');if(m)m.remove()}
if(!window.historyFilterOutsideBound98){document.addEventListener('click',closeHistoryFilterOutside98,true);window.historyFilterOutsideBound98=true}"""
if oldtoggle not in s: raise SystemExit('1.7.98: filter toggle function anchor missing')
s=s.replace(oldtoggle,newtoggle,1)
oldset="function setHistoryTypeFilter88(value){window.historyTypeFilter88=String(value||'');historyPages174.events=1;renderGlobalEventHistory()}"
newset="function setHistoryTypeFilter88(value){window.historyTypeFilter88=String(value||'全部事件');window.historyFilterOpen88=false;historyPages174.events=1;renderGlobalEventHistory()}"
if oldset not in s: raise SystemExit('1.7.98: filter selection function anchor missing')
s=s.replace(oldset,newset,1)

css="""<style id="history-chinese-filter-198">
#history .history-search-wrap-188{position:relative;overflow:visible!important}
#history .history-filter-anchor-198{position:relative;flex:0 0 auto;z-index:40}
#history .history-search-filter-188{min-width:76px!important;padding:0 13px!important;height:44px!important;font-size:13px!important;font-weight:700!important;white-space:nowrap}
#history .history-filter-menu-198{position:absolute;right:0;top:calc(100% + 8px);width:176px;max-width:calc(100vw - 48px);padding:8px;background:#fff;border:1px solid #e4ece7;border-radius:18px;box-shadow:0 10px 30px rgba(20,55,40,.16);z-index:9999}
#history .history-filter-option-198{display:flex;align-items:center;justify-content:space-between;width:100%;min-height:42px;padding:0 12px;border:0;border-radius:12px;background:transparent;color:#333;font-size:13px;text-align:left}
#history .history-filter-option-198.active{background:#eaf5ef;color:#176b55;font-weight:700}
#history .history-filter-option-198 span{color:#16845f;font-weight:800}
</style>"""
s=re.sub(r'<style id="history-chinese-filter-198">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)

for token in ('historyCategoryMatches98','history-filter-menu-198','closeHistoryFilterOutside98','筛选⌄'):
 if token not in s: raise SystemExit('1.7.98: missing verification marker '+token)

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 107'); b=gt.count("versionName '1.7.97'")
if a!=1 or b!=1: raise SystemExit(f'1.7.98: expected 1.7.97/versionCode 107 base ({a},{b})')
gt=gt.replace('versionCode 107','versionCode 108',1).replace("versionName '1.7.97'","versionName '1.7.98'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.98: Chinese category filter dropdown with outside-click dismissal applied')
