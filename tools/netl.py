import sx
def load(path, keep_slash=False):
    t=sx.parse(open(path).read())
    comps={}
    for c in sx.find(sx.find(t,'components')[0],'comp'):
        ref=sx.find(c,'ref')[0][1]
        ts=sx.find(c,'tstamps'); comps[ref]=dict(value=sx.find(c,'value')[0][1], fp=sx.find(c,'footprint')[0][1], uuid=(ts[0][1] if ts else ''))
    nets={}
    for n in sx.find(sx.find(t,'nets')[0],'net'):
        nm=sx.find(n,'name')[0][1]
        if not keep_slash: nm=nm.lstrip('/')
        nets[nm]=[(sx.find(nd,'ref')[0][1],sx.find(nd,'pin')[0][1]) for nd in sx.find(n,'node')]
    return comps,nets
