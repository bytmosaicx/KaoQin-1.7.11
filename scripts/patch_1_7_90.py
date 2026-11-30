from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Remove only a stray literal "\n\n" text node at the very start of the page.
# Do not touch legitimate newlines in alert/dialog strings.
cleanup=r"""
(function removeStrayTopSlashN90(){
 function clean(){
  const body=document.body;if(!body)return;
  for(const node of Array.from(body.childNodes)){
   if(node.nodeType===3 && /^\\s*\\\\n\\\\n\\s*$/.test(node.nodeValue||'')){node.remove();continue;}
   if(node.nodeType===1 && node!==body.firstElementChild && (node.textContent||'').trim()==='\\\\n\\\\n' && !node.children.length){node.remove()}
  }
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',clean,{once:true});
 else clean();
})();
"""
if 'removeStrayTopSlashN90' not in s:
 pos=s.lower().find('</body>')
 if pos<0: raise SystemExit('1.7.90: body closing tag not found')
 s=s[:pos]+'<script id="remove-stray-top-slashn-190">'+cleanup+'</script>\n'+s[pos:]

css="""<style id="history-font-visible-increase-190">
#history .history-event-compact-time{font-size:11px!important}
#history .history-event-compact-label{font-size:12px!important}
#history .history-event-compact-arrow{font-size:21px!important}
#history .history-category-174 .history-category-head-174{font-size:14px!important}
#history .history-search-input-wrap-188 input{font-size:14px!important}
#history .history-type-filter-188{font-size:14px!important}
#history .history-unread-jump,#history .history-clear-top{font-size:12px!important}
#history .history-category-174 .history-pager-174 span,
#history .history-category-174 .history-pager-174 button{font-size:12px!important}
</style>"""
s=re.sub(r'<style id="history-font-visible-increase-190">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
if 'removeStrayTopSlashN90' not in s or 'history-font-visible-increase-190' not in s:
 raise SystemExit('1.7.90: cleanup/font markers missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+99','versionCode 100',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.89'","versionName '1.7.90'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.90: expected 1.7.89 / versionCode 99 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.90: remove stray top slash-n text and visibly enlarge history typography')
