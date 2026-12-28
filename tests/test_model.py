"""Our model against the reference package, pulse2percept 0.11."""
import os, sys, warnings
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'science'))
from axonmap import EYES, Eye, electrodes, XR, YR, STEP
warnings.filterwarnings('ignore')


def reference(p, A):
    from pulse2percept.models.retina import AxonMapModel
    from pulse2percept.implants.retina import ArgusII
    m = AxonMapModel(ArgusII(), rho=p['rho'], lam=p['lam'], xrange=XR, yrange=YR, step=STEP,
                     implant_position=(p['x'], p['y']), implant_rotation=p['rot'], loc_od=p['od'],
                     meridian_blend=0, ignore_pickle=True, axon_pickle='/tmp/ax.pkl', verbose=False)
    m.build()
    return np.stack([np.asarray(m.predict_percept(a.astype(float)).data).squeeze() for a in A])


def test_matches_pulse2percept():
    rng = np.random.default_rng(0)
    A = np.zeros((6, 60)); A[0, 0] = 1; A[1, 9] = 1; A[2, 27] = 1
    for i in range(3, 6):
        A[i, rng.choice(60, 10, replace=False)] = rng.uniform(.3, 1, 10)
    for k, p in EYES.items():
        ref = reference(p, A)
        e = Eye(**p); our = e.see(A, scale=False).reshape(6, *e.shape)
        # pulse2percept stores the top row first, we store the bottom row first
        err = np.abs(our - ref[:, ::-1]).max() / ref.max()
        print(f'eye {k}: largest difference {err:.1e} of peak brightness')
        assert err < 1e-4


if __name__ == '__main__':
    test_matches_pulse2percept()
