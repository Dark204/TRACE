from .shared import method
def renaming(tk,e,segment):
 if method(e)in ('<init>','<clinit>'):return None,'initializer'
 prefix=b'class Display {\n';blob=segment.encode()
 root=tk.parse(prefix+blob+b'\n}').root_node
 host=next((n for n in root.named_children if n.type=='class_declaration'),None)
 body=host.child_by_field_name('body')if host else None
 if not body:return None,'not_found'
 for n in body.named_children:
  if n.type!='method_declaration':continue
  j=n.child_by_field_name('name')
  if j and not j.is_missing and j.text.decode()==method(e):
   return j.start_byte-len(prefix),'renamed'
 return None,'not_found'
