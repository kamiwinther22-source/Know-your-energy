import re,os,sys,colorsys
SP=sys.argv[1]; REPO='/home/user/Know-your-energy/look-draft-green'
svg=open(REPO+'/assets/engraved-rings.svg').read()
# remove outer two rings and tick marks
svg=re.sub(r'<circle r="4(36|52)"[^>]*/>','',svg); svg=re.sub(r'<line [^>]*/>','',svg)
def grad(name,hexc):
    r,g,b=[int(hexc[i:i+2],16)/255 for i in (1,3,5)]
    mix=lambda c,t,a:tuple(x+(t-x)*a for x in c)
    c=(r,g,b); L=lambda t:'#%02x%02x%02x'%tuple(int(255*max(0,min(1,v))) for v in t)
    hi=mix(c,1,.85); mid=c; lo=mix(c,0,.45); 
    st=[(0,hi),(.14,mix(c,1,.35)),(.3,mid),(.38,lo),(.46,mid),(.6,hi),(.72,mix(c,1,.35)),(.82,lo),(1,mix(c,1,.35))]
    return '<linearGradient id="m_%s" x1="0" y1="0" x2="1" y2="1">%s</linearGradient>'%(name,''.join('<stop offset="%s" stop-color="%s"/>'%(o,L(cc)) for o,cc in st))
METALS={'gold':'#e8b73a','emerald':'#1fae6b','royal':'#2f5fe0','champagne':'#ecd7ad','steel':'#6f9ddb','bronze':'#cd8a4a','ice':'#a9dcf0','brass':'#e0b350'}
OPT={
 'A':dict(bg='radial-gradient(ellipse 100% 70% at 55% 30%,#0a4a47 0%,#053333 45%,#021b1d 100%)',txt='#ffffff',free='gold',rings=['sapphire','silver','copper','cyan','rose','silver']),
 'B':dict(bg='radial-gradient(ellipse 100% 70% at 55% 30%,#1593b5 0%,#0b5f86 50%,#0a2f5c 100%)',txt='#ffffff',free='rose',rings=['gold','silver','champagne','steel','brass','platinum']),
 'C':dict(bg='radial-gradient(ellipse 100% 70% at 55% 30%,#f0fafd 0%,#bfe6f0 50%,#8fcde0 100%)',txt='#0a2a5a',free='blue',rings=['bronze','royal','champagne','steel','brass','platinum']),
}
for k,o in OPT.items():
    d='%s/o/%s'%(SP,k); os.makedirs(d+'/m',exist_ok=True)
    s=svg; keys=['sapphire','silver','copper','cyan','rose','silver']  # original ring order
    ring_old=re.findall(r'<circle r="\d+" stroke="url\(#m_(\w+)\)"',s)
    defs='<defs>'+''.join(grad(n,METALS[n]) for n in set(o['rings']) if n in METALS)+'</defs>'
    i=[0]
    def rep(m): v=o['rings'][i[0]%6]; i[0]+=1; return m.group(0).replace('#m_'+m.group(1),'#m_'+v)
    s=re.sub(r'<circle r="\d+" stroke="url\(#m_(\w+)\)"',rep,s)
    s=s.replace('<defs>','<defs>'+''.join(grad(n,METALS[n]) for n in set(o['rings']) if n in METALS),1)
    open(d+'/m/rings.svg','w').write(s)
    css=open('%s/o/tpl.css'%SP).read().replace('@BG@',o['bg']).replace('@TXT@',o['txt']).replace('@BTN@',o['txt'] if o['txt']!='#ffffff' else '#0a3f3a' if k=='A' else '#0a3560')
    open(d+'/opt.css','w').write(css)
    js=open('%s/o/tpl.js'%SP).read().replace('@FREE@',o['free']).replace('@OPT@',k)
    open(d+'/opt.js','w').write(js)
