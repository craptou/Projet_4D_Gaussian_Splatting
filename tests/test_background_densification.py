import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'third_party/4DGaussians'))
try:
    import torch
    READY=torch.cuda.is_available()
except ImportError:READY=False


@unittest.skipUnless(READY,'CUDA PyTorch environment required')
class DensityTests(unittest.TestCase):
    def setup_population(self):
        from background_densification import BackgroundDensifier
        p=torch.nn.Module()
        for name,shape in [('xyz',(10,3)),('sh',(10,1,3)),('scale',(10,3)),('rotation',(10,4)),('opacity',(10,1))]:
            v=torch.ones(shape,device='cuda');setattr(p,name,torch.nn.Parameter(v))
        opt=torch.optim.Adam([{'params':[v]} for v in p.parameters()],lr=.01)
        sum(v.square().sum() for v in p.parameters()).backward();opt.step();opt.zero_grad()
        density=BackgroundDensifier(p,max_points=11)
        density.sum[0]=1;density.count[0]=1
        return p,opt,density

    def test_clone_preserves_adam_moments_and_trainability(self):
        p,opt,d=self.setup_population()
        previous=opt.state[p.xyz]['exp_avg'].clone()
        d.apply(opt,500)
        self.assertEqual(len(p.xyz),11)
        torch.testing.assert_close(opt.state[p.xyz]['exp_avg'][:10],previous)
        self.assertEqual(float(opt.state[p.xyz]['exp_avg'][-1].abs().sum()),0)
        sum(v.square().sum() for v in p.parameters()).backward();opt.step()
        self.assertTrue(torch.isfinite(p.xyz).all())

    def test_split_replaces_parent_and_shrinks_children(self):
        p,opt,d=self.setup_population();d.radius[0]=30
        old_scale=p.scale[0].detach().clone();old_xyz=p.xyz[0].detach().clone()
        d.apply(opt,500)
        self.assertEqual(len(p.xyz),11)
        torch.testing.assert_close(p.xyz[-2:].mean(0),old_xyz)
        self.assertTrue(torch.all(p.scale[-2:]<old_scale))
        self.assertEqual(d.events[0]['split'],1)

    def test_capacity_and_unobserved_points_prevent_growth(self):
        p,opt,d=self.setup_population();d.max_points=10;before=p.xyz
        d.apply(opt,500);self.assertIs(p.xyz,before)
        d.max_points=20;d.sum.zero_();d.count.zero_()
        d.apply(opt,600);self.assertIs(p.xyz,before)

if __name__=='__main__':unittest.main()
