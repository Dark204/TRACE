from .producer import *
def nominees(v):
 direct={};typed={};echo={};contrast={};reverse={}
 if v and v['status']=='ok':
  j=v['request'];d=j['difference'];sources=j['sites'];host=j['host']
  for row in v['records']:
   e=row['method'];ret=any(a['kind']=='returned'for a in sources[e])
   direct[e]=True
   if ret and host.split(')')[-1]==e.split(')')[-1]:typed[e]=True
   if ret and row['equal']and row['last']:echo[e]=row['value']
   if not ret or (row['equal']and row['last']):
    val=matched(row['value'],d['actual'],d['expected'])
    opp=matched(row['value'],d['expected'],d['actual'])
    if val:contrast[e]=val
    if opp:reverse[e]=opp
 return dict(call=direct,declared=typed,copied=echo,exact=contrast,swap=reverse,producer={**echo,**contrast})
