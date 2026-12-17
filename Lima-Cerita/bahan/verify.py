from PIL import Image
import subprocess as sp, pathlib,io
out=Image.new('RGB',(1000,356))
files=sorted(pathlib.Path('..').glob('*.mp4'))
assert len(files)==5
for i,p in enumerate(files):
 print(p,flush=True)
 sp.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,duration','-of','csv',str(p)],check=True)
 out.paste(Image.open(io.BytesIO(sp.check_output(['ffmpeg','-v','error','-ss',str(12+i*10),'-i',str(p),'-frames:v','1','-s','200x356','-f','image2pipe','-vcodec','png','-']))),(200*i,0))
 sp.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:v','-c:v','copy','-map','0:a','-f','null','-'],check=True)
out.save('../preview.jpg',quality=92)
