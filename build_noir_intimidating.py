import io,json,os,shutil,sys
import numpy as np
from PIL import Image
sys.path.insert(0,'.')
from rbx import fetch
from rbx.mesh import parse_mesh

SRC='assets/avatars_classic/noir'; DST='assets/avatars_classic/noir_intimidating'
if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC,DST)
mesh_id=126002791035173; tex_id=125681198926693
m=parse_mesh(fetch.fetch(mesh_id))
V=np.array(m['verts'],dtype=np.float64); F=np.array(m['faces'],dtype=np.int64)
print('mesh verts',len(V),'faces',len(F),'min',V.min(0),'max',V.max(0),'version',m.get('version'))
# scale to classic head bounds 1.19784 x 1.20242 x 1.19784 centered origin
target=np.array([1.19784,1.20242,1.19784]); size=V.max(0)-V.min(0); center=(V.max(0)+V.min(0))/2
V=(V-center)*(target/size)
print('scaled min',V.min(0),'max',V.max(0))
# smooth area-weighted normals
N=np.zeros_like(V)
tri=V[F]; fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
for i in range(3): np.add.at(N,F[:,i],fn)
ln=np.linalg.norm(N,axis=1); ln[ln==0]=1; N=N/ln[:,None]
av=json.load(open(os.path.join(DST,'avatar.json')))
h=av['parts']['Head']
h['verts']=np.round(V,5).tolist(); h['normals']=np.round(N,4).tolist()
h['uvs']=np.round(np.array(m['uvs']),5).tolist(); h['faces']=[list(map(int,f)) for f in m['faces']]
h['texture']='head_intimidating.png'
av['name']='noir_intimidating'
json.dump(av,open(os.path.join(DST,'avatar.json'),'w'))
# texture opaque over skin
tex=Image.open(io.BytesIO(fetch.fetch(tex_id))).convert('RGBA')
print('texture',tex.size,'alpha min/max',tex.getchannel('A').getextrema())
arr=np.array(tex).astype(np.float64)
skin=np.array([232,185,149],dtype=np.float64)
a=arr[:,:,3:4]/255.0
out=(arr[:,:,:3]*a+skin*(1-a)).astype(np.uint8)
Image.fromarray(out).convert('RGBA').save(os.path.join(DST,'head_intimidating.png'))
# spec
spec=json.load(open('avatars_classic/noir.json')); spec['name']='noir_intimidating'; spec['role']='Noir test Intimidating Face dynamic head bundle 2924073754063'
json.dump(spec,open('avatars_classic/noir_intimidating.json','w'),indent=2)
print('built',DST)
