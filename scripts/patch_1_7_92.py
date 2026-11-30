from pathlib import Path
import re,sys

root=Path(sys.argv[1]); h=root/'app/src/main/assets/index.html'; g=root/'app/build.gradle'
s=h.read_text(encoding='utf-8')

# Root cause: earlier patch scripts inserted the two literal characters backslash+n
# between adjacent HTML style tags. The browser rendered those head text nodes above the app.
pattern=r'(?<=>)\\n(?=<)'
s,n=re.subn(pattern,'',s)
if n<2:
 raise SystemExit(f'1.7.92: expected at least two escaped tag separators, removed {n}')

# Remove the ineffective runtime cleanup from 1.7.91; the stray text is fixed at build time.
s=re.sub(r'<script id="remove-standalone-slashn-191">.*?</script>','',s,flags=re.S)

# Keep the enlarged history typography from 1.7.91 in place.
if 'history-font-increase-191' not in s:
 raise SystemExit('1.7.92: enlarged history typography missing')

gt=g.read_text(encoding='utf-8')
gt,a=re.subn(r'versionCode\s+101','versionCode 102',gt,count=1)
gt,b=re.subn(r"versionName\s+'1\.7\.91'","versionName '1.7.92'",gt,count=1)
if a!=1 or b!=1: raise SystemExit('1.7.92: expected 1.7.91 / versionCode 101 base')
h.write_text(s,encoding='utf-8');g.write_text(gt,encoding='utf-8')
print(f'1.7.92: removed {n} literal escaped newlines between HTML tags; retained 13/14px history typography')
