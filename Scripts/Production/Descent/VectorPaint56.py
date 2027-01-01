"""Build the 4 x 4 coating atlas for the receiver. Run once with NumPy and Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from VectorArt56 import COATS

OUT = Path(__file__).resolve().parents[3] / 'Saved/Descent56/Vector'
SIZE = 512
RNG = np.random.default_rng(47117)


def grain(span):
    src = Image.fromarray(RNG.normal(0, 1, (span, span)).astype(np.float32))
    return np.array(src.resize((SIZE, SIZE), Image.Resampling.BICUBIC))


def scratches(count, long):
    src = Image.new("L", (SIZE, SIZE))
    lines = ImageDraw.Draw(src)
    for _ in range(count):
        x, y = RNG.integers(0, SIZE, 2)
        dx, dy = RNG.normal(0., [long, long*.34])
        lines.line((x,y,x+dx,y+dy), fill=int(RNG.integers(26,230)), width=1)
    return np.asarray(src.filter(ImageFilter.GaussianBlur(.52)))/255.


def maps(finish, tint, roughness, metallic):
    # Object-space finish reads fine at close range. Keep deformed side grips
    # quieter than the knurled wheel and the pressed faceplate.
    y,x = np.mgrid[0:SIZE,0:SIZE]/SIZE
    rgb = np.array(list(bytes.fromhex(tint)), dtype=float)/255
    fine = grain(SIZE)
    mill = grain(164)
    spot = grain(49)
    stain = grain(11)
    nick = scratches(520 if finish in ('Panel','Hammertone','Pewter','Knurl') else 110, 22)
    if metallic > .6:
        mill = mill*.54 + RNG.normal(0.,.61,(SIZE,1))
    edge = np.clip((np.maximum(abs(x-.5),abs(y-.5))-.386)*19 + .18*spot,0,1)
    wear = np.clip(nick*.38 + edge*edge*np.maximum(0, spot+stain*.38-1.10),0,1)
    if finish not in ('Panel','Hammertone','Lacquer','Bakelite','Safety','Knurl'):
        wear *= .09
    if finish == 'Knurl':
        mill += 1.02*np.sin((x+y)*np.pi*89)*np.sin((x-y)*np.pi*89)
    if finish == 'Hammertone':
        mill += .61*spot
    if finish in ('Terminal','Scale','Cream','Ink'):
        mill *= .15
        fine *= .40
    base = rgb[None,None,:]*(1+(.043*fine+.027*mill+.019*spot+.027*stain)[...,None])
    color = base*(1-wear[...,None]) + np.array([.51,.49,.45])*wear[...,None]
    rough = roughness+fine*.036+mill*.041+spot*.016+stain*.033-.12*wear
    metal = metallic+(1-metallic)*wear*.78
    ao = .987-.13*nick-.019*abs(spot)
    height = .077*mill+.018*fine-.16*nick-.22*wear
    gy,gx = np.gradient(height)
    # Image-space down corresponds to DirectX normal green.
    normal = np.stack((-gx,-gy,np.ones_like(gx)),axis=2)
    normal /= np.linalg.norm(normal,axis=2)[...,None]
    return {'BC':color, 'N':normal*.5+.5, 'ORM':np.stack((ao,rough,metal),axis=2)}


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    atlas = {name:Image.new('RGB',(SIZE*4,SIZE*4)) for name in ('BC','N','ORM')}
    for index,(key,finish) in enumerate(COATS.items()):
        for layer,data in maps(key,*finish).items():
            image = Image.fromarray(np.uint8(np.rint(np.clip(data,0.,1.)*255)))
            atlas[layer].paste(image,((index%4)*SIZE,(index//4)*SIZE))
    for key,image in atlas.items():
        image.save(OUT/('T_Vector_'+key+'.png'), compress_level=5)
    print('D-17:',len(COATS),'finishes,',len(atlas),'maps',image.size)


if __name__ == '__main__':
    main()
