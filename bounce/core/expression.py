"""Compile per-segment material layers for avatar UV layouts. Originals are read-only."""
from pathlib import Path
from PIL import Image, ImageDraw
import json, os

ROOT = Path(__file__).resolve().parents[2]/"assets"
ALIASES = dict(confused="sus", suspicious="sus", annoyed="angry", disgusted="pain",
    embarrassed="blushing", relieved="happy", determined="smug", nervous="worried",
    disappointed="sad", surprised="shock", unimpressed="blank", thinking="sus",
    side_eye="sus", deadpan="blank", forced_smile="grin", holding_tears="teary")
MODES = {"texture_only","character_heads","global_heads","hybrid"}

# Each classic expression uses independent brow, gaze, lids, mouth and cheek cues.
# brow slope, left elevation, right elevation, eye height, gaze, smile, mouth angle, detail
CUES={
 "confused":(-20,42,-9,48,0,-18,-28,""),
 "suspicious":(35,0,14,24,-1,0,12,""),
 "annoyed":(32,0,0,19,0,-18,0,""),
 "disgusted":(38,28,-15,38,1,-50,35,""),
 "embarrassed":(-19,0,0,34,1,16,-8,"blush"),
 "relieved":(-12,24,24,0,0,49,0,""),
 "determined":(43,4,4,55,0,12,-12,""),
 "nervous":(-36,8,8,49,-1,-12,17,"sweat"),
 "disappointed":(-23,14,14,18,0,-38,0,""),
 "surprised":(0,35,35,62,0,0,0,"O"),
 "unimpressed":(0,22,0,15,0,-6,6,""),
 "thinking":(-12,38,-5,43,1,0,-20,""),
 "side_eye":(0,0,0,35,-1,0,0,""),
 "deadpan":(0,0,0,24,0,0,0,""),
 "forced_smile":(-26,10,10,40,0,45,12,"sweat"),
 "holding_tears":(-35,20,20,57,0,-31,0,"tears")}

def classic_cues(draw,raw,dx,dy,micro=0):
    slope,lh,rh,height,glance,curve,skew,detail=CUES[raw]
    black="#211827"
    draw.rectangle((0,0,999,999),(0,0,0,0))
    for sign,x,lift in [(-1,335,lh),(1,665,rh)]:
        y=220-lift-6*micro
        draw.line((x-87,y+sign*slope,x+87,y-sign*slope),black,21)
        if height:
            px=x+33*(dx or glance)
            py=347-28*dy
            draw.ellipse((px-35,py-height,px+35,py+height),black)
            if height>=40:
                draw.ellipse((px-19,py-height+9,px-3,py-height+25),"white")
        else:
            draw.arc((x-74,298,x+74,378),4,176,black,18)
        if detail=="blush":
            draw.ellipse((x-106,438,x+70,490),"#ec8876")
        if detail=="tears":
            draw.ellipse((x-48,392,x+53,423),"#75cfff")
    if detail=="sweat":
        draw.ellipse((764,355,815,443),"#67ceff")
    if detail=="O":
        draw.ellipse((446,580,554,735),black)
    else:
        draw.line([(500+v,652+int(curve*(1-(v/139)**2)+skew*v/139)) for v in range(-139,140)],black,20)

def compose(src, layout, face, lid, mouth, gaze, vertical=0, raw=None, micro=0, pupil=1., jaw=1., smile=1.):
    # Coordinates in 1/1000 UV units. Polly shares one eye island between both sides.
    im = Image.open(src).convert("RGBA").resize((1000,1000))
    draw = ImageDraw.Draw(im)
    ink = "#311d2a"
    skin = im.getpixel((20,900)) if layout=="noir" else im.getpixel((955,940))
    clear = (0,0,0,0)
    sad = face in ("cry","sad","sob","worried","terror","angry","furious","teary","pain")
    if layout=="noir":
        cx,cy = 500,830
        if not mouth:
            cy -= 3*micro
        if face!="neutral":
            draw.rectangle((40,415,960,508),skin)
            slope = 43 if face in ("angry","furious","evil") else -38 if sad else 0
            for i,x in enumerate((265,735)):
                s = slope*(1-2*i)
                y = 440 if face in ("shock","joy","terror","scream") else 466
                if face=="sus" and not i:
                    y -= 39
                y -= 5*micro
                draw.line((x-136,y-s/2,x+136,y+s/2),ink,13)
            if face in ("blushing","love","teary","cry","sob"):
                for x in (212,788):
                    draw.ellipse((x-53,686,x+53,719),"#ec9088" if not sad else "#8ad5fd")
        if raw in CUES:
            slope,lh,rh,_,glance,curve,skew,detail=CUES[raw]
            gaze=gaze or glance
            draw.rectangle((40,364,960,508),skin)
            for sign,x,dy in ((-1,265,lh),(1,735,rh)):
                dy += 5*micro
                draw.line((x-130,452-dy+sign*slope,x+130,452-dy-sign*slope),ink,14)
        if pupil!=1 and not lid:
            for x in (235,765):
                patch=im.crop((x-200,517,x+200,666))
                draw.rectangle((x-200,517,x+200,666),skin)
                im.paste(patch.resize((round(400*pupil),round(149*pupil))),
                         (x-round(200*pupil),592-round(74*pupil)))
        if (gaze or vertical) and not lid:
            # Move each complete eye island horizontally within its skin margin.
            for x in (235,765):
                patch = im.crop((x-219,512,x+219,666))
                draw.rectangle((x-222,512,x+222,666),skin)
                im.paste(patch,(round(x-219+gaze*13),round(512-vertical*18)))
        if lid:
            for side,x in (("left",235),("right",765)):
                if lid in ("both",side):
                    draw.rectangle((0 if x<500 else 500,510,500 if x<500 else 999,682),skin)
                    draw.arc((x-155,515,x+155,620),8,172,ink,16)
        if face!="neutral" or mouth:
            draw.rectangle((335,736,665,920),skin)
            if not mouth:
                if raw in CUES and detail!="O":
                    draw.line([(500+v,cy+int(curve*.65*(1-(v/89)**2)+skew*v/100)) for v in range(-89,90)],ink,12)
                elif face in ("shock","terror","scream","talk","joy"):
                    mouth = "O" if face!="joy" else "A"
                elif face in ("sus","blank"):
                    draw.line((435,cy+7,572,cy-9),ink,12)
                else:
                    draw.arc((393,cy-30*smile,607,cy+39*smile),190 if sad else 10,350 if sad else 170,ink,13)
    elif layout=="polly":
        # Princess eyes and mouth are separate mesh islands. Shape keys drive them.
        return im
    else:
        cx,cy = 500,708
        if raw in CUES:
            classic_cues(draw,raw,gaze,vertical,micro)
        elif gaze or vertical:
            band=im.crop((0,248,1000,485))
            draw.rectangle((0,248,999,485),clear)
            im.paste(band,(round(gaze*21),round(248-vertical*19)))
        if lid:
            for side,x in (("left",345),("right",655)):
                if lid in ("both",side):
                    draw.rectangle((0 if x<500 else 500,200,500 if x<500 else 999,503),clear)
                    draw.arc((x-95,248,x+95,370),8,172,ink,19)
        if mouth:
            draw.rectangle((30,520,970,984),clear)
    if mouth:
        rx,ry = {"A":(85,68),"E":(80,32),"O":(50,60),"U":(32,37),"F":(70,17),
                 "V":(70,17),"REST":(57,7),"M":(57,7),"B":(57,7),"P":(57,7)}[mouth]
        if ry>12:
            ry=round(ry*jaw)
        draw.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),"#4b172b",ink,6)
        if ry>12:
            draw.rounded_rectangle((cx-rx*.72,cy-ry*.74,cx+rx*.72,cy-ry*.15),6,"#fff7ef")
    return im.resize((512,512),Image.Resampling.LANCZOS)

def compile_layers(data,out):
    perf = data.get("performance",{})
    cache = {}
    for name, avatar in data["actors"].items():
        root = ROOT/"avatars_classic"/avatar
        if not (root/"avatar.json").exists() or os.environ.get("PAINTED"):
            continue
        meta = json.loads((root/"avatar.json").read_text(encoding="utf8"))
        layout = avatar if meta.get("dynamic_head") else "classic"
        mode = perf.get("modes",{}).get(name,"hybrid")
        if mode not in MODES:
            raise ValueError("Invalid expression mode: "+mode)
        original = root/meta["parts"]["Head"]["texture"]
        for fr in data["frames"]:
            st = fr["actors"].get(name)
            if not st:
                continue
            raw = st.get("face") or "neutral"
            face = ALIASES.get(raw,raw)
            lid = st.get("lid") or ("both" if st.get("blink") or face=="blink" else None)
            half=st.get("half_lid") if not lid else None
            mouth = st.get("mouth")
            if perf.get("v6") and mouth == "REST":
                mouth = None
            gaze = 0
            if perf.get("expressive") and st.get("gaze") and layout=="noir":
                gaze = max(-1,min(1,round(st["gaze"][0]/25)))
            if raw in CUES or perf.get("v6") and raw in ALIASES:
                st["expression"]=raw
            if st.get("gaze") and perf.get("expressive"):
                gaze=max(-1,min(1,round(st["gaze"][0]/25)))
            gaze,vertical=st.get("eyes",(gaze,0))
            if face=="blink":
                st["lid"] = "both"
                face="neutral"
            if face=="sleep" and layout=="noir":
                lid="both"
            st["face"] = face
            if face=="neutral" and not (lid or half or mouth or gaze or vertical):
                continue
            local = root/(meta.get("face_variants") or {}).get(face,"faces_dynamic/"+face+".png")
            own = root/"heads_dynamic"/face/"head.json"
            mesh = ROOT/"generated/heads_dynamic"/face/"head.json"
            flat = ROOT/"generated/faces"/(face+".png")
            if not any(p.exists() for p in (local,own,mesh,flat)) and face!="neutral":
                raise ValueError(f"{name}: missing expression {raw}")
            if mode in ("character_heads","hybrid") and own.exists() and not (lid or half or mouth):
                st["own_head"] = True
                continue
            if mode=="character_heads" and face!="neutral" and not own.exists():
                raise ValueError(f"{name}: missing personal head {face}")
            if not (lid or half or mouth or gaze or vertical) and mode!="texture_only" and mesh.exists():
                if mode=="global_heads" or (not local.exists() and layout!="noir" and not perf.get("expressive")):
                    continue
            src = original if face=="neutral" else local if local.exists() else flat if layout=="classic" else original
            if layout not in ("classic","polly","noir"):
                if lid:
                    src = root/"faces_dynamic/blink.png"
                if not src.exists() or src==original:
                    if mode=="texture_only":
                        raise ValueError(f"{name}: missing dynamic texture {face}")
                    continue
                st["texture"] = str(src)
                continue
            if not src.exists():
                raise ValueError(f"{name}: missing texture {src}")
            if layout=="polly":
                # Preserve the face shell. The old library painted mouths onto cheeks.
                key = (avatar,face)
                if key in cache:
                    st["texture"] = cache[key]
                    continue
                im = Image.open(original).convert("RGBA")
                if local.exists() and face!="neutral":
                    eyes = Image.open(local).convert("RGBA").resize(im.size)
                    im.paste(eyes.crop((0,440,620,1024)),(0,440))
                key = (avatar,face)
                if key not in cache:
                    path = Path(out).resolve()/"materials"/f"layer_{len(cache):04}.png"
                    path.parent.mkdir(exist_ok=True)
                    im.save(path)
                    cache[key] = str(path)
                st["texture"] = cache[key]
                continue
            if avatar!="finn" and layout!="noir" and raw not in CUES and not (mouth or lid or half or gaze or vertical):
                st["texture"] = str(src)
                continue
            micro = st.get("micro",0)
            blend=(st.get("pupil",1),st.get("jaw",1),st.get("smile_mix",1))
            key = (avatar,raw,lid,half,mouth,gaze,vertical,micro,*blend)
            if key not in cache:
                path = Path(out).resolve()/"materials"/f"layer_{len(cache):04}.png"
                path.parent.mkdir(exist_ok=True)
                tile=compose(src,layout,face,lid,mouth,gaze,vertical,raw,micro,*blend)
                if half:
                    # One in-between cel on either side of the blink. Preserve brows and mouth.
                    top,bottom=(261,343) if layout=="noir" else (127,257)
                    fill=tile.getpixel((6,465)) if layout=="noir" else (0,0,0,0)
                    for side,x in (("left",0),("right",256)):
                        if half in ("both",side):
                            eye=tile.crop((x,top,x+256,bottom))
                            tile.paste(fill,(x,top,x+256,bottom))
                            tile.paste(eye.resize((256,(bottom-top)//2),Image.Resampling.LANCZOS),
                                       (x,top+(bottom-top)//3))
                if avatar=="finn" and layout=="classic":
                    # Align the eyes to the centres of the round glasses, clear of the fringe.
                    canvas=Image.new("RGBA",tile.size)
                    canvas.paste(tile.resize((512,434),Image.Resampling.LANCZOS),(0,90))
                    tile=canvas
                tile.save(path)
                cache[key] = str(path)
            st["texture"] = cache[key]


def validate(avatar, raw):
    face = ALIASES.get(raw,raw)
    root = ROOT/"avatars_classic"/avatar
    paths = (ROOT/"generated/faces"/(face+".png"), ROOT/"generated/heads_dynamic"/face/"head.json",
             root/"faces_dynamic"/(face+".png"),root/"heads_dynamic"/face/"head.json")
    if face!="neutral" and not any(x.is_file() for x in paths):
        if not (root/"avatar.json").is_file():
            raise ValueError(f"{avatar}: missing expression {raw}")
        meta = json.loads((root/"avatar.json").read_text(encoding="utf8"))
        if not (root/(meta.get("face_variants") or {}).get(face,"")).is_file():
            raise ValueError(f"{avatar}: missing expression {raw}")
