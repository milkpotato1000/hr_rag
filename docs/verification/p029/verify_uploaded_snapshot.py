"""Compare a completed UI upload job with the bundled synthetic PDF."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(ui, job_id, sample):
    job = json.loads((ui/'jobs'/f'{job_id}.json').read_text())
    assert job['kind'] == 'snapshot' and job['status'] == 'completed' and not job['dispatch_attempted']
    input_id, = job['request']['input_ids']
    upload = ui/'inputs'/f'{input_id}.pdf'
    doc = ui/'artifacts'/job_id/'result'/f'upload-{input_id}'
    hashes = {k: digest(p) for k, p in [('sample', sample), ('uploaded', upload), ('snapshot', doc/'original.pdf')]}
    assert len(set(hashes.values())) == 1
    raw = subprocess.check_output(['pdftotext','-raw',sample,'-']).decode('utf-8').split('\f')
    assert raw.pop() == '' and len(raw) == 23
    pages = sorted(doc.glob('page-*.txt'))
    assert len([p for p in pages if not p.name.endswith('-raw.txt')]) == len(raw)
    texts = []
    for n, expected in enumerate(raw, 1):
        text = (doc/f'page-{n}.txt').read_text()
        assert text.split() and re.search('[가-힣]', text) and '\ufffd' not in text
        assert ''.join(text.split()) == ''.join(expected.split()), n
        texts.append(text)
    excerpts = {1:'가상 HR 운영 규정집',12:'문의가 여러 날짜에 걸쳐 있으면 각각의 날짜와 관련 요청을 나누어 정리한다.',
                23:'TR-11 실제 일정과 사후 문의의 기록'}
    for page, excerpt in excerpts.items():
        assert excerpt in texts[page-1] and ''.join(excerpt.split()) in ''.join(raw[page-1].split())
    return dict(job=job_id,input_id=input_id,sha256=hashes,bytes=sample.stat().st_size,
                status=job['status'],dispatch_attempted=job['dispatch_attempted'],page_count=len(raw),
                blank_pages=[],all_pages_match_ignoring_whitespace=True,korean_on_every_page=True,
                replacement_character_count=0,excerpts=excerpts)


if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])),ensure_ascii=False,indent=2))
