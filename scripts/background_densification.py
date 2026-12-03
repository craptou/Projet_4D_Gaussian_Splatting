"""Bounded training-gradient clone/split operations for the static background.

This adapts upstream Gaussian clone/split logic to the small diagnostic trainer;
it is not a replacement for the complete upstream density-control schedule.
"""
import torch


def replace_rows(population,optimizer,keep,parents,values):
    """Preserve Adam history on retained rows; initialize offspring moments to zero."""
    for group in optimizer.param_groups:
        old=group['params'][0]
        name=next(k for k,p in population.named_parameters() if p is old)
        new=torch.nn.Parameter(values[name])
        state=optimizer.state.pop(old,{})
        for key in ['exp_avg','exp_avg_sq','max_exp_avg_sq']:
            if key in state:
                state[key]=torch.cat([state[key][keep],torch.zeros_like(old[parents])])
        setattr(population,name,new)
        group['params'][0]=new
        if state:optimizer.state[new]=state


class BackgroundDensifier:
    def __init__(self,population,max_points=20000,threshold=.0002):
        self.population=population;self.max_points=max_points;self.threshold=threshold
        self.events=[];self.reset()

    def reset(self):
        self.sum=torch.zeros(len(self.population.xyz),device=self.population.xyz.device)
        self.count=torch.zeros_like(self.sum);self.radius=torch.zeros_like(self.sum)

    @torch.no_grad()
    def observe(self,packet):
        grad=packet['viewspace_points'].grad
        if grad is None:raise ValueError('Renderer did not retain screen-space gradients')
        visible=packet['visibility_filter']
        if len(visible)!=len(self.sum):raise ValueError('Background-only density statistics required')
        self.sum[visible]+=grad[visible,:2].norm(dim=1)
        self.count[visible]+=1
        self.radius=torch.maximum(self.radius,packet['radii'].float())

    @torch.no_grad()
    def apply(self,optimizer,step):
        p=self.population;n=len(p.xyz)
        score=self.sum/self.count.clamp_min(1)
        candidates=torch.where((score>=self.threshold)&(self.count>0)&(p.opacity.sigmoid().flatten()>.005))[0]
        count=min(len(candidates),self.max_points-n,max(1,min(1024,n//20)))
        if count<=0:self.reset();return
        parents=candidates[torch.argsort(score[candidates],descending=True)[:count]]
        split=self.radius[parents]>12
        # Small splats are cloned; large splats are replaced by two smaller ones.
        keep=torch.ones(n,dtype=torch.bool,device=p.xyz.device);keep[parents[split]]=False
        offspring=torch.cat([parents,parents[split]])
        values={k:torch.cat([v.detach()[keep],v.detach()[offspring]]) for k,v in p.named_parameters()}
        retained=int(keep.sum())
        from utils.general_utils import build_rotation
        large=parents[split]
        if len(large):
            scales=p.scale[large].exp()
            axis=scales.argmax(dim=1)
            local=torch.zeros_like(scales)
            local[torch.arange(len(large),device=axis.device),axis]=scales.max(dim=1).values*.5
            offset=torch.bmm(build_rotation(p.rotation[large]),local[:,:,None]).squeeze(-1)
            first=retained+torch.where(split)[0]
            second=torch.arange(retained+count,len(values['xyz']),device=p.xyz.device)
            values['xyz'][first]=p.xyz[large]+offset
            values['xyz'][second]=p.xyz[large]-offset
            values['scale'][first]=p.scale[large]-torch.log(torch.tensor(1.6,device=p.xyz.device))
            values['scale'][second]=values['scale'][first]
        replace_rows(p,optimizer,keep,offspring,values)
        assert len(p.xyz)<=self.max_points
        event=dict(step=step,before=n,after=len(p.xyz),cloned=int((~split).sum()),split=int(split.sum()),
                   max_training_screen_gradient=float(score.max()))
        self.events.append(event)
        print('DENSIFICATION',event,flush=True)
        self.reset()
