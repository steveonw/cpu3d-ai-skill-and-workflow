import unittest
import numpy as np
from adaptive_motion import ComponentCache,dependency_key
class TestCache(unittest.TestCase):
    def test_complete_dependencies(self):
        cache=ComponentCache('rig A v1');counter={}
        p=np.array([1.,2.,3.]);w=np.array([2.,3.,4.]);pole=np.array([0.,1.,0.])
        def solve():return p+w+pole
        def evaluate():return cache.evaluate('arm',dependency_key(p,w,pole),solve,counter)
        a=evaluate();self.assertIs(a,evaluate())
        p[0]+=1;self.assertFalse(np.array_equal(a,evaluate()))
        w[1]+=1;evaluate();pole[2]+=1;evaluate()
        self.assertEqual(counter['arm'],4)
        cache.reset('rig A v2');evaluate();self.assertEqual(counter['arm'],5)
        other=ComponentCache('rig B');self.assertIsNot(evaluate(),other.evaluate('arm',dependency_key(p,w,pole),solve))
    def test_shape_and_mutation(self):
        a=np.arange(9.).reshape(3,3);key=dependency_key(a)
        self.assertNotEqual(key,dependency_key(a.ravel()))
        a[1,0]+=1;self.assertNotEqual(key,dependency_key(a))
if __name__=='__main__':unittest.main()
