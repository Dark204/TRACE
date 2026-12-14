from .extract_role import ast
def syntax(tk,code,e):
 z=ast(tk,code,e)
 z.update(temporary=0)
 if not z['ok']:return z
 raw=('class Holder {\n'+code+'\n}').encode()
 root=tk.parse(raw).root_node
 def kids(n):return [c for c in n.named_children if c.type not in ('line_comment','block_comment')]
 def exclude():return dict(ok=0,transparent=0,simple=0,local=0,invoked=[],temporary=0)
 if root.has_error or len(kids(root))!=1:return exclude()
 body=kids(root)[0].child_by_field_name('body')
 if not body or len(kids(body))!=1:return exclude()
 m=kids(body)[0]
 if m.type!='method_declaration':return exclude()
 st=kids(m.child_by_field_name('body'))
 if not z['simple']or len(st)!=2:return z
 first,last=st
 if first.type!='local_variable_declaration' or last.type not in ('return_statement','expression_statement'):return z
 binds=[n for n in kids(first)if n.type=='variable_declarator']
 if len(binds)!=1:return z
 v=binds[0].child_by_field_name('name');rhs=binds[0].child_by_field_name('value')
 if not v or not rhs or rhs.type!='method_invocation':return z
 if len(kids(last))!=1:return z
 invoke=kids(last)[0]
 if invoke.type!='method_invocation'or invoke.child_by_field_name('object'):return z
 args=kids(invoke.child_by_field_name('arguments'))
 if not args or args[0].type!='identifier'or args[0].text!=v.text:return z
 def visit(n):
  yield n
  for c in kids(n):yield from visit(c)
 if sum(n.type=='identifier'and n.text==v.text for n in visit(last))!=1:return z
 a=args[0];test=raw[:first.start_byte]+raw[first.end_byte:a.start_byte]+rhs.text+raw[a.end_byte:]
 sample=test[len(b'class Holder {\n'):-2].decode()
 if ast(tk,sample,e)['transparent']:z['temporary']=1
 return z
