from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
# Remove every legacy manual-delete button from both HTML and JS template literals.
s,n=re.subn(r'<button class="permanent"[^>]*>.*?</button>', '', s, flags=re.S)
if n < 1: raise SystemExit('1.7.78: no legacy permanent-delete controls found')
# Remove all one-month/manual-delete logic by cutting complete function declarations.
for name in ('deletedManualDeleteTimestamp','deletedManualDeleteAllowed','permanentlyDeletePerson'):
    while True:
        m=re.search(r'function '+name+r'\([^)]*\)\{',s)
        if not m: break
        nxt=re.search(r'\n?function [A-Za-z_$][\w$]*\(',s[m.end():])
        end=m.end()+nxt.start() if nxt else len(s)
        s=s[:m.start()]+s[end:]
# Remove timer updater that enabled the old button.
s=re.sub(r"document\.querySelectorAll\('\[data-manual-delete-after\]'\)\.forEach\(btn=>\{.*?\}\);?", '', s, flags=re.S)
s=s.replace('满1个月后可删','').replace('还需','').replace('后可删','')
if 'data-manual-delete-after' in s or '满1个月后可删' in s or 'class="permanent"' in s:
    raise SystemExit('1.7.78: legacy manual-delete UI remains')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+87','versionCode 88',gt,count=1)
gt,b=re.subn(r"versionName\s+['\"]1\.7\.77['\"]","versionName '1.7.78'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.78: expected 1.7.77 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.78 removed all legacy 30-day/manual-delete controls')
