"""Hierarchical area maps and explicit first-order path estimates for editor use."""
from collections import defaultdict
from math import dist
from .model import scalar


def survey(project,cid,layer,tiles=8,sheet=None,capacitance=None):
    from .layout import kdb,polygon
    from .design_ops import flatten_layout
    if not 2<=tiles<=24:
        raise ValueError('Choose two to 24 windows in each direction.')
    sheet=scalar(sheet) if sheet is not None else None
    capacitance=scalar(capacitance) if capacitance is not None else None
    if any(v is not None and v<=0 for v in (sheet,capacitance)):
        raise ValueError('Enter positive coefficients or leave them blank.')
    db=kdb()
    area=db.Region()
    bounds=None
    nets=defaultdict(lambda:[0.,0.,0])
    for shape in flatten_layout(project,cid):
        poly=polygon(shape)
        bounds=poly.bbox() if bounds is None else bounds+poly.bbox()
        if shape['layer']!=layer:
            continue
        area.insert(poly)
        if shape['kind']=='path' and shape.get('net'):
            points=shape['points']
            length=sum(dist(a,b) for a,b in zip(points,points[1:]))
            row=nets[shape['net']]
            row[0]+=length/1000
            row[1]+=length/shape['width']
            row[2]+=1
    if area.is_empty() or not bounds or bounds.width()<1 or bounds.height()<1:
        raise ValueError('The selected layer has no area in this cell hierarchy.')
    area.merge()
    tiles=min(tiles,bounds.width(),bounds.height())
    windows=[]
    for j in reversed(range(tiles)):
        y0=bounds.bottom+bounds.height()*j//tiles
        y1=bounds.bottom+bounds.height()*(j+1)//tiles
        for i in range(tiles):
            x0=bounds.left+bounds.width()*i//tiles
            x1=bounds.left+bounds.width()*(i+1)//tiles
            tile=db.Box(x0,y0,x1,y1)
            coverage=(area & db.Region(tile)).area()/((y1-y0)*(x1-x0))
            windows.append(dict(i=i,j=j,bounds=[x0,y0,x1,y1],density=coverage))
    paths=[dict(net=k,length=length,segments=count,squares=squares,
                ohms=None if sheet is None else squares*sheet,
                ff=None if capacitance is None else length*capacitance)
           for k,(length,squares,count) in nets.items()]
    paths.sort(key=lambda row:(-row['length'],row['net']))
    return dict(tiles=tiles,windows=windows,paths=paths,layer=layer,area_um2=area.area()/1e6,
                density=area.area()/(bounds.width()*bounds.height()))
