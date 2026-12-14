from .origin import *
def conditional(src):
 m=method_node(src)
 if m is None or m.has_error or field(m,'body')is None:return False
 return sum(n.type=='return_statement'for n in walk(field(m,'body')))>=2
def pass_through(arg):
 while arg.type in ('cast_expression','parenthesized_expression'):
  if arg.type=='cast_expression':
   if field(arg,'type').type in ('integral_type','floating_point_type','boolean_type'):return ''
   arg=field(arg,'value')
  else:arg=kids(arg)[0]if kids(arg)else None
  if arg is None:return ''
 return tex(arg)if arg.type=='identifier'else ''
def untouched(src,e):
 n=method_node(src)
 if not n or n.has_error or not field(n,'body'):return False
 params={tex(field(b,'name'))for b in kids(field(n,'parameters'))if b.type=='formal_parameter'}
 mutated=set()
 used=[]
 for v in walk(field(n,'body')):
  if v.type=='assignment_expression':mutated.add(tex(field(v,'left')))
  if v.type=='update_expression':mutated.update(tex(y)for y in kids(v))
  if v.type!='method_invocation'or tex(field(v,'name'))!=name(e):continue
  args=kids(field(v,'arguments'))
  if len(args)!=argc(e):continue
  u=v.parent
  while u and u.type in ('cast_expression','parenthesized_expression'):u=u.parent
  used.append(bool(args)and u is not None and u.type=='return_statement'and all(pass_through(a)in (params-mutated) for a in args))
 return bool(used)and all(used)
