import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch
import sys; sys.path.insert(0,'/home/claude/study')
import chandas as c
from layout import *

plt.rcParams.update({"font.family":"Liberation Sans","font.size":20,"axes.edgecolor":"#333","axes.linewidth":1.2,
                     "xtick.labelsize":18,"ytick.labelsize":18,"legend.fontsize":18,"axes.labelsize":20})
BLUE,ORANGE,VERM,GREY,SKY="#0072B2","#E69F00","#D55E00","#9A9A9A","#56B4E9"
IN=1/25.4
def fig(wmm,hmm): 
    f=plt.figure(figsize=(wmm*IN,hmm*IN),dpi=300); return f
def save(f,name): f.savefig(f"figs/{name}.png",dpi=300,facecolor="white"); plt.close(f)

# ---------------- data (scored as written; all 4 samples per prompt) ----------------
meters=["Anuṣṭubh (8)","Upajāti (11)","Vasantatilakā (14)","Mālinī (15)","Mandākrāntā (17)"]
valid=np.array([35.0,50.0,55.0,35.0,35.0]); lo=np.array([23.3,38.3,38.3,25.0,25.0]); hi=np.array([48.3,61.7,71.7,46.7,45.0])
len_ok=np.array([58.3,68.3,75.0,43.3,51.7])           # exact syllable count
right_len_wrong_wt=len_ok-valid; wrong_len=100-len_ok
k=np.arange(1,5); pk=np.array([42.0,65.1,79.3,88.0]); pk_lo=np.array([36.0,58.0,71.7,80.0]); pk_hi=np.array([48.0,72.0,86.0,94.7])

# ---------------- F3: validity by meter ----------------
f=fig(CW,FIG_H); ax=f.add_axes([0.37,0.17,0.57,0.74])
y=np.arange(5)[::-1]
ax.barh(y,valid,0.6,color=BLUE,xerr=[valid-lo,hi-valid],error_kw=dict(ecolor="#222",capsize=5,lw=1.8))
for yi,v,h in zip(y,valid,hi): ax.text(min(h+2,97),yi,f"{v:.0f}%",va="center",fontsize=18,fontweight="bold")
ax.set_yticks(y); ax.set_yticklabels(meters); ax.set_xlim(0,100); ax.set_xticks([0,25,50,75,100])
ax.set_xlabel("Valid verses (%)"); ax.spines[["top","right"]].set_visible(False)
f.text(0.02,0.95,"Syllables per pāda in brackets",fontsize=18,color="#444",va="center")
save(f,"f3_validity")

# ---------------- F5: where verses go wrong (100% stacked) ----------------
f=fig(CW,FIG_H); ax=f.add_axes([0.37,0.38,0.57,0.58])
ax.barh(y,valid,0.6,color=BLUE,label="Valid")
ax.barh(y,right_len_wrong_wt,0.6,left=valid,color=ORANGE,label="Right length, wrong weights")
ax.barh(y,wrong_len,0.6,left=len_ok,color=GREY,label="Wrong syllable count")
for yi,a,b,cc in zip(y,valid,right_len_wrong_wt,wrong_len):
    ax.text(a/2,yi,f"{a:.0f}",ha="center",va="center",color="white",fontsize=17,fontweight="bold")
    if b>=10: ax.text(a+b/2,yi,f"{b:.0f}",ha="center",va="center",color="black",fontsize=17,fontweight="bold")
    ax.text(100-cc/2,yi,f"{cc:.0f}",ha="center",va="center",color="white" ,fontsize=17,fontweight="bold")
ax.set_yticks(y); ax.set_yticklabels(meters); ax.set_xlim(0,100); ax.set_xticks([0,25,50,75,100])
ax.set_xlabel("Share of verses (%)"); ax.spines[["top","right"]].set_visible(False)
f.legend(*ax.get_legend_handles_labels(),loc="lower left",bbox_to_anchor=(0.04,0.0),frameon=False,ncol=1,handlelength=1.2,fontsize=18)
save(f,"f5_outcomes")

# ---------------- F4: verifier curve ----------------
f=fig(CW,FIG_H); ax=f.add_axes([0.17,0.17,0.77,0.74])
ax.fill_between(k,pk_lo,pk_hi,color=BLUE,alpha=0.15,lw=0); ax.plot(k,pk,marker="o",ms=11,lw=3,color=BLUE)
for xi,v in zip(k,pk): ax.text(xi,v+5.5 if xi>1 else v+5.5,f"{v:.0f}%",ha="center",fontsize=19,fontweight="bold")
ax.set_ylim(0,105); ax.set_xlim(0.7,4.3); ax.set_xticks(k); ax.set_yticks([0,25,50,75,100])
ax.set_xlabel("Attempts allowed"); ax.set_ylabel("Prompts with a valid verse (%)"); ax.spines[["top","right"]].set_visible(False)
save(f,"f4_attempts")

# ---------------- F6: quotation outcomes ----------------
f=fig(CW,E_FIG_H); ax=f.add_axes([0.30,0.40,0.64,0.55])
groups=["Famous\nverses (10)","Other Gītā\nverses (20)"]
cats=[("Correct",[10,14],BLUE),("Wrong place",[0,2],ORANGE),("Garbled real verse",[0,2],VERM),("Half invented",[0,2],GREY)]
left=np.zeros(2); yy=np.array([1,0])
for lab,vals,col in cats:
    vals=np.array(vals); ax.barh(yy,vals,0.55,left=left,color=col,label=lab)
    for yi,l,v in zip(yy,left,vals):
        if v>0: ax.text(l+v/2,yi,str(v),ha="center",va="center",color="white" if col!=ORANGE else "black",fontsize=18,fontweight="bold")
    left+=vals
ax.set_yticks(yy); ax.set_yticklabels(groups); ax.set_xlim(0,20.5); ax.set_xticks([0,5,10,15,20]); ax.set_xlabel("Quoted verses (count)")
ax.spines[["top","right"]].set_visible(False)
f.legend(*ax.get_legend_handles_labels(),loc="lower left",bbox_to_anchor=(0.04,0.0),frameon=False,ncol=2,handlelength=1.0,columnspacing=1.0,fontsize=17)
save(f,"f6_quotes")

# ---------------- F2: scansion example (real scanner output) ----------------
p1=(["kar","maṇ","ye","vā","dhi","kā","ras","te"],"कर्मण्येवाधिकारस्ते","LGG")
p2=(["mā","pha","le","ṣu","ka","dā","ca","na"],"मा फलेषु कदाचन","LGL")
w1,w2=c.scan(p1[1]),c.scan(p2[1])
assert w1=="GGGGLGGG" and w2=="GLGLLGLL", (w1,w2)
f=fig(CW,FIG_H); ax=f.add_axes([0,0,1,1]); ax.set_xlim(0,CW); ax.set_ylim(0,FIG_H); ax.axis("off")
ax.text(CW/2,FIG_H-9,"Gītā 2.47, first two pādas (Anuṣṭubh)",ha="center",fontsize=20,fontweight="bold")
cw=19.2; x0=(CW-8*cw)/2
def block(ytop,syl,wts,need,label):
    ax.text(x0,ytop+1,label,fontsize=18,color="#444",va="bottom")
    for i,(s,wt,nd) in enumerate(zip(syl,wts,need)):
        x=x0+i*cw
        ax.text(x+cw/2,ytop-5,s,ha="center",va="center",fontsize=20)
        col=BLUE if wt=="G" else "#BFDDF0"
        ax.add_patch(FancyBboxPatch((x+1,ytop-23),cw-2,12,boxstyle="round,pad=0,rounding_size=1.5",fc=col,ec="none"))
        ax.text(x+cw/2,ytop-17,wt,ha="center",va="center",fontsize=20,fontweight="bold",color="white" if wt=="G" else "#123")
        ax.text(x+cw/2,ytop-31,nd,ha="center",va="center",fontsize=19,color="#444")
        ok=(nd=="x") or (nd==wt)
        ax.text(x+cw/2,ytop-39,"✓" if ok else "✗",ha="center",va="center",fontsize=19,color=BLUE if ok else VERM,fontname="DejaVu Sans")
need1=list("xxxx")+list("LGG")+["x"]; need2=list("xxxx")+list("LGL")+["x"]
block(FIG_H-24,p1[0],w1,need1,"Pāda 1")
block(FIG_H-76,p2[0],w2,need2,"Pāda 2")
ax.text(x0,12,"G guru (heavy)  ·  L laghu (light)  ·  x free position",fontsize=18,color="#333")
ax.text(x0,4.5,"Row 3 shows the weight each position must have",fontsize=18,color="#333")
save(f,"f2_scansion")

# ---------------- F1: pipeline ----------------
Wf=FULLW-FULLW+360
f=fig(360,FIG_H); ax=f.add_axes([0,0,1,1]); Wi,Hi=360*IN,FIG_H*IN; ax.set_xlim(0,Wi); ax.set_ylim(0,Hi); ax.axis("off")
def box(cx,cy,w,h,txt,fc="#E8F1F8",ec=BLUE,bold_first=True):
    ax.add_patch(FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle="round,pad=0,rounding_size=0.12",fc=fc,ec=ec,lw=2))
    lines=txt.split("\n")
    n=len(lines); step=0.33
    for i,l in enumerate(lines):
        ax.text(cx,cy+(n-1)*step/2-i*step,l,ha="center",va="center",fontsize=20,fontweight="bold" if (i==0 and bold_first) else "normal")
def arrow(x1,y1,x2,y2,**kw):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=22,lw=2.2,color="#333",shrinkA=0,shrinkB=0,**kw))
yt=Hi*0.64
bw,bh=2.25,1.55
cx=[1.3,3.95,6.75,9.55,12.65]
box(cx[0],yt,bw,bh,"Prompt\nmeter + theme")
box(cx[1],yt,bw,bh,"LLM\nGemini 3.5\nFlash-Lite")
box(cx[2],yt,bw+0.2,bh,"Scanner\nverse to laghu/\nguru pattern")
# decision diamond
dw,dh=2.7,2.0
ax.add_patch(Polygon([(cx[3]-dw/2,yt),(cx[3],yt+dh/2),(cx[3]+dw/2,yt),(cx[3],yt-dh/2)],closed=True,fc="#FFF4DC",ec=ORANGE,lw=2))
ax.text(cx[3],yt+0.17,"Matches",ha="center",va="center",fontsize=20,fontweight="bold"); ax.text(cx[3],yt-0.17,"the meter?",ha="center",va="center",fontsize=20,fontweight="bold")
box(cx[4],yt,bw,bh,"Accept\nthe verse",fc="#E3F4E8",ec="#2E8B57")
arrow(cx[0]+bw/2,yt,cx[1]-bw/2,yt); arrow(cx[1]+bw/2,yt,cx[2]-bw/2-0.1,yt); arrow(cx[2]+bw/2+0.1,yt,cx[3]-dw/2,yt); arrow(cx[3]+dw/2,yt,cx[4]-bw/2,yt)
ax.text((cx[3]+dw/2+cx[4]-bw/2)/2,yt+0.28,"Yes",ha="center",fontsize=20,fontweight="bold",color="#2E8B57")
yb=Hi*0.17
box(cx[3],yb,3.9,0.95,"Retry (up to 4 attempts)",fc="#FBE9E1",ec=VERM,bold_first=False)
arrow(cx[3],yt-dh/2,cx[3],yb+0.475)
ax.text(cx[3]+0.18,(yt-dh/2+yb+0.475)/2,"No",fontsize=20,fontweight="bold",color=VERM,va="center")
ax.plot([cx[3]-1.95,cx[1]],[yb,yb],color="#333",lw=2.2,solid_capstyle="butt")
arrow(cx[1],yb,cx[1],yt-bh/2)
ax.text(cx[1]+0.15,Hi*0.36,"New sample",fontsize=18,color="#444",va="center")
save(f,"f1_pipeline")
print("ok")
