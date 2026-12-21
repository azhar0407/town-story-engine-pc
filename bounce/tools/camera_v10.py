"""V10: deterministic coverage at plan time, then bounded camera repair per scene."""
import math

import anim
import shots
from propinfo import SURFACES
from acting_v4 import theme
from acting_v5 import PHYSICAL
from acting_v8 import world
from shot_check import _prop_boxes, _seg_box, shot_problems


def direct(b, cuts, lines, duration, recent):
    if not cuts:
        return
    # Leave the timing, lens and targets of stunts and contact shots to V5–V9.
    special = (b.get('_actions9') or b.get('_points8') or b.get('frames') or b.get('signs')
               or any(a['do'] in PHYSICAL | {'fall', 'point', 'shadow'} for a in b['do']))
    marks = b.get('place', {})
    mood = theme(b['text'])
    words = [w.strip(".,!?;:\"'()") for w in b['text'].lower().split()]
    props = {}
    if not special:
        for p in b.get('props', []):
            name = p.get('name') or p.get('prop')
            if not name or sum(name in (q.get("name"),q.get("prop")) for q in b["props"]) != 1 or any(k in p for k in ('path', 'show', 'hide')):
                continue
            # Only a literal, unambiguous mention of a static, named object.
            parts = name.lower().replace('_', ' ').split()
            if not parts:
                continue
            for j in range(len(words)-len(parts)+1):
                if words[j:j+len(parts)] == parts and j < len(b['_wt']):
                    props[b['_wt'][j]-b['_t0']] = name
                    break
    for i, cut in enumerate(cuts):
        start = cut['at']
        end = cuts[i+1]['at'] if i+1 < len(cuts) else duration
        on = cut.get('on')
        key = (b.get('set'), str(on))
        if not special and isinstance(on, str) and on in marks and not cut.get('over') and not cut.get('follow'):
            cues = [c for c in b['_protected'] if c['at'] < end and c['end'] > start and c['important']]
            speaking = any(x < end and y > start for x,y,_ in lines)
            free = not speaking and not cues and i and not cut.get('phase9') and not b.get('key_beat')
            prop = next((name for t,name in props.items() if start <= t < end), None)
            if free and prop and .45 <= end-start <= 1.5:
                cut.update(on='prop:'+prop, size=.42, height='shoulder', az=0, world_az=True,
                           move='push', amount=.035, phase10='insert')
            else:
                last = next((n for x,y,n in reversed(sorted(lines)) if 0 <= start-y < .45), None)
                if free and last in marks and len(marks)==2 and not b.get('_locked'):
                    on = next(n for n in marks if n != last)
                    cut.update(on=on, size='close', height='shoulder', phase10='reaction')
                    key = (b.get('set'), on)
                face = next((c['face'] for c in cues if c['who']==on), mood)
                if face in ('sad','teary','hurt','shy','blushing'):
                    cut.update(move='push', amount=.035, height='shoulder')
                elif face in ('fear','shock','terror','surprise','surprised'):
                    cut.update(move='push', amount=.16, height='shoulder')
                elif face in ('angry','determined'):
                    cut.update(height=2.0, move='push', amount=.09)
                elif face == 'warm' and not speaking:
                    cut.update(move='orbit', amount=.04, orbit10=6.)
                # Stay on the established side of the marks. Vary angle, distance and motion.
                if not cut.get('phase9') and cut.get('height') not in ('high','top','ground'):
                    seen = [sig for subject,sig in recent if subject == key]
                    sign = -1 if cut.get('az',0) < 0 else 1
                    if len(marks)==2:
                        other = next(n for n in marks if n!=on)
                        if marks[on][0] != marks[other][0]:
                            sign = 1 if marks[on][0] > marks[other][0] else -1
                    angles = [sign*a for a in (10,23,4,17)]
                    cut['az'] = min(angles, key=lambda a: seen.count((a,cut['size'])))
                    if len(seen)>=2 and not cues and not speaking and face=='quiet':
                        if seen[-1][1]==seen[-2][1]==cut['size']:
                            cut.update(size='medium' if cut['size']!='medium' else 'close', move='pull', amount=.06)
                cut['repair10'] = True
        recent.append(((b.get('set'), str(cut.get('on'))), (cut.get('az',0),cut.get('size'))))
    b['_coverage'] = cuts


def choose(scene, t, end, subject, cut, face_y):
    """Try the authored auto framing first. Never keep a worse or reversed view."""
    az, size, height = cut.get('az',0), cut['size'], cut.get('height','chest')
    side = -1 if az < 0 else 1
    alternatives = [(az,height,size), (0,'shoulder',size), (side*28,'shoulder',size),
                    (side*42,'chest',size), (az,5.7,size), (side*18,'shoulder',.68),
                    (0,'chest',.52), (side*34,5.7,.56)]
    others = [a for a in scene.actors if a is not subject]
    samples = [t + max(0,end-t)*p for p in (.08,.5,.92)]
    # ponytail: only known furniture surfaces and staged objects. Render QC catches unmapped set meshes.
    surfaces = SURFACES.get(scene.set,{})
    best = None
    for attempt,(angle,h,scale) in enumerate(dict.fromkeys(alternatives),1):
        cam = shots.shot(scene,t,subject,size=scale,height=h,az=angle,face_y=face_y,
                         world_az=cut.get('world_az',False), move=cut.get('move','push'),
                         amount=cut.get('amount',.1), orbit=cut.get('orbit10'))
        scene.cuts.remove((t,cam))
        issues = []
        for at in samples:
            if not subject.visible_at(at):
                continue
            issues.extend(shot_problems(scene,at,cam,subject,others))
            sample = cam.sample(at)
            w = subject.world(at)
            state = dict(w,joints=w['eul'])
            arms = []
            corners,_ = anim.body_points(w['eul'])
            # The actor's own raised arms are not in shot_problems' other-actor list.
            c,s = math.cos(w['yaw']),math.sin(w['yaw'])
            ox,oy,oz = w['loc']
            for offset in (16,24):
                points = [(ox+c*x-s*y,oy+s*x+c*y,oz+z*w['squash'])
                          for x,y,z in corners[offset:offset+8]]
                arms.append((list(map(min,zip(*points))),list(map(max,zip(*points)))))
            # Test the whole face width: a near prop can miss the centre ray yet cover one eye.
            boxes = _prop_boxes(scene,at)
            for eye in eyes(state, width=.42):
                for name,lo,hi in boxes:
                    if _seg_box(sample['pos'],eye,lo,hi) is not None:
                        issues.append('BLOCK: '+name+' across face')
                if any(_seg_box(sample['pos'],eye,lo,hi) is not None for lo,hi in arms):
                    issues.append('BLOCK: arm across eyes')
                for name,(x0,y0,x1,y1,z) in surfaces.items():
                    if _seg_box(sample['pos'],eye,(x0,y0,z-.2),(x1,y1,z)) is not None:
                        issues.append('BLOCK: '+name+' across eyes')
                x,y,d = shots.project(sample,eye)
                if d <= .1 or not (.08 < x < .92 and .08 < y < .9):
                    issues.append('EDGE: eye outside safe area')
        score = sum(5 if m.startswith(('BLOCK','INSIDE','BACK')) else 1 for m in issues)
        if best is None or score < best[0]:
            best = score,cam,angle,h,scale,sorted(set(issues))
        if not score:
            break
    score,cam,angle,h,scale,issues = best
    scene.cuts.append((t,cam))
    scene.cuts.sort(key=lambda pair:pair[0])
    scene.performance['camera10'].append(dict(at=round(t,3),on=subject.name,attempts=attempt,
        changed=(angle,h,scale)!=(az,height,size),az=angle,height=h,size=scale,remaining=issues))
    return cam


def eyes(state, width=.21):
    # R6 head pivot in torso space; project the front face, not the centre of the skull.
    matrix = anim.joint_matrix('Head',state['joints']['Head'])
    for side in (-1,1):
        x,y,z = anim.mat_vec(matrix,(side*width,.59,.54))
        yield world(state,(x,y,z+1))


def eye_risk(image, frame, name, region, v10):
    """Check both projected eye patches against the fringe, including pale or dark hair."""
    import numpy as np
    from review_v7 import hair_risk
    if not v10:
        return hair_risk(image,region)
    u,v,_,r,angle = region
    h,w = image.shape[:2]
    radius = round(r*h)
    if angle>35 or radius<12:
        return False
    state = frame['actors'][name]
    x,y = round(u*w),round(v*h)
    if y<radius or x<radius or x+radius>=w:
        return hair_risk(image,region)
    crown = image[y-radius:y-radius//2,x-radius:x+radius]
    color = np.median(crown.reshape(-1,3),axis=0)
    size = max(2,round(.23*radius))
    patches = []
    for point in eyes(state):
        a,b,d = shots.project(frame['cam'],point)
        i,j = round(a*w),round(b*h)
        if d<=0 or i<size or j<size or i+size>w or j+size>h:
            return hair_risk(image,region)
        patches.append(image[j-size:j+size,i-size:i+size])
    # A visible pair of dark eye/glasses details can defeat a skin-coloured crown false alarm.
    if all((p.mean(axis=2) < color.mean()-50).mean() > .08 for p in patches):
        return False
    # A flat patch alone could be skin. Require an unbroken matching fringe above it.
    if all((np.abs(p-color).max(axis=2)<28).mean()>.80 for p in patches):
        bridge = image[y-radius//2:y,x-radius//2:x+radius//2]
        if (np.abs(bridge-color).max(axis=2)<28).mean()>.80:
            return True
    return hair_risk(image,region)
