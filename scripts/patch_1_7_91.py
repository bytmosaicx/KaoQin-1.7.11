from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Observe the entire document from the head, not only body direct children.
# Remove only standalone text nodes/elements whose complete text is literal \n\n.
cleanup=r"""
(function removeStandaloneSlashN91(){
 const token='\\n\\n';
 function clean(root){
  if(!root)return;
  const doc=root.ownerDocument||document;
  const walker=doc.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  const nodes=[];let n;
  while((n=walker.nextNode()))nodes.push(n);
  for(const node of nodes){
   if((node.nodeValue||'').trim()!==token)continue;
   const parent=node.parentElement;
   if(parent && parent!==document.body && parent.childElementCount===0 &&
      (parent.textContent||'').trim()===token){parent.remove();}
   else node.remove();
  }
  if(root.nodeType===1 && root.childElementCount===0 &&
     (root.textContent||'').trim()===token && root!==document.body)root.remove();
 }
 function start(){
  clean(document.documentElement);
  const observer=new MutationObserver(records=>{
   for(const rec of records){
    for(const node of rec.addedNodes){
     if(node.nodeType===3){
      if((node.nodeValue||'').trim()===token){
       const p=node.parentElement;
       if(p && p!==document.body && p.childElementCount===0 &&
          (p.textContent||'').trim()===token)p.remove();
       else node.remove();
      }
     }else if(node.nodeType===1)clean(node);
    }
   }
  });
  observer.observe(document.documentElement,{childList:true,subtree:true});
 }
 if(document.documentElement)start();
 else document.addEventListener('DOMContentLoaded',start,{once:true});
})();
"""
s=re.sub(r'<script id="remove-stray-top-slashn-190">.*?</script>','',s,flags=re.S)
head='</head>'
if head not in s: raise SystemExit('1.7.91: head closing tag missing')
s=s.replace(head,'<script id="remove-standalone-slashn-191">'+cleanup+'</script>\n'+head,1)

# Raise history row text above the original compact baseline.
css="""<style id="history-font-increase-191">
#history .history-event-compact-time{font-size:13px!important}
#history .history-event-compact-label{font-size:14px!important}
#history .history-event-compact-arrow{font-size:24px!important}
#history .history-category-174 .history-category-head-174{font-size:15px!important}
#history .history-category-state-174{font-size:13px!important}
#history .history-search-input-wrap-188 input{font-size:15px!important}
#history .history-type-filter-188{font-size:15px!important}
#history .history-unread-jump,#history .history-clear-top{font-size:13px!important}
#history .history-category-174 .history-pager-174 span,
#history .history-category-174 .history-pager-174 button{font-size:13px!important}
</style>"""
s=re.sub(r'<style id="history-font-increase-191">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
if 'removeStandaloneSlashN91' not in s or 'history-font-increase-191' not in s:
 raise SystemExit('1.7.91: required markers missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+100','versionCode 101',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.90'","versionName '1.7.91'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.91: expected 1.7.90 / versionCode 100 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.91: document-wide standalone slash-n cleanup and larger history typography')
