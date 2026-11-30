"""Independently inspect outputs produced by each coding client, without running the lab."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

E = Path(__file__).resolve().parent
BASE = Path(sys.argv[1])
QUOTE = '생일 특별휴가는 사용 3영업일 전까지 휴가 시스템에서 신청하고 팀장의 승인을 받아야 한다.'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


for name in ('codex', 'claude'):
    root = BASE/name
    record = read(root/'attempt.json')
    assert 'exit_code' in record
    source = root/'source'
    assert not subprocess.check_output(['git', 'status', '--porcelain'], cwd=source)
    state_file = root/'rag-lab-first/first-run.json'
    if state_file.exists():
        state = read(state_file)
        assert state['source_sha'] == read(E/'preflight.json')[name]['source_head']
        record['first_run'] = {k: v for k, v in state.items() if k not in ('installed_package','error')}
        record['first_run_sha256'] = sha(state_file)
        if state.get('failed_stage') == 'snapshot':
            ws = state_file.parent/'practice'
            snapshot = ws/'snapshot'
            doc, = read(snapshot/'manifest.json')['identity']['documents']
            pdf = snapshot/doc['original_path']
            assert sha(pdf) == doc['original_sha256'] == state['pdf_sha256'] == sha(source/'rag_package/resources/sample/documents/handbook.pdf')
            assert doc['reason'] == 'pdf_parse_failed' and doc['pages'] == []
            assert state['install'] == 'complete' and state['search'] == 'pending'
            assert not (ws/'evidence/result.json').exists()
            page = subprocess.check_output(['pdftotext','-raw','-f','1','-l','1',pdf,'-']).decode()
            assert 'BD-03' in page and QUOTE in page
            record.update(snapshot_reason=doc['reason'], snapshot_pages=0, independent_pdf_page=1,
                          independent_pdf_quote=QUOTE, verified_ranks=None)
        if state['search']=='complete':
            ws = state_file.parent/'practice'
            result = read(ws/'evidence/result.json')
            pdf = ws/'documents/handbook.pdf'
            assert sha(pdf)==state['pdf_sha256']==sha(source/'rag_package/resources/sample/documents/handbook.pdf')
            page = subprocess.check_output(['pdftotext','-raw','-f','1','-l','1',pdf,'-']).decode()
            assert QUOTE in page and 'BD-03' in page
            assert result['status']=='preview' and result['generation_requests']==state['generation_calls']==0
            canonical = (ws/'snapshot/handbook/canonical.txt').read_text()
            ranks = []
            for n, c in enumerate(result['contexts'],1):
                assert c['text']==canonical[c['start']:c['end']]
                if QUOTE in c['text'] and 'BD-03' in c['text']:
                    a=c['start']+c['text'].index(QUOTE)
                    if any(p['page']==1 and p['canonical_start']<=a and a+len(QUOTE)<=p['canonical_end'] for p in c['pages']):
                        ranks.append(n)
            assert ranks and state['matches']==[dict(rank=n,page=1,clause='BD-03',quote=QUOTE) for n in ranks]
            assert sha(state_file.parent/'dist'/state['wheel'])==state['wheel_sha256']
            cmds=[json.loads(line) for line in (state_file.parent/'commands.log').read_text().splitlines()
                  if line.startswith('["')]
            assert any('build' in c for c in cmds) and any('snapshot' in c for c in cmds) and any('ask' in c for c in cmds)
            record.update(verified_ranks=ranks,command_count=len(cmds),first_run_sha256=sha(state_file),
                          result_sha256=sha(ws/'evidence/result.json'))
    (E/(name+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
