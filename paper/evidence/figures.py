"""Render the paper's maze templates, capture rates and duration plots from the distributed tables."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

base = Path(__file__).resolve().parent
plt.rcParams.update({"pdf.fonttype":42,"font.family":"DejaVu Sans","font.size":8,
                     "axes.spines.top":False,"axes.spines.right":False,
                     "axes.edgecolor":"#8997a0","axes.labelcolor":"#1b3040",
                     "text.color":"#1b3040","xtick.color":"#1b3040","ytick.color":"#1b3040"})
cells = pd.read_csv(base/"cells.csv")
matrix = cells[cells.arm=="D"].pivot(index="seed",columns="layout",values="capture")
matrix = matrix[["train","101","202","303","404","505"]]
matrix["Mean"] = matrix.iloc[:,1:].mean(axis=1)
fig,ax = plt.subplots(figsize=(3.45,1.98))
fig.subplots_adjust(left=.16,right=.998,bottom=.04,top=.77)
ax.imshow(matrix.values,cmap=LinearSegmentedColormap.from_list("rate",["#eff5f6","#99cac7","#196d77","#103954"]),vmin=25,vmax=56,aspect="auto")
ax.set_xticks(range(7),["Train","101","202","303","404","505","Avg."])
ax.set_yticks(range(5),matrix.index)
ax.xaxis.tick_top()
ax.tick_params(length=0,pad=3)
ax.set_ylabel("Policy seed",labelpad=1)
ax.set_title("Held-out layout seed",fontsize=8,pad=4)
for i,row in enumerate(matrix.values):
    for j,x in enumerate(row):
        ax.text(j,i,f"{x:.1f}",ha="center",va="center",color="white" if x>=42 else "#0e283d",fontsize=7.5)
for x in [.5,5.5]:
    ax.axvline(x,color="white",lw=2.2)
for sp in ax.spines.values():
    sp.set_visible(False)
fig.savefig(base.parent/"fig_layouts.pdf")
plt.close(fig)

episodes=pd.read_csv(base/"episodes.csv")
held=episodes[episodes.layout!="train"]
fig,axes=plt.subplots(1,3,figsize=(7.22,2.2),gridspec_kw={"width_ratios":[1,1,.91]})
fig.subplots_adjust(left=.074,right=.98,top=.82,bottom=.235,wspace=.41)
for i,ax in enumerate(axes[:2]):
    for arm,label,color,ls in [("S","Fixed","#b24b22","--"),("A","Shifting","#126a78","-")]:
        t=np.sort(held.loc[held.arm==arm,"duration_seconds"].values)
        ax.step(np.r_[0,t],100*(1-np.arange(len(t)+1)/len(t)),where="post",color=color,ls=ls,lw=1.5,label=label)
    ax.set_xlim((0,30) if not i else (30,180))
    ax.set_ylim((0,102) if not i else (0,17))
    ax.set_xticks([0,6,12,18,24,30] if not i else [30,60,90,120,150,180])
    ax.set_yticks([0,25,50,75,100] if not i else [0,4,8,12,16])
    ax.set_xlabel("Elapsed time (s)")
    ax.set_title(["a   First 30 seconds","b   Remaining episodes"][i],loc="left",fontsize=8.5,weight="bold")
    ax.grid(axis="y",lw=.4,color="#cedadd")
    ax.tick_params(length=2)
axes[0].set_ylabel("Still in progress (%)")
axes[0].axvline(12,lw=.8,color="#768998",ls=":")
axes[0].legend(frameon=False,fontsize=7.5,loc="upper right",handlelength=1.8)
ax=axes[2]
rates=cells[cells.layout!="train"].groupby(["arm","seed"]).timeout.mean().unstack(0)
for i,(seed,row) in enumerate(rates.iterrows()):
    ax.plot([row.A,row.S],[i,i],color="#95a7ae",lw=1.4)
    ax.scatter(row.S,i,marker="s",color="#b24b22",s=18,zorder=3)
    ax.scatter(row.A,i,color="#126a78",s=22,zorder=4)
ax.set_yticks(range(5),rates.index)
ax.set_ylim(4.55,-.55)
ax.set_xlabel("Timeout rate (%)")
ax.set_ylabel("Policy seed",labelpad=1)
ax.set_xlim(0,1+int(rates.S.max()))
ax.set_title("c   Paired timeouts",loc="left",fontsize=8.5,weight="bold")
ax.tick_params(length=2)
fig.savefig(base.parent/"fig_duration.pdf")

# Template markers are deliberately suppressed because placements vary by episode.
from matplotlib.colors import ListedColormap
fig,axes=plt.subplots(1,6,figsize=(7.2,1.42))
fig.subplots_adjust(left=.002,right=.998,top=.81,bottom=.02,wspace=.09)
for ax, row in zip(axes,pd.read_csv(base/"layouts.csv").itertuples()):
    grid=np.array([1 if c=="#" else 2 if c=="D" else 0 for c in row.grid]).reshape(13,13)
    ax.imshow(grid,interpolation="none",cmap=ListedColormap(["#ffffff","#203d50","#dc7435"]))
    y,x=np.where(grid==2)
    ax.scatter(x,y,marker="x",color="white",s=9,lw=.8)
    ax.set_title("Training" if row.layout=="train" else "Seed "+str(row.layout),
                 fontsize=8.5,weight="bold",pad=3)
    ax.axis("off")
fig.savefig(base.parent/"fig_mazes.pdf")
