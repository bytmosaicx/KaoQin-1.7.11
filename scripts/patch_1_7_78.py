from pathlib import Path
import re,sys
root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')
# Remove every legacy manual permanent-delete control, including controls inside JS template strings.
s,n=re.subn(r'<button class="permanent"[^>]*>.*?</button>', '', s, flags=re.S)
if n < 1: raise SystemExit('1.7.78: no legacy permanent-delete controls found')
# Remove the one-month eligibility updater and its helper functions.
s=re.sub(r"document\.querySelectorAll\('\[data-manual-delete-after\]'\)\.forEach\(btn=>\{.*?\}\);?", '', s, flags=re.S)
s=re.sub(r"function deletedManualDeleteTimestamp\(value\)\{.*?\} function deletedManualDeleteAllowed\(value\)\{.*?\}", '', s, flags=re.S)
# Remove the legacy handler, which is no longer reachable.
s=re.sub(r"function permanentlyDeletePerson\(id\)\{.*?\}(?=\s*function )", '', s, count=1, flags=re.S)
# Keep only the 90-day countdown and explanatory note.
s=s.replace('还需','')
s=s.replace('满1个月后可删','')
s=s.replace('后可删','')
if 'data-manual-delete-after' in s or '满1个月后可删' in s or 'function permanentlyDeletePerson(' in s:
    raise SystemExit('1.7.78: legacy 30-day deletion UI/handler remains')
gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+87','versionCode 88',gt,count=1)
gt,b=re.subn(r"versionName\s+['\"]1\.7\.77['\"]","versionName '1.7.78'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.78: expected 1.7.77 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print('1.7.78 removed all legacy 30-day/manual-delete controls')
