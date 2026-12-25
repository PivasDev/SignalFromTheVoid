"""R-17 blockout. Coordinates are UE centimetres, Z up, yaw zero faces +X."""
# Floor rectangles. Each neighbouring pair must share a boundary at a doorway.
ROOMS = {
    "Control": (-300, 490, -350, 350, 320),
    "Link": (490, 1320, -110, 110, 264),
    "Archive": (1320, 2010, -350, 350, 320),
    "FeedA": (-100, 100, -550, -350, 264),
    "FeedB": (1460, 1660, -550, -350, 264),
    "Power": (-100, 1660, -830, -550, 282),
}
PANELS = [(449,160,153), (1984,-169,153)]
BREAKERS = [(260,-806,145), (1270,-806,145)]


def walls():
    """Oriented boundary segments without internal seams or closed passages."""
    def edges():
        for name, (x0,x1,y0,y1,h) in ROOMS.items():
            yield name, x0,y0,y1,h,180
            yield name, x1,y0,y1,h,0
            yield name, y0,x0,x1,h,-90
            yield name, y1,x0,x1,h,90
    for name, coord,start,end,h,yaw in edges():
        gaps = sorted((max(start,a),min(end,b)) for n,c,a,b,_,angle in edges()
                      if c==coord and abs(angle-yaw)==180 and b>start and a<end)
        for a,b in gaps+[(end,end)]:
            if a>start:
                x,y=coord,(start+a)/2
                if abs(yaw)==90:
                    x,y=y,x
                yield name,x,y,a-start,h,yaw
            start=b


if __name__ == "__main__":
    for x,y in ((0,0),(1560,0),(0,-670),(1560,-670)):
        assert any(a+55<x<b-55 and c+55<y<d-55 for a,b,c,d,_ in ROOMS.values())
    # Sum outer perimeter and inner service island from independent outlines.
    assert sum(s[3] for s in walls()) == sum((b-a+d-c)*2 for a,b,c,d,h in ROOMS.values()) - 2*(220*2+200*4)
    print("R17 loop OK", len(list(walls())), "wall sections")
