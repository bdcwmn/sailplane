import struct,zlib,math,array,sys
bo='<'
def load(path,top):
  data=open(path,'rb').read()
  def u(fmt,o): return struct.unpack(bo+fmt,data[o:o+struct.calcsize(fmt)])
  off=u('I',4)[0]; ifds=[]
  while off:
      n=u('H',off)[0]; tags={}
      for e in range(n):
          p=off+2+e*12; tag,typ,cnt=u('HHI',p)
          sz={3:2,4:4}.get(typ,1)*cnt
          vo=p+8 if sz<=4 else u('I',p+8)[0]
          if typ in (3,4): tags[tag]=u(('H' if typ==3 else 'I')*cnt,vo)
      ifds.append(tags); off=u('I',off+2+n*12)[0]
  L=1; t=ifds[L]; W=t[256][0]; TW=t[322][0]; offs=t[324]; cnts=t[325]; tpr=math.ceil(W/TW)
  deg=3/W
  cache={}
  def tile(r,c):
      k=(r,c)
      if k not in cache:
          i=r*tpr+c; cache[k]=zlib.decompress(data[offs[i]:offs[i]+cnts[i]])
      return cache[k]
  def cls(lat,lon):
      row=int((top-lat)/deg); col=int((lon+78)/deg)
      return tile(row//TW,col//TW)[(row%TW)*TW+col%TW]

  return cls
cN=load(sys.argv[1],48); cS=load(sys.argv[2],45)
def cls(lat,lon): return cN(lat,lon) if lat>=45 else cS(lat,lon)
LAT0,LON0=45.1031,-75.6282
MX=111320*math.cos(math.radians(LAT0)); MZ=110574
S=125; OX=-60000; OZ=-16000; NX=609; NZ=641
out=bytearray(); hist={}
for j in range(NZ):
    for i in range(NX):
        cnt={}
        for a in (-50,-25,0,25,50):
            for b in (-50,-25,0,25,50):
                c=cls(LAT0+(OZ+j*S+b)/MZ, LON0+(OX+i*S+a)/MX); cnt[c]=cnt.get(c,0)+1
        m=max(cnt,key=cnt.get); out.append(m); hist[m]=hist.get(m,0)+1
open('landcover.u8','wb').write(out)
print(sorted(hist.items()))
