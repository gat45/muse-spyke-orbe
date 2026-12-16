import json,subprocess
from pathlib import Path
for name in ['wiki','test']:
 subprocess.run(['gcc','-Wall','-Werror','-fsanitize=undefined',name+'.c','-l:libcjson.so.1','-o',name],check=True)
subprocess.run(['./wiki'],check=True)
for t,ok in [('a\0b',False),('a\nb',False),('a\x1b',False),('😀'*64,True),('abc',True)]:
 assert (subprocess.run(['./test'],input=json.dumps(dict(query=dict(search=[dict(title=t,pageid=42)]))).encode(),capture_output=True).returncode==0)==ok
for b in [b'{"query":{"pages":{"13031274":{"pageid":13031274,"extract":"ESP32"}}}}',b'{"pages":{}}',b'x'*4097]:
 assert subprocess.run(['./test'],input=b,capture_output=True).returncode==1
print('additional cases OK')
subprocess.run(['./test'],input=b'{"query":{"pages":{"13031273":{"pageid":13031273,"extract":"ESP32"}}}}',check=True)
print('extrait synthétique OK')
