"""Follow sustained visible facial gestures using normalized OpenSeeFace controls."""
import math


AUTO_BANKS = frozenset(('happy', 'sad', 'angry'))
ATTACK_SECONDS = .17
RELEASE_SECONDS = .25
FILTER_SECONDS = .08
MIN_SAMPLES = 3


class FaceReaction:
    def __init__(self):
        self.reset()

    def reset(self):
        self.name = self.candidate = 'neutral'
        self.last_sample = self.candidate_since = None
        self.candidate_samples = 0
        self.smile = self.frown = self.brow_down = 0.
        return self.name

    def update(self, controls, sample_time, available, max_gap):
        """Evaluate each observed sample once, independently of the render rate."""
        if self.last_sample is not None and sample_time <= self.last_sample:
            return self.name
        if self.last_sample is None or sample_time - self.last_sample > max_gap:
            self.reset()
            elapsed = 1 / 24
        else:
            elapsed = sample_time - self.last_sample
        self.last_sample = sample_time
        blend = 1 - math.exp(-elapsed / FILTER_SECONDS)
        left, right = controls['corner_left'], controls['corner_right']
        self.smile += blend * (max(0., min(left, right)) - self.smile)
        self.frown += blend * (max(0., min(-left, -right)) - self.frown)
        lowered = max(0., min(-controls['brow_left'], -controls['brow_right']))
        self.brow_down += blend * (lowered - self.brow_down)

        # Speaking and expression share the corners. Demand a little more
        # bilateral movement during large speech openings.
        speech = .13 * controls['opening']
        def threshold(bank, value):
            return (value + speech) * (.70 if self.name == bank else 1.)

        if 'happy' in available and self.smile >= threshold('happy', .32):
            candidate = 'happy'
        elif ('angry' in available
              and self.frown >= threshold('angry', .24)
              and self.brow_down >= (.26 if self.name == 'angry' else .38)):
            candidate = 'angry'
        elif 'sad' in available and self.frown >= threshold('sad', .32):
            candidate = 'sad'
        else:
            candidate = 'neutral'

        if candidate != self.candidate or self.candidate_since is None:
            self.candidate = candidate
            self.candidate_since = sample_time
            self.candidate_samples = 1
        else:
            self.candidate_samples += 1
        dwell = RELEASE_SECONDS if candidate == 'neutral' else ATTACK_SECONDS
        if (self.candidate_samples >= MIN_SAMPLES
                and sample_time - self.candidate_since >= dwell):
            self.name = candidate
        return self.name
