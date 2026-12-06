from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from prootface.openseeface import decode_packet
from prootface.server import Application
from test_core import packet
from test_expressions import rig_fixture


class FaceReactionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.app = Application(Path(directory.name)/'profile.json')
        self.app.configure_character(rig_fixture())
        self.app.mode = 'live'
        self.app.select_expression('auto', 0.)
        self.frame = 0

    def play(self, frames=24, *, left=0., right=0., brow=0., jaw=0., eye=1., width=0.):
        for _ in range(frames):
            self.frame += 1
            now = self.frame/24
            sample = decode_packet(packet(opening=jaw, gap=jaw*22), now)[0]
            features = dict(sample.features, mouth_corner_updown_l=left,
                            mouth_corner_updown_r=right, eyebrow_updown_l=brow,
                            eyebrow_updown_r=brow, mouth_wide=width)
            self.app.ingest(replace(sample, features=features, eye_left=eye, eye_right=eye))
            self.app.tick(now)
        return self.app.snapshot['pose']

    @property
    def selected(self):
        return self.app.snapshot['expression']['parts']['mouth']['selected']

    def test_sustained_cues_keep_articulation_and_blinks(self):
        pose = self.play(left=.75, right=.65, jaw=.7)
        self.assertEqual(self.selected, 'happy')
        self.assertAlmostEqual(pose['expression_mouth_happy'], 1.)
        self.assertGreater(pose['blend_open'], .5)
        pose = self.play(left=-.7, right=-.7, eye=0.)
        self.assertEqual(self.selected, 'sad')
        self.assertAlmostEqual(pose['expression_mouth_sad'], 1.)
        self.assertEqual(pose['blend_open'], 0.)
        self.assertAlmostEqual(pose['blend_blink_left'], 1., places=5)
        pose = self.play(left=-.7, right=-.7, brow=-.85)
        self.assertEqual(self.selected, 'angry')
        self.assertAlmostEqual(pose['expression_mouth_angry'], 1.)
        self.play()
        self.assertEqual(self.selected, 'neutral')

    def test_speech_blink_asymmetry_and_repeated_samples_do_not_switch_banks(self):
        self.play(left=.12, right=.18, jaw=.92, eye=0., width=1.)
        self.play(left=.9, right=.06, jaw=.2)
        self.play(brow=-.85)
        self.assertEqual(self.selected, 'neutral')
        self.play(2, left=.95, right=.95)
        for offset in range(1, 6):
            self.app.tick((self.frame+offset)/24)
        self.assertEqual(self.selected, 'neutral')

    def test_external_selection_takes_over_and_auto_releases_on_tracking_loss(self):
        self.play(left=.75, right=.75)
        with self.assertRaises(ValueError):
            self.app.command('/api/expression', {'expression':'not-a-bank'}, now=self.frame/24)
        self.assertTrue(self.app.follow_face)
        self.app.command('/api/expression', {'expression':'unamused'}, now=self.frame/24)
        self.play(left=.75, right=.75)
        self.assertEqual(self.selected, 'unamused')
        self.assertFalse(self.app.snapshot['expression']['follow_face'])
        self.app.command('/api/expression', {'expression':'auto'}, now=self.frame/24)
        self.play(left=.75, right=.75)
        self.assertEqual(self.selected, 'happy')
        self.app.tick(self.frame/24+.5)
        self.app.tick(self.frame/24+.75)
        self.assertEqual(self.selected, 'neutral')
        self.assertTrue(self.app.snapshot['expression']['follow_face'])
        self.assertAlmostEqual(self.app.snapshot['pose']['expression_mouth_neutral'], 1.)
