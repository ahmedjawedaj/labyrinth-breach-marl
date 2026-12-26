"""Detailed training, timing and sensitivity summaries. See README.md."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t

base = Path(__file__).resolve().parent
root = base.parents[1] / 'results'
keys = ['arm','seed','layout','episode_id']
folders = dict(D='publication_eval_official', A='ablations/action_assist_on', S='ablations/dynamic_wall_off')

def extract():
    data = pd.read_csv(root/'official_summary/training_curves/official_training_curves_raw.csv')
    data = data[['stage_order','seed','role','tag','step','value']]
    data.to_csv(base/'training.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    records = []
    for m in pd.read_csv(base/'runs.csv').itertuples():
        path = root/folders[m.arm]/f'policy_seed_{m.seed}'/m.run/'logs/replay_events.csv'
        r = pd.read_csv(path,usecols=['episode_id','time_seconds','event_type'])
        times = r[r.event_type=='capture'].groupby('episode_id').time_seconds.agg(['min','size'])
        records.append(times.reset_index().assign(arm=m.arm,seed=m.seed,layout=m.layout))
    pd.concat(records).rename(columns={'min':'first','size':'tags'}).to_csv(base/'first_capture.csv',index=False)

if '--extract' in sys.argv:
    extract()
train = pd.read_csv(base/'training.csv.gz')
last = train[train.step>1400000].groupby(['stage_order','role','seed','tag']).value.mean()
last = last.unstack().groupby(level=[0,1]).mean()
last.to_csv(base/'training_end.csv')
print(last.round(3).to_string())
d = pd.read_csv(base/'episodes.csv').merge(pd.read_csv(base/'first_capture.csv'),on=keys,how='left',validate='one_to_one')
print('Capture count disagreements:',(d.tags.fillna(0)!=d.capture_count).sum())
d = d[d.layout!='train'].copy()
d['before'] = d['first'].fillna(d.duration_seconds)
d['after'] = d.duration_seconds-d.before
d['timeout_one'] = 100*((d.capture_count==1)&(d.outcome=='timeout'))
d['timeout_none'] = 100*((d.capture_count==0)&(d.outcome=='timeout'))
d['one_or_more'] = 100*(d.capture_count>0)
d['outcome_timeout'] = 100*(d.outcome=='timeout')
d['full_capture'] = 100*(d.outcome=='capture')
print('Earliest post-capture duration',d.after.min())
print(d.groupby(['arm','capture_count','outcome']).size())
metrics = ['before','after','duration_seconds','one_or_more','full_capture','outcome_timeout','timeout_none','timeout_one']
for h in (12,20,30,45,60,90,120,150,180):
    col = 'beyond_'+str(h)
    d[col] = (d.duration_seconds-h).clip(lower=0)
    metrics.append(col)
cell = d.groupby(keys[:3])[metrics].mean()
diff = cell.loc['A']-cell.loc['S']
seeds = diff.groupby('seed').mean()
layouts = diff.groupby('layout').mean()
out = pd.DataFrame({'fixed':cell.loc['S'].mean(),'shifting':cell.loc['A'].mean(),'change':seeds.mean()})
width = t.ppf(.975,4)*seeds.sem()
out['lower'] = out.change-width
out['upper'] = out.change+width
for unit,frame in [('seed',seeds),('layout',layouts)]:
    omit = (frame.sum()-frame)/4
    out[unit+'_min'] = omit.min()
    out[unit+'_max'] = omit.max()
out.to_csv(base/'sensitivity.csv')
print(out.round(3).to_string())
print(seeds.iloc[:,:8].round(3).to_string())
print('Number of negative cell contrasts', (diff<0).sum().head(8))
print('Time before and after first tag by seed')
print(cell.groupby(['arm','seed'])[['before','after']].mean().round(3))
