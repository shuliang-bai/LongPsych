"""Draws the LongPsych logo (a cross-lagged panel diagram) as docs/logo.svg.
Icons: render at 1024 px, then save packaging/icon.icns, packaging/icon.ico and longpsych/assets/icon.png with Pillow."""
import math
cols=[252,512,772];rows=[372,652];r=60;gap=22;head=46;hw=24
def arrow(x1,y1,x2,y2,color,w):
    dx,dy=x2-x1,y2-y1;L=math.hypot(dx,dy);ux,uy=dx/L,dy/L
    sx,sy=x1+ux*(r+gap),y1+uy*(r+gap);tx,ty=x2-ux*(r+gap-4),y2-uy*(r+gap-4)
    bx,by=tx-ux*head,ty-uy*head;px,py=-uy,ux
    return (f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{bx+ux*4:.1f}" y2="{by+uy*4:.1f}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<polygon points="{tx:.1f},{ty:.1f} {bx+px*hw:.1f},{by+py*hw:.1f} {bx-px*hw:.1f},{by-py*hw:.1f}" fill="{color}" stroke="{color}" stroke-width="6" stroke-linejoin="round"/>')
parts=[]
for i in range(2):
    a,b=cols[i],cols[i+1]
    parts.append(arrow(a,rows[0],b,rows[1],'#f2b84b',24));parts.append(arrow(a,rows[1],b,rows[0],'#f2b84b',24))
for i in range(2):
    for y in rows:parts.append(arrow(cols[i],y,cols[i+1],y,'#ffffff',26))
nodes=''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff"/>' for x in cols for y in rows)
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2160a8"/><stop offset="1" stop-color="#0e2747"/></linearGradient></defs>
<rect x="64" y="64" width="896" height="896" rx="200" fill="url(#g)"/>
{''.join(parts)}{nodes}
</svg>'''
open(__import__('pathlib').Path(__file__).resolve().parents[1]/'docs'/'logo.svg','w').write(svg)
