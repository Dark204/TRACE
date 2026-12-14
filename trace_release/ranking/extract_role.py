from .shared import method
def ast(tree,code,entity):
 blank=dict(ok=0,transparent=0,simple=0,local=0,invoked=[])
 if method(entity).startswith('<'):return blank
 root=tree.parse(('class Holder {\n'+code+'\n}').encode()).root_node
 def kids(n):return [c for c in n.named_children if c.type not in ('block_comment','line_comment')]
 cls=next((e for e in kids(root)if e.type=='class_declaration'),None)
 body=cls.child_by_field_name('body') if cls else None
 if not body:return blank
 functions=[m for m in kids(body)if m.type=='method_declaration'and m.child_by_field_name('name')and m.child_by_field_name('name').text.decode()==method(entity)]
 if len(functions)!=1:return blank
 b=functions[0].child_by_field_name('body')
 if not b or b.has_error:return blank
 def visit(n):
  if n.type in ('class_declaration','class_body','method_declaration','interface_declaration'):return
  yield n
  for c in kids(n):yield from visit(c)
 op=set('if_statement switch_label ternary_expression catch_clause while_statement do_statement for_statement enhanced_for_statement binary_expression unary_expression update_expression instanceof_expression cast_expression array_access assignment_expression throw_statement'.split())
 calls=[];local=0
 for n in visit(b):
  if n.type in op:local+=1
  if n.type=='return_statement'and kids(n)and (kids(n)[0].type in ('true','false','null','this') or kids(n)[0].type.endswith('_literal')):local+=1
  if n.type=='method_invocation':
   sym=n.child_by_field_name('name');args=n.child_by_field_name('arguments')
   if sym and args:calls.append([sym.text.decode(),len(kids(args))])
 simple=bool(calls)and local==0
 st=kids(b)
 def accept(n):
  if n.type in ('identifier','this','super','true','false','null','string_fragment')or n.type.endswith('_literal'):return True
  return n.type in ('field_access','parenthesized_expression','method_invocation','argument_list','type_arguments','type_identifier','scoped_type_identifier')and all(accept(c)for c in kids(n))
 transparent=(simple and len(st)==1 and st[0].type in ('return_statement','expression_statement')and len(kids(st[0]))==1 and kids(st[0])[0].type=='method_invocation'and accept(kids(st[0])[0]))
 return dict(ok=1,transparent=int(transparent),simple=int(simple),local=local,invoked=calls)
