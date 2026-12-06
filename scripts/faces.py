#!/usr/bin/env python3
"""Draws the Cat and the Pixel robot: every frame of both faces, 256 by 256, as the add-on ships them.
Usage: faces.py OUT_DIR [robot] [cat]   (writes OUT_DIR/robot and OUT_DIR/cat; needs Pillow)"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
S=1200; O=256; TAU=2*math.pi
out=sys.argv[1]
def save(theme,ph,i,im):
    d=f"{out}/{theme}"; os.makedirs(d,exist_ok=True)
    im=im.resize((O,O),Image.LANCZOS)
    if theme=="cat": im=im.quantize(255,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE)
    im.save(f"{d}/{ph}_{i}.png",optimize=True)
def glow(im,r,k=0.9):
    g=im.filter(ImageFilter.GaussianBlur(r))
    a=g.getchannel("A").point(lambda v:int(min(255,v*k)))
    g.putalpha(a)
    return Image.alpha_composite(g,im)
def blink(i,at): return {0:.45,1:.05,2:.05,3:.45}.get(i-at,1)

# ---------- Pixel robot ----------
N=20; C=S//N
def robot(cells,col,dim=True):
    im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    lit=Image.new("RGBA",(S,S),(0,0,0,0)); dl=ImageDraw.Draw(lit)
    for y in range(2,N-2):
        for x in range(2,N-2):
            v=cells.get((x,y),0)
            box=[x*C+7,y*C+7,(x+1)*C-7,(y+1)*C-7]
            if v>0: dl.rounded_rectangle(box,10,fill=col+(int(255*min(1,v)),))
            elif dim: d.rounded_rectangle(box,10,fill=col+(16,))
    return Image.alpha_composite(im,glow(lit,22,1.0))
def rect(c,x0,y0,w,h,v=1):
    for y in range(y0,y0+h):
        for x in range(x0,x0+w): c[(x,y)]=v
def reyes(c,dx=0,h=5,top=5):
    for x0 in (4,12): rect(c,x0+dx,top,4,h)
RC={"listening":(80,200,255),"thinking":(180,130,255),"replying":(90,255,170),"done":(255,210,90),"failed":(255,90,80)}
def gen_robot():
    T="robot"
    for i in range(8):
        c={}; dx=round(math.sin(TAU*i/8))
        if i==6: reyes(c,dx,1,8)
        else: reyes(c,dx,5 if (i//2)%2 else 6,5 if (i//2)%2 else 4)
        rect(c,8,14,4,1)
        s_=2+i*2; c[(s_,16)]=1; c[(max(2,s_-1),16)]=.4
        save(T,"listen",i,robot(c,RC["listening"]))
    ring=[(0,0),(1,0),(2,0),(3,0),(3,1),(3,2),(3,3),(2,3),(1,3),(0,3),(0,2),(0,1)]
    for i in range(12):
        c={}
        for x0 in (4,12):
            for k,(rx,ry) in enumerate(ring):
                age=(i-k)%12; c[(x0+rx,5+ry)]=[1,.75,.5,.3][age] if age<4 else .14
        for k in range(3): c[(8+2*k,14)]=1 if (i//4)%3==k else .25
        save(T,"think",i,robot(c,RC["thinking"]))
    for i in range(4):
        c={}
        if i==3: reyes(c,0,1,8)
        else: reyes(c)
        save(T,"reply",i,robot(c,RC["replying"]))
    shape=[.45,.8,.6,1,1,.6,.8,.45]
    for k in range(8):
        c={}; e=k/7
        for j,sv in enumerate(shape):
            h=round(3*e*sv)
            rect(c,6+j,14-h,1,2*h+1)
        save(T,"mouth",k,robot(c,RC["replying"],dim=False))
    for i in range(4):
        c={}
        for x0 in (4,12):
            for x,y in [(0,2),(1,1),(2,1),(3,2)]: c[(x0+x,6+y-(1 if i==1 else 0))]=1
        for x,y in [(5,13),(6,14),(7,15),(8,15),(9,15),(10,15),(11,15),(12,15),(13,14),(14,13)]: c[(x,y)]=1
        for k,(x,y) in enumerate([(3,3),(16,4),(2,11),(17,12)]):
            if i<3 and (i+k)%2==0: c[(x,y)]=1
        save(T,"done",i,robot(c,RC["done"]))
    for i in range(4):
        c={}
        for x0 in (4,12):
            for k in range(4): c[(x0+k,6+k)]=1; c[(x0+3-k,6+k)]=1
        for x,y in [(6,16),(7,15),(8,14),(9,14),(10,14),(11,14),(12,15),(13,16)]: c[(x,y)]=1
        save(T,"failed",i,robot(c,RC["failed"] if i!=1 else (150,50,45)))

# ---------- Cat ----------
def cat(p):
    g=lambda k,dv: p.get(k,dv)
    im=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    W=(255,250,240,255); PK=(255,150,170,255)
    if g("only","")=="mouth":
        mo=g("mouth",0)*110; nx,ny=600,735
        if mo>6:
            d.ellipse([nx-42-mo*.2,ny+78,nx+42+mo*.2,ny+78+mo*1.2],fill=(120,30,50,255),outline=W,width=13)
            if mo>40: d.ellipse([nx-26,ny+78+mo*.65,nx+26,ny+78+mo*1.12],fill=(255,130,150,255))
        return im
    look=g("look",(0,0)); op=g("open",1); pup=g("pupil",.45); happy=g("happy",0); sad=g("sad",0)
    iris=g("iris",(150,230,90))
    # ears
    for s,ea in ((-1,g("earL",0)),(1,g("earR",0))):
        bx=600+s*330; by=330
        a=math.radians(-90+s*(18+ea))
        tip=(bx+math.cos(a)*250, by+math.sin(a)*250)
        b1=(bx-95,by); b2=(bx+95,by)
        d.polygon([b1,tip,b2],fill=(255,250,240,60))
        m=((b1[0]+b2[0])/2,by-10)
        it=(m[0]+(tip[0]-m[0])*.62, m[1]+(tip[1]-m[1])*.62)
        d.polygon([(bx-50,by-8),it,(bx+50,by-8)],fill=PK[:3]+(200,))
        d.line([b1,tip,b2],fill=W,width=18,joint="curve")
    # eyes
    for s in (-1,1):
        cx=600+s*215+look[0]*60; cy=520+look[1]*45; rx=150; ry=125
        if happy>0.5:
            d.arc([cx-120,cy-70,cx+120,cy+110],200,340,fill=W,width=22)
            continue
        ryo=max(10,ry*op)
        lay=Image.new("RGBA",(S,S),(0,0,0,0)); dl=ImageDraw.Draw(lay)
        dl.ellipse([cx-rx,cy-ryo,cx+rx,cy+ryo],fill=iris+(255,))
        dl.ellipse([cx-rx*.7,cy-ryo*.7,cx+rx*.7,cy+ryo*.7],fill=tuple(min(255,int(v*1.15)) for v in iris)+(255,))
        pw=rx*(0.12+0.6*pup); px=cx+look[0]*35; py=cy+look[1]*25
        dl.ellipse([px-pw,py-ry*.92,px+pw,py+ry*.92],fill=(12,10,16,255))
        dl.ellipse([px-pw*0-70,py-78,px-pw*0-22,py-30],fill=(255,255,255,235))
        dl.ellipse([px+30,py+28,px+52,py+50],fill=(255,255,255,170))
        mask=Image.new("L",(S,S),0); dm=ImageDraw.Draw(mask)
        dm.ellipse([cx-rx,cy-ryo,cx+rx,cy+ryo],fill=255)
        lidline=None
        if sad>0:  # lid falling to the outer corner
            yo=cy-ryo+2*ryo*.55*sad; yi=cy-ryo+2*ryo*.12*sad
            yl,yr=(yo,yi) if s<0 else (yi,yo)
            dm.polygon([(cx-rx-5,cy-ryo-5),(cx+rx+5,cy-ryo-5),(cx+rx+5,yr),(cx-rx-5,yl)],fill=0)
            lidline=[(cx-rx-5,yl),(cx+rx+5,yr)]
        lid=g("lid",0)
        if lid>0:
            dm.rectangle([cx-rx-5,cy-ryo-5,cx+rx+5,cy-ryo+2*ryo*lid],fill=0)
            lidline=[(cx-rx-5,cy-ryo+2*ryo*lid),(cx+rx+5,cy-ryo+2*ryo*lid)]
        im.paste(lay,(0,0),mask)
        ol=Image.new("L",(S,S),0); ImageDraw.Draw(ol).ellipse([cx-rx,cy-ryo,cx+rx,cy+ryo],outline=255,width=12)
        if lidline:
            full=Image.new("L",(S,S),0); ImageDraw.Draw(full).ellipse([cx-rx,cy-ryo,cx+rx,cy+ryo],fill=255)
            ll=Image.new("L",(S,S),0); ImageDraw.Draw(ll).line(lidline,fill=255,width=14)
            ol=ImageChops.lighter(ImageChops.multiply(ol,mask.filter(ImageFilter.MaxFilter(13))),ImageChops.multiply(ll,full))
        else:
            ol=ImageChops.multiply(ol,mask.filter(ImageFilter.MaxFilter(13)))
        im.paste(Image.new("RGBA",(S,S),W),(0,0),ol)
    d=ImageDraw.Draw(im)
    # nose and mouth
    nx,ny=600+look[0]*20,735+look[1]*15
    d.polygon([(nx-42,ny-26),(nx+42,ny-26),(nx,ny+26)],fill=PK)
    mo=g("mouth",0)*110; sm=g("smile",1)
    d.line([(nx,ny+26),(nx,ny+62)],fill=W,width=13)
    if sm>=0:
        h=45*(.45+.55*sm)
        for s in (-1,1): d.arc([min(nx,nx+s*92),ny+62-h,max(nx,nx+s*92),ny+62+h],0,180,fill=W,width=13)
    if mo>6:
        d.ellipse([nx-42-mo*.2,ny+78,nx+42+mo*.2,ny+78+mo*1.2],fill=(120,30,50,255),outline=W,width=13)
        if mo>40: d.ellipse([nx-26,ny+78+mo*.65,nx+26,ny+78+mo*1.12],fill=(255,130,150,255))
    else:
        d.arc([nx-70,ny+62,nx+70,ny+150],200,340,fill=W,width=13)
    # whiskers
    wa=g("whisk",0)
    for s in (-1,1):
        for k,a in enumerate((-12,0,12)):
            ang=math.radians(a+wa*(1-k*.3)*(-1))
            x0=nx+s*150; y0=ny+25+k*22
            d.line([(x0,y0),(x0+s*math.cos(ang)*250,y0+math.sin(ang)*250*1)],fill=(255,250,240,210),width=8)
    im=glow(im,26,.55)
    t=g("tilt",0)
    if t: im=im.rotate(t,resample=Image.BICUBIC,center=(600,640))
    dy=g("bob",0)
    if dy: im=ImageChops.offset(im,0,int(dy))
    return im
def gen_cat():
    T="cat"
    for i in range(10):
        p=i/10; tw=max(0,math.sin(TAU*2*p))**4
        save(T,"listen",i,cat(dict(pupil=.8+.15*math.sin(TAU*2*p),open=.05 if i==7 else 1,tilt=5*math.sin(TAU*p),
            earL=16*tw if i<5 else 0,earR=16*tw if i>=5 else 0,look=(.15*math.sin(TAU*p),-.1),whisk=4*math.sin(TAU*2*p))))
    for i in range(10):
        p=i/10
        save(T,"think",i,cat(dict(pupil=.12,lid=.22,look=(.7*math.cos(TAU*p),-.55+.3*math.sin(TAU*p)),tilt=-4,
            earR=10*max(0,math.sin(TAU*2*p))**6,smile=.3,whisk=-6,iris=(190,160,255))))
    for i in range(6):
        p=i/6
        save(T,"reply",i,cat(dict(pupil=.5,open=.05 if i==4 else 1,whisk=5*math.sin(TAU*p))))
    for k in range(8):
        save(T,"mouth",k,cat(dict(only="mouth",mouth=k/7)))
    for i in range(5):
        hop=[-40,-55,-30,-8,0][i]
        save(T,"done",i,cat(dict(happy=1,smile=1,whisk=12,tilt=4,bob=hop,earL=-6,earR=6)))
    for i in range(5):
        k=(i+1)/5
        save(T,"failed",i,cat(dict(sad=k,pupil=.9,look=(0,.5*k),earL=40*k,earR=40*k,smile=-1,whisk=-14*k,tilt=-3*k,iris=(120,170,255))))
which=sys.argv[2:] or ["robot","cat"]
if "robot" in which: gen_robot()
if "cat" in which: gen_cat()
