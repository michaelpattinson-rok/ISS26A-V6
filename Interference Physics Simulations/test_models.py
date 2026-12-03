"""Independent geometry, field and signal unit checks. Run with the electrical Python."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from controls import check_geometry
import field
from geant_transport import geometry
from pickup import sinusoid
from transport import Solid, box_interval, loss, scene

C=json.loads(Path(__file__).with_name('scenario.json').read_text())


class Models(unittest.TestCase):
    def test_detector_geometry(self):
        check_geometry(C)
        _,dies=scene(C)
        boxes=list(geometry(C))
        for die in dies:
            actual=sum(np.prod(hi-lo) for name,lo,hi in boxes if name=='die'+str(die.channel))
            expected=(3.6**2*.09,10**2*.03)[die.channel%2]
            self.assertAlmostEqual(actual,expected,places=5)

    def test_oblique_chord(self):
        v=np.array([.6,0.,-.8])
        low=np.array([-5.,-5.,-.03])
        high=np.array([5.,5.,0.])
        a,b=box_interval(np.array([0.,0.,2.]),v,low,high)
        self.assertAlmostEqual(b-a,.03/.8)
        self.assertIsNone(box_interval(np.array([0.,7.,2.]),v,low,high))

    def test_empty_uniform_field(self):
        witness=Solid('Si',np.array([[60.,1.,20.],[61.,2.,21.]]))
        for axis in 'XYZ':
            with patch.object(field,'scene',return_value=([],[witness])):
                r=field.solve(dict(C,field_axis=axis),4.)
                self.assertAlmostEqual(r['relative_projected_field'][0],-1.,places=8)

    def test_near_minimum_ionization(self):
        mev=loss(1000,1,1,'Si',2.329*.003)
        self.assertTrue(.010 < mev < .016)

    def test_sinusoidal_charge_to_current(self):
        # One instantaneous unit gain channel. Its output follows dQ/dt.
        mod,rate,freq=4096,256,8
        t=np.arange(rate)/rate
        bank={f'ch{i}_{rate}':np.zeros((8,1)) for i in range(8)}
        bank['ch0_256'][0,0]=.5
        volts=sinusoid(bank,rate,mod,freq,[1.,0,0,0,0,0,0,0],t)
        np.testing.assert_allclose(volts[:,0],-2*np.pi*freq/mod*np.sin(2*np.pi*freq*t),atol=1e-12)
        self.assertFalse(volts[:,1:].any())


if __name__=='__main__': unittest.main()
