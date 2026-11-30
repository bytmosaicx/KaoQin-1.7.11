from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Keep timestamp on the first line and the complete operation/member text on the second.
# The chevron occupies its own column and spans both lines. Never ellipsize member names.
css="""<style id="history-row-two-line-readable-193">
#history .history-event-compact{
 display:grid!important;
 grid-template-columns:minmax(0,1fr) auto!important;
 grid-template-rows:auto auto!important;
 align-items:center!important;
 column-gap:10px!important;
 row-gap:3px!important;
 min-height:68px!important;
 height:auto!important;
 padding:10px 12px!important;
 box-sizing:border-box!important;
}
#history .history-event-compact-time{
 grid-column:1!important;
 grid-row:1!important;
 min-width:0!important;
 font-size:13px!important;
 line-height:1.25!important;
 white-space:normal!important;
 overflow:visible!important;
 text-overflow:clip!important;
}
#history .history-event-compact-label{
 grid-column:1!important;
 grid-row:2!important;
 min-width:0!important;
 width:auto!important;
 max-width:none!important;
 font-size:14px!important;
 line-height:1.35!important;
 white-space:normal!important;
 overflow:visible!important;
 text-overflow:clip!important;
 overflow-wrap:anywhere!important;
 word-break:break-word!important;
 display:block!important;
}
#history .history-event-compact-arrow{
 grid-column:2!important;
 grid-row:1 / span 2!important;
 align-self:center!important;
 justify-self:center!important;
 font-size:24px!important;
 line-height:1!important;
}
#history .deleted-retention-person-compact{
 white-space:normal!important;
 overflow-wrap:anywhere!important;
}
</style>"""
s=re.sub(r'<style id="history-row-two-line-readable-193">.*?</style>','',s,flags=re.S)
s=s.replace('</head>',css+'\n</head>',1)
if 'history-row-two-line-readable-193' not in s:
 raise SystemExit('1.7.93: readable two-line history CSS missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+102','versionCode 103',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.92'","versionName '1.7.93'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.93: expected 1.7.92 / versionCode 102 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.93: two-line history rows show full event and member names; whole-row click targets remain intact')
