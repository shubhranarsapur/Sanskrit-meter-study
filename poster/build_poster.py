from pptx import Presentation
from pptx.util import Mm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from layout import *
P=Presentation(); P.slide_width=Mm(W); P.slide_height=Mm(H)
sl=P.slides.add_slide(P.slide_layouts[6])
BLK=RGBColor(0,0,0)
def tb(x,y,w,h,paras,size=24,bold=False,italic=False,anchor=MSO_ANCHOR.TOP,align=PP_ALIGN.LEFT,space=0):
    t=sl.shapes.add_textbox(Mm(x),Mm(y),Mm(w),Mm(h)); tf=t.text_frame; tf.word_wrap=True
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.vertical_anchor=anchor
    for i,p in enumerate(paras):
        para=tf.paragraphs[0] if i==0 else tf.add_paragraph(); para.alignment=align
        if space and i: para.space_before=Pt(space)
        runs=p if isinstance(p,list) else [(p,bold)]
        for txt,b in runs:
            r=para.add_run(); r.text=txt; f=r.font; f.name="Arial"; f.size=Pt(size); f.bold=b; f.italic=italic; f.color.rgb=BLK
    return t
def rect(x,y,w,h,fill=None,line=None,lw=1):
    r=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE,Mm(x),Mm(y),Mm(w),Mm(h))
    if fill: r.fill.solid(); r.fill.fore_color.rgb=RGBColor.from_string(fill)
    else: r.fill.background()
    if line: r.line.color.rgb=RGBColor.from_string(line); r.line.width=Pt(lw)
    else: r.line.fill.background()
    return r
def hline(x,y,w,pt=1):
    l=sl.shapes.add_connector(1,Mm(x),Mm(y),Mm(x+w),Mm(y)); l.line.color.rgb=BLK; l.line.width=Pt(pt)
def pic(name,x,y,w): return sl.shapes.add_picture(f"figs/{name}.png",Mm(x),Mm(y),width=Mm(w))
def head(col,y,txt,span=1): tb(X[col],y,CW*span+10*(span-1),12,[txt],size=28,bold=True)
def body(col,y,h,paras,span=1,size=24): tb(X[col],y+13,CW*span+10*(span-1),h-13,paras,size=size,space=6)
def cap(col,y,txt,span=1): tb(X[col],y,CW*span+10*(span-1),CAP_H,[txt],size=18)

# colour border (placeholder colour) + title
rect(8,8,W-16,H-16,line=BORDER_COLOUR,lw=18)
tb(X[0],TITLE_Y,FULLW,TITLE_H,["CAN GENERATIVE AI FOLLOW FORMAL RULES? SANSKRIT VERSE METER AS A CHECKABLE TEST"],size=40,bold=True,anchor=MSO_ANCHOR.MIDDLE)
hline(X[0],DIV1_Y,FULLW,1)

# Row A
head(0,A_Y,"1 ABSTRACT"); body(0,A_Y,A_H+12,["Can generative AI follow a rule it cannot see? We test one model, Gemini 3.5 Flash-Lite, on Sanskrit verse, where metre (chandas) can be checked exactly. A scanner scores 300 requested verses in five metres and 30 quoted Gītā verses. One attempt gives a valid verse 42.0% of the time; four attempts, 88.0%."])
head(1,A_Y,"2 INTRODUCTION"); body(1,A_Y,A_H+12,["Sanskrit metre fixes the number of syllables in a line and which are heavy (guru) or light (laghu). A program can check it. Models read subword tokens, not syllables, so obeying metre is not guaranteed. We ask: does the model keep the metre, and does it quote real verses faithfully?"])
head(2,A_Y,"3 HYPOTHESES"); body(2,A_Y,A_H+12,[[("H1, H4 ",True),("Longer metres fail more: not supported (p = 0.83).",False)],[("H2 ",True),("Famous verses are quoted better: same direction, not significant (p = 0.074).",False)],[("H3 ",True),("A verifier loop helps: supported (42% to 88%).",False)]])

# Row B: pipeline (cols 1-2) + scansion (col 3)
RB=A_Y+A_H+16
head(0,RB,"4 METHOD")
pic("f1_pipeline",X[0],RB+14,360)
cap(0,RB+14+FIG_H+1,"Fig. 1  Each prompt asks for one verse in a named metre. The scanner accepts it or the model tries again, up to four attempts.",span=2)
pic("f2_scansion",X[2],RB+14,CW)
cap(2,RB+14+FIG_H+1,"Fig. 2  Scansion of Gītā 2.47. G is heavy, L is light.")
RC=RB+14+FIG_H+CAP_H+6
head(0,RC,"5 RESULTS")
for i,(n,c) in enumerate([("f3_validity","Fig. 3  Valid verses by metre, one attempt (95% CI)."),("f5_outcomes","Fig. 4  Valid, right length but wrong weights, or wrong length."),("f4_attempts","Fig. 5  Valid verse within k attempts (95% CI).")]):
    pic(n,X[i],RC+14,CW); cap(i,RC+14+FIG_H+1,c)
RD=RC+14+FIG_H+CAP_H+6
# Row D: method text | results text | quote fig
tb(X[0],RD,CW,12,["METHOD DETAILS"],size=28,bold=True)
tb(X[0],RD+13,CW,100,["300 metre prompts (5 metres × 15 themes × 4 samples) and 30 quote prompts (10 famous, 20 random Gītā verses). Model gemini-3.5-flash-lite, temperature 1.0. A syllable is heavy if its vowel is long, or it precedes anusvāra, visarga or two consonants. Text that is not verse is scored as written. Quote labels were drafted with AI assistance and verified by the author."],size=24)
tb(X[1],RD,CW,12,["KEY NUMBERS"],size=28,bold=True)
tb(X[1],RD+13,CW,100,[[("42.0% ",True),("valid on one attempt (CI 36.0–48.0).",False)],[("35–55% ",True),("across metres, no clear gap.",False)],[("59.3% ",True),("have the right syllable count; 70.8% of those are valid.",False)],[("24/30 ",True),("quotes correct in substance; none invented whole.",False)]],size=24,space=6)
pic("f6_quotes",X[2],RD+13,CW)
cap(2,RD+13+E_FIG_H+1,"Fig. 6  Quoted Gītā verses by outcome.")
RE=RD+13+E_FIG_H+CAP_H+8
head(0,RE,"6 CONCLUSION"); body(0,RE,H-RE,["Under our scoring, a scanner check lifts valid verses from 42% to 88% within four attempts, and the model did not invent a verse whole when quoting."])
head(1,RE,"7 LIMITS AND NEXT STEPS"); body(1,RE,H-RE,["One model, one text, 15 prompts per metre. The retry loop was simulated from stored samples. Results shift with the heavy-syllable rule (23.7% if stop plus liquid counts as light). Next: more models, a live loop."])
head(2,RE,"8 REFERENCES"); tb(X[2],RE+13,CW,60,["Wilson, E. B. (1927). J. Am. Stat. Assoc. 22.","Ji, Z. et al. (2023). Survey of hallucination in natural language generation. ACM Comput. Surv.","Sennrich, R. et al. (2016). Subword units. ACL.","Willard, B., Louf, R. (2023). Efficient guided generation. arXiv.","Hellwig, O. Digital Corpus of Sanskrit."],size=18,space=3)
# footer
tb(X[0],775,FULLW-20,10,["Project link: [PROJECT URL]"],size=24,italic=True)
hline(X[0],790,FULLW-35,1)
tb(X[0],794,CW,22,["[SAP ID] | [STUDENT NAME]","MENTOR: [MENTOR NAME]"],size=24)
tb(X[1],794,CW,22,["[COURSE / SUBJECT]"],size=24)
tb(X[2],794,CW-25,22,["[SCHOOL], NMIMS"],size=24)
rect(542,788,28,28,line="000000",lw=1); tb(542,798,28,8,["[QR]"],size=18,align=PP_ALIGN.CENTER)
P.save("poster_A1.pptx")
