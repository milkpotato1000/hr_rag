"""Trace one new UI answer to the P029 upload, and verify the preserved workspace."""
from pathlib import Path
import hashlib
import json
import sys

E = Path(__file__).resolve().parent
sys.path.insert(0,str(E.parent/'p032-s8'))
from control import read, write, transact

cfg = read(E/'setup.json')
ws = Path(cfg['practice'])
ui = ws/'.rag-runs/ui'
parent = read(E.parent/'p029/upload-snapshot.json')
jobs = [read(f) for f in (ui/'jobs').glob('*.json')]
snapshot, = [j for j in jobs if j['kind']=='snapshot']
build, = [j for j in jobs if j['kind']=='build']
preview, live = sorted((j for j in jobs if j['kind']=='ask'), key=lambda j:j['request']['execute'])
assert snapshot['id']==parent['job'] and snapshot['request']['input_ids']==[parent['input_id']]
assert build['request']['snapshot_id']==snapshot['artifact_ids'][0]==cfg['snapshot_id']
assert preview['request']['build_id']==live['request']['build_id']==build['artifact_ids'][0]
def result(j):
    return read(ui/'artifacts'/j['id']/'result/result.json')
before, after = result(preview), result(live)
assert not before['dispatch_attempted'] and after['dispatch_attempted'] and before['contexts']==after['contexts']
assert live['status']=='completed' and after['status']=='answered'
assert all(c['document_id']==cfg['document_id']=='upload-'+parent['input_id'] for c in after['contexts'])
src = ui/'artifacts'/snapshot['id']/'result'/cfg['document_id']
text = (src/'canonical.txt').read_text()
page = (src/'page-1.txt').read_text()
assert cfg['quote'] in page
assert after['question']==cfg['question'] and after['generation_requests']==1 and len(after['contexts'])==5
assert before['preview']['body']==after['preview']['body']
citations=after['answer']['citations']
for c in citations:
    assert c['document_id']==cfg['document_id'] and c['quote']==text[c['start']:c['end']]
    assert c['chunk_id'] in [r['chunk_id'] for r in after['contexts']]
assert any(cfg['quote'] in c['quote'] and c['start']<=page.index(cfg['quote']) and
           page.index(cfg['quote'])+len(cfg['quote'])<=c['end'] for c in citations)
assert '팀장' in after['answer']['answer']
original=Path(cfg['original'])
digests={str(f.relative_to(original)):hashlib.sha256(f.read_bytes()).hexdigest() for f in original.rglob('*') if f.is_file()}
assert digests==read(E/'original-hashes.json')
provider=after['provider_result']
assert provider['identity_verification']['status']=='verified' and provider['status']=='complete'
assert len(read(E/'ledger.json')['requests'])==1 and read(E/'first-observation.json')['unloaded_observed']
with transact(E/'ledger.json') as state:
    state.finish('first',True,True,True)
    state.s['status']='complete'
write(E/'review.json',dict(question=cfg['question'],answer=after['answer'],source_page=1,rule=cfg['quote'],
    original_files_preserved=len(digests),jobs=jobs,usage=provider['usage'],
    ranks_with_exact_rule=[i for i,c in enumerate(after['contexts'],1) if cfg['quote'] in c['text']],
    elapsed_ms=provider['elapsed_ms'],requests=1,replay_requests=0))
write(E/'live-result.json',after)
