from pathlib import Path
import sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

old="""function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');historyPages174.events=1;renderGlobalEventHistory();
 const input=document.getElementById('historyEventSearch88');
 if(input){input.focus();input.setSelectionRange(input.value.length,input.value.length)}
}"""
new="""function setHistorySearch88(value){
 window.historySearchQuery88=String(value||'');
 if(window.historySearchComposing100)return;
 historyPages174.events=1;
 const active=document.getElementById('historyEventSearch88');
 const start=active&&typeof active.selectionStart==='number'?active.selectionStart:String(value||'').length;
 const end=active&&typeof active.selectionEnd==='number'?active.selectionEnd:String(value||'').length;
 renderGlobalEventHistory();
 const input=document.getElementById('historyEventSearch88');
 if(input){input.focus({preventScroll:true});try{input.setSelectionRange(start,end)}catch(e){}}
}
function historySearchCompositionStart100(){window.historySearchComposing100=true}
function historySearchCompositionEnd100(input){
 window.historySearchComposing100=false;
 window.historySearchQuery88=String(input&&input.value||'');
 historyPages174.events=1;
 renderGlobalEventHistory();
 const next=document.getElementById('historyEventSearch88');
 if(next){next.focus({preventScroll:true});try{next.setSelectionRange(next.value.length,next.value.length)}catch(e){}}
}"""
if old not in s: raise SystemExit('1.7.100: setHistorySearch88 source anchor mismatch')
s=s.replace(old,new,1)

# Preserve the input through Android IME composition and explicitly commit on compositionend.
oldmark='oninput="setHistorySearch88(this.value)"'
newmark='oncompositionstart="historySearchCompositionStart100()" oncompositionend="historySearchCompositionEnd100(this)" oninput="setHistorySearch88(this.value)"'
if oldmark not in s: raise SystemExit('1.7.100: search input handler anchor missing')
s=s.replace(oldmark,newmark,1)

# Search across normalized structured event fields; keep category filter as an independent AND condition.
oldhay=""" const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,JSON.stringify(e.exportSnapshot||{})].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
newhay=""" const snapshot=e.exportSnapshot&&typeof e.exportSnapshot==='object'?JSON.stringify(e.exportSnapshot):'';
 const hay=[e.type,e.name,p&&p.name,e.date,e.paymentDate,e.detail,e.note,e.amount,e.method,snapshot].filter(x=>x!==undefined&&x!==null).join(' ').toLocaleLowerCase();
 return hay.includes(q);"""
if oldhay in s:s=s.replace(oldhay,newhay,1)
elif 'const snapshot=e.exportSnapshot&&typeof e.exportSnapshot' not in s:
 raise SystemExit('1.7.100: search haystack anchor mismatch')

for token in ('historySearchCompositionStart100','historySearchCompositionEnd100','oncompositionend='):
 if token not in s: raise SystemExit('1.7.100: missing IME search marker '+token)

gt=g.read_text(encoding='utf-8')
a=gt.count('versionCode 109');b=gt.count("versionName '1.7.99'")
if a!=1 or b!=1: raise SystemExit(f'1.7.100: expected 1.7.99/versionCode 109 base ({a},{b})')
gt=gt.replace('versionCode 109','versionCode 110',1).replace("versionName '1.7.99'","versionName '1.7.100'",1)
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.100: preserve search input/caret, handle Android IME composition, and search structured event data')
