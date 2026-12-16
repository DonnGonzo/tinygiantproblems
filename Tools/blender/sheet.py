import sys,glob
from PIL import Image
out,cols=sys.argv[1],int(sys.argv[2]);files=sys.argv[3:]
ims=[Image.open(f) for f in files];w,h=ims[0].size;s=.5
W,H=int(w*s),int(h*s);rows=(len(ims)+cols-1)//cols
sheet=Image.new('RGB',(W*cols,H*rows))
for i,im in enumerate(ims):sheet.paste(im.resize((W,H)),((i%cols)*W,(i//cols)*H))
sheet.save(out)
