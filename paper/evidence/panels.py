"""Generate detailed training and evaluation panels from the accompanying data."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import t
p=Path(__file__).resolve().parent
navy, teal, orange = '#173650','#006d72','#ac481a'
plt.rcParams.update({'pdf.fonttype':42, 'font.family':'DejaVu Sans','font.size':8,
    'text.color':navy,'axes.labelcolor':navy,'axes.edgecolor':'#94a2ad',
    'axes.spines.top':False,'axes.spines.right':False,'xtick.color':navy,'ytick.color':navy,
    'axes.titleweight':'bold','axes.titlesize':8.5,'xtick.labelsize':7,'ytick.labelsize':7})
train=pd.read_csv(p/'training.csv.gz')
def save(fig,name):
    fig.savefig(p.parent/('fig_'+name+'.pdf'),bbox_inches='tight',pad_inches=.035)
    plt.close(fig)

for filename, tags in [('learning',[('Environment/Cumulative Reward','Cumulative reward'),
                ('Self-play/ELO','Self-play rating'),('Environment/Episode Length','Episode length (trainer units)')]),
                ('optimization',[('Policy/Entropy','Policy entropy'),('Losses/Policy Loss','Policy loss'),('Losses/Value Loss','Value loss')])]:
    fig,axes=plt.subplots(3,2,figsize=(7.0,4.55),sharex=True)
    fig.subplots_adjust(wspace=.24,hspace=.44)
    for j,(team,col) in enumerate([('Sentinel',teal),('Runner',orange)]):
        for i,(tag,title) in enumerate(tags):
            ax=axes[i,j]
            for stage in range(1,5):
                sel=train[(train.role==team)&(train.stage_order==stage)&(train.tag==tag)].copy()
                sel['block']=(sel.step-1)//100000
                v=sel.groupby(['block','seed']).value.mean().unstack()
                x=(stage-1)*1.5+(v.index.values+.5)*.1
                if stage%2==0: ax.axvspan((stage-1)*1.5,stage*1.5,color='#edf2f4')
                ax.plot(x,v.values,lw=.52,color=col,alpha=.29)
                ax.plot(x,v.mean(axis=1),lw=1.25,color=col)
            ax.set_xlim(0,6)
            ax.set_xticks([0,1.5,3,4.5,6])
            ax.tick_params(length=2)
            ax.grid(axis='y',color='#d8e1e4',lw=.35)
            ax.set_title(team+'   /   '+title,loc='left',fontsize=7.8,pad=3)
            if i==2: ax.set_xlabel('Trainer samples per role (millions)')
    save(fig,filename)

cells=pd.read_csv(p/'cells.csv')
h=cells[cells.layout!='train'].set_index(['arm','seed','layout'])
delta=h.loc['A']-h.loc['S']
fig,axes=plt.subplots(1,3,figsize=(7.05,2.15),sharey=True)
colors=LinearSegmentedColormap.from_list('paired',[teal,'#f8f8f4',orange])
for ax,(name,title) in zip(axes,[('capture','a   Capture (pp)'),('timeout','b   Timeout (pp)'),('duration_seconds','c   Duration (s)')]):
    a=delta[name].unstack()
    limit=abs(a.to_numpy()).max()
    ax.imshow(a,cmap=colors,vmin=-limit,vmax=limit,aspect='auto')
    ax.set_title(title,loc='left')
    ax.set_xticks(range(5),a.columns)
    ax.set_yticks(range(5),a.index)
    ax.set_xlabel('Layout seed')
    ax.tick_params(length=0,pad=3)
    for (i,j),x in np.ndenumerate(a.to_numpy()):
        label=f'{x:+.1f}' if name=='duration_seconds' else (f'{x:+.0f}' if x else '0')
        ax.text(j,i,label,ha='center',va='center',fontsize=6.3,
                color='white' if abs(x)>.61*limit else navy)
    for sp in ax.spines.values(): sp.set_visible(False)
axes[0].set_ylabel('Policy seed')
save(fig,'paired')

d=pd.read_csv(p/'episodes.csv').merge(pd.read_csv(p/'first_capture.csv'),
    on=['arm','seed','layout','episode_id'],how='left')
d=d[d.layout!='train'].copy()
d['before']=d['first'].fillna(d.duration_seconds)
d['after']=d.duration_seconds-d.before
fig,axes=plt.subplots(1,2,figsize=(7.1,2.5))
fig.subplots_adjust(wspace=.33)
idx=np.arange(5)
for j,(arm,color,style) in enumerate([('S',orange,'--'),('A',teal,'-')]):
    a=d[d.arm==arm]
    x=np.arange(0,181)
    y=np.array([100*((a['first']<=v)&(a.duration_seconds>v)).mean() for v in x])
    axes[0].plot(x,y,ls=style,lw=1.5,c=color,label='Fixed' if j==0 else 'Shifting')
axes[0].set(xlabel='Elapsed time (s)',ylabel='Games with one Runner left (%)',xlim=(0,180),ylim=(0,None))
axes[0].legend(frameon=False)
axes[0].set_title('a   One Runner still active',loc='left')
g=d.groupby(['arm','seed'])[['before','after']].mean()
a=g.loc['A']-g.loc['S']
axes[1].barh(idx-.17,a.before,height=.32,color=navy,label='Before')
axes[1].barh(idx+.17,a.after,height=.32,color=teal,label='After')
axes[1].set_yticks(idx,a.index)
axes[1].invert_yaxis()
axes[1].set(xlabel='Change in time per game (s)',ylabel='Policy seed')
axes[1].axvline(0,lw=.75,color=navy)
axes[1].legend(frameon=False,loc='upper left',fontsize=7)
axes[1].set_title('b   Time relative to first capture',loc='left')
save(fig,'first_capture')

fig,ax=plt.subplots(figsize=(3.3,1.95))
x=np.arange(0,181,3)
v=[]
for arm in ['A','S']:
    games=d[d.arm==arm]
    v.append(np.array([np.maximum(games.duration_seconds-h,0).groupby(games.seed).mean() for h in x]))
y=v[0]-v[1]
m=y.mean(axis=1)
ci=t.ppf(.975,4)*y.std(axis=1,ddof=1)/np.sqrt(5)
ax.fill_between(x,m-ci,m+ci,color='#cce4e3')
ax.plot(x,m,color=teal,lw=1.5)
ax.axvline(30,color=navy,ls=':',lw=1)
ax.axhline(0,color=navy,lw=.7)
ax.set(xlim=(0,180),xticks=range(0,181,30),xlabel='Time threshold (s)',ylabel='Difference in residual time (s)')
save(fig,'horizon')
