from ..pointwise import PREFIX,SUFFIX
from .context_gate import name,norm
RULE=('A single failing Java test produced the observed value instead of the required value. '
'Does the Boolean method in the Document implement an eligibility condition that could wrongly allow the observed action or prevent the required action? '
'Use the condition and its actual use in a decision. Check for missing restrictions as well as incorrect restrictions. '
'Answer yes only for an explanation of this particular behavioral difference. A shared class or identifier is insufficient.')
def buildprompt(test,diff,doc,mode):
 a,b=diff['expected'],diff['actual']
 if mode=='swap':a,b=b,a
 if mode=='blind':a=b='[withheld]'
 return PREFIX+'<Instruct>: '+RULE+'\n<Query>: '+test+'\nRequired result: '+a+'\nObserved result: '+b+'\n<Document>: '+doc+SUFFIX
def display(e,code,k):
 parts=[]
 for host,sites in k['sites'].items():
  v=sites[0]
  parts.append('In '+name(host)+' when '+v['guard']+' then '+v['body']+(' else '+v['other'] if v['other']else ''))
 return 'Decision method '+e+'\n'+code+'\nUse of the result:\n'+'\n'.join(parts)
def contract(q):
 return q.partition('\nObserved error:')[0].strip()
