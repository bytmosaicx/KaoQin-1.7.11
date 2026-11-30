from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Re-entering global history always starts from the complete, unfiltered event list.
a=s.find('function openHistory(personId=null){')
if a<0: raise SystemExit('1.7.89: openHistory entry point not found')
brace=s.find('{',a); depth=0; end=None
for i in range(brace,len(s)):
    if s[i]=='{': depth+=1
    elif s[i]=='}':
        depth-=1
        if depth==0:
            end=i+1; break
if end is None: raise SystemExit('1.7.89: malformed openHistory function')
fn=s[a:end]
if 'historySearchQuery88' not in fn:
    needle='historySelectedPerson=null;'
    if needle not in fn: raise SystemExit('1.7.89: openHistory reset point missing')
    reset="""historySelectedPerson=null;
  window.historySearchQuery88='';
  window.historyTypeFilter88='';
  window.historyFilterOpen88=false;
  if(typeof historyPages174==='object'&&historyPages174)historyPages174.events=1;
  if(typeof historyFold174==='object'&&historyFold174)historyFold174.events=false;
"""
    fn=fn.replace(needle,reset,1)
    s=s[:a]+fn+s[end:]

# Slightly enlarge the compact history typography by exactly one CSS pixel.
css="""<style id="history-font-plus-one-189">
#history .history-event-compact-time{font-size:9px!important}
#history .history-event-compact-label{font-size:10px!important}
#history .history-event-compact-arrow{font-size:20px!important}
#history .history-category-174 .history-category-head-174{font-size:13px!important}
#history .history-search-input-wrap-188 input{font-size:13px!important}
#history .history-type-filter-188{font-size:13px!important}
#history .history-unread-jump,#history .history-clear-top{font-size:11px!important}
#history .history-category-174 .history-pager-174 span,
#history .history-category-174 .history-pager-174 button{font-size:11px!important}
</style>"""
s=re.sub(r'<style id="history-font-plus-one-189">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
for token in ('historySearchQuery88=\'\'','historyTypeFilter88=\'\'','historyFilterOpen88=false','history-font-plus-one-189'):
 if token not in s: raise SystemExit('1.7.89: required reset/font marker missing: '+token)

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+98','versionCode 99',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.88'","versionName '1.7.89'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.89: expected 1.7.88 / versionCode 98 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.89: reset history search/filter/fold/page on entry and enlarge history fonts one step')
