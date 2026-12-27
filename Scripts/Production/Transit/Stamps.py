"""Static apparatus graduations, safety pictograms and enamel faces.
Numbered plates are replaceable and never used to transmit gameplay clues.
"""
import json
import os
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parents[3]/'Saved/Transit01/Textures'
faces={}
W=2048
PAPER='#d2c8a2'
PALE='#e3dbbe'
INK='#232b26'
GREEN='#253e39'
RED='#8e3727'
YELLOW='#e1ad46'
SLATE='#343d3c'
FONT=Path(os.getenv('TRANSIT_FONTS','C:/Windows/Fonts'))


def markings():
    img=Image.new('RGB',(W,W),'#504b40')
    d=ImageDraw.Draw(img)
    ox=oy=0
    def plate(name,x,y,w,h,color,border=None,m=11):
        nonlocal ox,oy
        ox,oy=x,y
        faces[name]=(x+4,y+4,w-8,h-8)
        d.rectangle((x,y,x+w-1,y+h-1),fill=color)
        if border:
            d.rounded_rectangle((x+m,y+m,x+w-m,y+h-m),radius=m*.45,outline=border,width=4)
    def text(x,y,s,size,color=INK,mono=False):
        font=ImageFont.truetype(str(FONT/('DejaVuSansMono-Bold.ttf' if mono else 'DejaVuSansCondensed-Bold.ttf')),size)
        d.text((ox+x,oy+y),s,fill=color,font=font,anchor='mm')
    def line(x,y,X,Y,color=INK,t=3):
        d.line((ox+x,oy+y,ox+X,oy+Y),fill=color,width=t)
    def radius(x,y,r,c=INK,t=3,fill=None):
        d.ellipse((ox+x-r,oy+y-r,ox+x+r,oy+y+r),outline=c,width=t,fill=fill)
    def poly(points,color):
        d.polygon([(ox+x,oy+y) for x,y in points],color)
    def arrow(x,y,s,color):
        poly([(x+i*s,y+j*s) for i,j in [(0,-.16),(.72,-.16),(.72,-.45),(1.26,0),(.72,.45),(.72,.16),(0,.16)]],color)
    def bolt(x,y,s,c):
        poly([(x+i*s,y+j*s) for i,j in [(.09,-.68),(-.34,.09),(.005,.025),(-.11,.67),(.37,-.18),(.02,-.11),(.35,-.68)]],c)
    # Keep numbers and engineering symbols on the baked substrate. The three larger
    # navigational legends have independent text meshes built from FText in the lab.
    plate('Power',0,0,1024,256,GREEN,PALE)
    text(157,119,'04',177,PALE)
    line(306,27,306,229,PALE,5)
    bolt(916,129,113,YELLOW)
    plate('Exit',1024,0,1024,256,'#344442',PALE)
    arrow(811,128,121,PALE)
    line(758,27,758,229,PALE,5)
    plate('Caution',0,256,512,448,YELLOW)
    poly([(255,19),(500,423),(12,423)],INK)
    poly([(255,60),(463,402),(49,402)],YELLOW)
    bolt(244,268,180,INK)
    plate('Arrow',512,256,512,192,'#953321',PAPER)
    text(137,91,'03',136,PALE)
    arrow(278,98,147,PALE)
    plate('Digits',512,448,512,256,SLATE,PAPER)
    text(254,119,'04',228,PALE,True)
    plate('Sector',1024,256,1024,256,'#333329',PAPER)
    text(853,121,'02',190,PAPER)
    line(709,28,709,230,PAPER,4)
    for j,(colr,ink,t) in enumerate(((RED,PALE,'2 / 6'),('#c6b371',INK,'T — 4'),(GREEN,PAPER,'2 A'),('#33332f',PAPER,'1 B'))):
        plate('Box'+str(j),1024+256*j,512,256,192,colr,ink)
        text(128,91,t,62,ink,True)
    for j,(unit,count) in enumerate([('MPa',6),('A',10),('V',5)]):
        plate('Meter'+str(j),512*j,704,512,512,'#d4c8a3' if j!=2 else '#c1c0ab')
        def pos(r,i):
            a=math.radians(i)
            return 256+math.sin(a)*r,256-math.cos(a)*r
        radius(256,256,238,'#a09678',4)
        start=115 if j==0 else 69
        if j==0:
            d.arc((ox+33,oy+33,ox+479,oy+479),-5,31,fill=RED,width=14)
        for k in range(count*10+1):
            angle=k*2*start/(count*10)-start
            line(*pos(183 if k%10==0 else 194 if k%5==0 else 207,angle),*pos(219,angle),INK,6 if k%5==0 else 3)
            if k%10==0: text(*pos(158,angle),str(k//10 if not j else k*(1 if j==1 else 5)),31 if j!=2 else 29,INK,True)
        text(256,315,unit,61)
        text(256,383,['0.6 · 16','~ 50','~ 50'][j],26,INK,True)
        line(175,357,336,357)
        radius(256,256,12,RED)
    plate('Fan',1536,704,512,512,'#242724')
    for row in range(28):
        for i in range(28):
            radius(9+i*18+row%2*9,12+row*18,6,'#101413',1,'#0d100d')
    plate('Circuit',0,1216,704,832,'#cbbf9b',INK)
    text(352,58,'04  /  380 V',56,INK,True)
    for i in range(3):
        line(36,123+i*26,662,123+i*26,RED if i==0 else INK,6)
    for i in range(6):
        x=91+i*104
        line(x,123+i%3*26,x,255)
        line(x,255,x+23,301)
        line(x,302,x,687)
        for y in (255,302,365,603):
            radius(x,y,7,INK,4,INK)
        for y in (422,446):
            radius(x,y,23,INK,4,'#cbbf9b')
        for y in (492,562):
            line(x-13,y,x+13,y)
        for dx in (-13,13):
            line(x+dx,492,x+dx,562)
        line(x-16,671,x+16,671,INK,5)
        line(x-12,678,x+12,678,INK,4)
        text(x,727,str(i+1).zfill(2),42,RED,True)
    line(38,761,665,761)
    text(363,787,'77 / 02       14  VIII  1984',20,INK,True)
    plate('Hazard',704,1216,1024,160,'#272726')
    for i in range(-1,7):
        x=160*i
        for yy in range(160):
            x0=max(x-yy*.8+92,0)
            x1=min(x-yy*.8+166,1023)
            if x1>=x0: line(x0,yy,x1,yy,'#c89b45',1)
    plate('Spec',704,1376,640,304,'#ad9d77',INK)
    text(201,75,'№ 2057',65,INK,True)
    text(492,74,'IV  88',41,INK,True)
    for yy in (133,200): line(43,yy,595,yy)
    text(326,162,'380 V        50 Hz       2.4 kW',27,INK,True)
    text(321,242,'II  /  04     —     12 / 8',32,INK,True)
    plate('Radio',1344,1376,384,304,SLATE,PAPER)
    for i in range(31):
        a=math.radians((i-15)*6)
        def p(r): return 192+math.sin(a)*r,209-math.cos(a)*r
        line(*p(118 if not i%5 else 99),*p(139),PAPER,4)
    text(191,239,'0    1',36,PAPER,True)
    for j in range(4):
        plate('Serial'+str(j),704+j*256,1680,256,184,'#c3b796',INK)
        text(127,88,['01','02','03','04'][j],127,INK,True)
        plate('Strip'+str(j),704+j*256,1864,256,184,'#433731',PAPER)
        text(127,90,['A','B','III','IV'][j],98,PAPER)
    plate('Band',1728,1216,320,832,'#8c3022')
    for k in (25,790): line(12,k,306,k,PAPER,13)
    for y in (122,331,540): arrow(53,y,170,PAPER)
    (OUT/'Faces.json').write_text(json.dumps(faces,indent=2))
    return np.asarray(img,'f')
