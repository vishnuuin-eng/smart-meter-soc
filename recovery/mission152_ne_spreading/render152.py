#!/usr/bin/env python3
"""No-fill NE density drawing from audit grids (151 vs 152 droop-pack)."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
# 170um bins occ% east columns gx11-14, rows y1230..2760 (from audit logs)
base = np.array([[19,18,38,43],[14,50,63,44],[22,53,55,46],[40,50,52,53],[46,59,59,51],[55,55,58,53],[54,54,58,51],[62,58,58,58],[79,68,61,56],[71,60,55,51]],float)
new  = np.array([[28,6,7,5],[23,5,8,10],[66,53,16,7],[71,61,47,50],[63,49,44,53],[54,57,62,56],[59,57,57,60],[61,63,64,61],[61,59,61,59],[56,55,55,37]],float)
fig, axes = plt.subplots(1,2,figsize=(11,7),sharey=True)
for ax,data,title in zip(axes,[base,new],["Mission151 NE/east occ %","Mission152 droop-pack occ %"]):
    im=ax.imshow(data,origin="lower",vmin=0,vmax=80,cmap="YlOrRd",extent=[2250,2920,1230,2930],aspect="auto")
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            ax.text(2250+85+j*170,1230+85+i*170,f"{data[i,j]:.0f}",ha="center",va="center",fontsize=8)
    ax.add_patch(Rectangle((2250,2420),340,500,fill=False,edgecolor="blue",lw=2))
    ax.set_title(title); ax.set_xlabel("die x (um)")
axes[0].set_ylabel("die y (um)")
fig.colorbar(im,ax=axes,label="cell occupancy % (170um bins, no fill)")
fig.suptitle("Mission152 NE spreading (no fill): blue = soft-cap hotspot tried, GRT stall")
fig.tight_layout(); fig.savefig("ne152_density_nofill.png",dpi=130); print("ne152_density_nofill.png")
