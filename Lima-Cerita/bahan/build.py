import json,subprocess as sp,textwrap
from pathlib import Path
def stamp(t):
 c=round(t*100)
 return f'0:{c//6000:02}:{c//100%60:02}.{c%100:02}'
def build(n,title,lines):
 p=Path('../../bounce/clips')/n
 d=json.loads((p/'timings.json').read_bytes())
 a="""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Arial,59,&H00FFFFFF,&H000000FF,&H201F100E,&H201F100E,-1,0,0,0,100,100,0,0,3,10,0,2,30,30,330,1
Style: Title,Arial,43,&H005EEEFF,&H000000FF,&H001A1010,&H001A1010,-1,0,0,0,100,100,2,0,3,8,0,8,20,20,140,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
 a+='Dialogue: 0,0:00:00.00,0:00:03.00,Title,,0,0,0,,{\\fad(100,300)}'+title.replace('-',' ').upper()+'\n'
 start=0
 for l in lines.split('|'):
  i,s=l.split(' ',1)
  end=d['times'][int(i)][0] if i!='x' else d['duration']
  t=r'\N'.join(textwrap.wrap(s,29))
  a+=f'Dialogue: 0,{stamp(start)},{stamp(end)},Sub,,0,0,0,,{t}\n'
  start=end
 Path(title+'.ass').write_text(a,encoding='utf8')
 cmd=['ffmpeg','-y','-loglevel','error','-i',str(p/'out.mp4'),'-vf','ass='+title+'.ass','-c:a','copy','-movflags','+faststart']
 for codec in [['libx264','-preset','veryfast','-crf','19']]:
  if not sp.call(cmd+['-c:v']+codec+['../'+title+'.mp4']):break
 else:raise RuntimeError(n)
 print(title,flush=True)
