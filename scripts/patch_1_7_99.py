from pathlib import Path
import sys,re
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
old="""function historyCategoryMatches98(e){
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
}"""
new="""function historyCategoryMatches98(e){
 const f=String(window.historyTypeFilter88||'');
 if(!f||f==='全部事件')return true;
 const t=String(e.type||'');
 const detail=String(e.detail||'');
 const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?e.exportSnapshot:null;
 const snapshotText=snapshot?JSON.stringify(snapshot):'';
 const v=(t+' '+detail+' '+String(e.name||'')+' '+snapshotText).toLowerCase();
 if(f==='成员相关')return /人员|成员|停用|恢复|删除人员|添加人员/.test(t);
 if(f==='考勤记录'){
  // Attendance exports are logged as "导出汇总"; classify by their snapshot payload.
  if(t==='导出汇总'&&snapshot)return /考勤|attendance|人员|月份|日期/.test(v)||Array.isArray(snapshot.people);
  return /考勤|打卡|签到|签退|工时/.test(v);
 }
 if(f==='工资发放')return /工资|发放|薪资/.test(v);
 if(f==='数据修改')return /修改|编辑|调整|备注|更新/.test(v);
 if(f==='数据删除')return /删除|清除|移除/.test(t);
 if(f==='系统事件')return /系统|自动|云端|备份|恢复/.test(v);
 return true;
}"""
if old not in s: raise SystemExit('1.7.99: category matcher anchor missing')
s=s.replace(old,new,1)
# Replace search predicate so category and keyword both evaluate against full structured event data.
old2=""" const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,JSON.stringify(e.exportSnapshot||{})].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
new2=""" const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
if old2 not in s: raise SystemExit('1.7.99: search haystack anchor missing')
s=s.replace(old2,new2,1)
# Search helper must be defined by the earlier patch in the cumulative chain.
for token in ('historyCategoryMatches98','historyEventMatchesSearch88','exportSnapshot'):
 if token not in s: raise SystemExit('1.7.99: missing '+token)
gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 108');b=gt.count("versionName '1.7.98'")
if a!=1 or b!=1: raise SystemExit(f'1.7.99: wrong base ({a},{b})')
gt=gt.replace('versionCode 108','versionCode 109',1).replace("versionName '1.7.98'","versionName '1.7.99'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.99: include attendance export snapshots in attendance category and search')
