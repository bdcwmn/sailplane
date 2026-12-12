import math,array,sys
z,X0,X1,Y0,Y1=11,589,595,731,737
NPX=(X1-X0+1)*256; NPY=(Y1-Y0+1)*256
d=open(sys.argv[1],'rb').read()
n=2**z

def elev(px,py):
    o=(py*NPX+px)*3; return d[o]*256+d[o+1]+d[o+2]/256-32768
def sample(lat,lon):  # bilinear in global mercator pixels
    fx=((lon+180)/360*n - X0)*256 - .5
    r=math.radians(lat); fy=((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*n - Y0)*256 - .5
    i,j=int(fx),int(fy); tx,ty=fx-i,fy-j
    a,b,c,e=elev(i,j),elev(i+1,j),elev(i,j+1),elev(i+1,j+1)
    return (a+(b-a)*tx)*(1-ty)+(c+(e-c)*tx)*ty
LAT0,LON0=45.1031,-75.6282
MX=111320*math.cos(math.radians(LAT0)); MZ=110574
S=125; OX=-60000; OZ=-16000; NX=609; NZ=641
out=array.array('h')
mn,mx=1e9,-1e9
for j in range(NZ):
    zz=OZ+j*S
    for i in range(NX):
        xx=OX+i*S
        # average a 3x3 of samples ~42 m apart to anti-alias
        acc=0
        for a in (-42,0,42):
            for b in (-42,0,42):
                acc+=sample(LAT0+(zz+b)/MZ, LON0+(xx+a)/MX)
        h=acc/9; out.append(int(round(h))); mn=min(mn,h); mx=max(mx,h)
print('range',mn,mx)
out.tofile(open('heights.i16','wb'))
def at(lat,lon): return sample(lat,lon)
print('airfield',at(45.1031,-75.6282))
