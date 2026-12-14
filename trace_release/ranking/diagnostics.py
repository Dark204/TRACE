"""Single-trigger diagnostic direction, no label lookup or project identifiers."""
import re
from ..pointwise import PREFIX,SUFFIX
from .localcheck import stmt
from .obligation import bump
def polarity(q):
 if not q:return
 err=q.partition('Observed error:')[2].partition('Production stack:')[0].strip()
 x=re.search(r'(?i)\bexpected\s*(?:exception\s*:\s*([\w.$]+)|<([\w.$]+(?:Exception|Error))>)',err)
 if x:return 'missing',next(a for a in x.groups()if a)
 if re.search(r'(?i)\b(?:unexpected\s+(?:errors?|warnings?)\b|expected no (?:warnings?|errors?)\b)',err):return 'extra','diagnostic'
 if re.search(r'(?i)\bexpected (?:an? )?(?:warning|error)\b',err):return 'missing','diagnostic'
 if 'Assertion' in err and re.match(r'(?i)^\s*[\w.$]*(?:errors?|exceptions?|warnings?)\s*\(',stmt(q)):
  count=re.search(r'expected:\s*<(\d+)>\s+but was:\s*<(\d+)>',err)
  if count and count[1]!=count[2]:return ('missing' if int(count[1])>int(count[2]) else 'extra'),'diagnostic'
  if re.search(r'Assertion(?:Failed)?Error:\s*null\b',err):return 'missing','diagnostic'
def prompts(q,e,source):
 mode,sym=polarity(q)
 att={'missing':'The test requires rejection of this input. The required diagnostic was missing or replaced by a different exception. Find the implementation that wrongly permits the input to proceed without the required rejection.',
 'extra':'The test requires acceptance of this input. An unwanted diagnostic was emitted. Find the implementation that wrongly rejects the input instead of allowing it to proceed.',
 'neutral':'The test exercises this input. Determine whether this implementation is relevant to processing the input and diagnosing its validity.'}
 test=q.partition('Observed failure statement:')[0].strip()
 def text(m):
  return PREFIX+'<Instruct>: Decide whether this method implements the specific operation responsible for the behavior described in the query. A missing check inside the operation is possible. Merely forwarding or printing a message is insufficient.\n<Query>: '+test+'\nDiagnostic: '+sym+'\n'+att[m]+'\n<Document>: '+e+'\n'+source+SUFFIX
 return {k:text(m)for k,m in [('direct',mode),('reversed','extra' if mode=='missing' else 'missing'),('masked','neutral')]}
