"""Offline V10 camera, eye projection, and compatibility checks."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'bounce/tools'))
import plan_story
import camera_v10
import shot_check
import shots
import video_defaults
from visual_review import Review, heads


class CameraV10(unittest.TestCase):
    def build(self, version=10, **options):
        beat = dict(text='In this town, I noticed something very odd about my new shoes today.',
                    place={'hero':[0,0,0]}, life=[0,0], do=[], set='school_hall')
        beat.update(options)
        with TemporaryDirectory() as root:
            plan = dict(acting_version=version, cast={'hero':'noir','rex':'rex'}, beats=[beat])
            (Path(root)/'plan.json').write_text(json.dumps(plan))
            staged = plan_story.Plan(root, production=False)
            return staged.p['beats'][0]['shots'], plan_story.build_beat(staged,0)

    def test_defaults_and_archives(self):
        self.assertEqual(video_defaults.resolve({})['acting_version'],11)
        for name in ('walking_feet','my_reflection_knocked_first','finish_twice','bell_hidden_classroom'):
            self.assertEqual(video_defaults.resolve({},video_defaults.CLIPS/name)['acting_version'],9)
        self.assertNotIn('camera10', self.build(9)[1].performance)
        manual = [dict(on='hero',size='medium',az=19)]
        cuts,scene = self.build(manual_direction=True,shots=manual)
        self.assertEqual(cuts,manual)
        self.assertEqual(scene.performance['camera10'],[])

    def test_real_blocker_and_repeatability(self):
        props = [dict(name='slab',pos=[0,2.6,2.5],size=[1.2,.55,3])]
        old = self.build(9,props=props)[1]
        self.assertTrue(any('BLOCK:' in m for m in shot_check.check(old)))
        cuts,scene = self.build(props=props)
        self.assertEqual(len(scene.cuts),len(cuts))
        self.assertFalse(shot_check.check(scene))
        cameras = scene.performance['camera10']
        self.assertTrue(any(c['changed'] for c in cameras))
        self.assertTrue(all(1<=c['attempts']<=8 for c in cameras))
        self.assertEqual(cameras,self.build(props=props)[1].performance['camera10'])
        self.assertGreaterEqual(len(set(c['az'] for c in cuts)),3)

    def test_unrepairable_is_reported(self):
        _,scene = self.build(props=[dict(name='wall',pos=[0,1,0],size=[100,.2,25])])
        review = Review()
        review.add(scene.bake(24),0)
        report = review.report()
        self.assertTrue(report['v10'][0]['cameras'][0]['remaining'])
        self.assertTrue(any('camera: BLOCK' in w for w in report['warnings']))
        self.assertIn('v9',report)

    def test_dialogue_and_insert(self):
        cuts,_ = self.build(place={'hero':[-2,0,0],'rex':[2,0,0]},dialogue=[dict(who='rex',at=0,until=1.1)])
        self.assertEqual(cuts[0]['on'],'rex')
        self.assertTrue(any(c.get('phase10')=='reaction' and c['on']=='hero' and c['at']>=1.1 for c in cuts))
        prop = dict(name='key',size=[1,.5,.3],pos=[-3,1,2])
        options = dict(text='In this town, I saw the red key right there.',props=[prop])
        cuts,_ = self.build(**options)
        self.assertTrue(any(c['on']=='prop:key' for c in cuts))
        cuts,_ = self.build(key_beat=True,**options)
        self.assertFalse(any(c['on']=='prop:key' for c in cuts))
        cuts,_ = self.build(text='I smiled at my best friend and she smiled back at me.')
        self.assertTrue(any(c.get('move')=='orbit' for c in cuts))

    def test_stunt_coverage_unchanged(self):
        options = dict(text='In this town, Rex ran straight past me.',place={'hero':[-2,0,0],'rex':[0,0,0]},
                       do=[dict(who='rex',do='run',to=[2,0],duration=1.1)])
        old,_ = self.build(9,**options)
        new,scene = self.build(**options)
        self.assertEqual(old,new)
        self.assertEqual(scene.performance['camera10'],[])
        self.assertTrue(scene.performance['actions9'])

    def test_projected_eyes_and_legacy_path(self):
        _,scene = self.build()
        frame = scene.bake(24)['frames'][4]
        region = dict(heads(frame))['hero']
        image = np.full((960,540,3),[100,165,230],dtype=np.uint8)
        self.assertTrue(camera_v10.eye_risk(image,frame,'hero',region,True))
        for point in camera_v10.eyes(frame['actors']['hero']):
            x,y,_ = shots.project(frame['cam'],point)
            x,y = round(540*x),round(960*y)
            r = round(.105*region[3]*960)
            image[y-r:y+r,x-r:x+r] = 10
        self.assertTrue(camera_v10.eye_risk(image,frame,'hero',region,False))
        self.assertFalse(camera_v10.eye_risk(image,frame,'hero',region,True))


if __name__=='__main__':
    unittest.main(verbosity=2)
