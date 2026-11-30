# Codex와 Claude Code의 규정집 첫 검색

공개 dev `1e2d093`의 동일한 복제본 두 곳에서 로그인된 CLI에 각각 한 번 요청했다. 실행 조건을 맞추기 위해 README 요청에 Python 3.11.15 실행 파일과 로컬 wheelhouse 경로를 지정했다.

| 제품 | 설치 | PDF 스냅샷 | BM25 순위·인용 |
| --- | --- | --- | --- |
| [Codex CLI 0.160.1](codex.json) | 완료 | pdf_parse_failed | 미실행 |
| [Claude Code 2.1.332](claude.json) | 완료 | pdf_parse_failed | 미실행 |

두 CLI는 정상 종료했지만 각각 생성한 first-run.json에는 설치 완료, 검색 대기, 실패 단계 snapshot이 기록됐다. 각 snapshot의 원본 해시는 배포 PDF와 일치했고 추출된 페이지는 0개였다. 별도로 원본 PDF 1쪽을 읽어 BD-03의 “생일 특별휴가는 사용 3영업일 전까지 휴가 시스템에서 신청하고 팀장의 승인을 받아야 한다.”를 확인했다. 이 인용은 독립 원문 검사 결과다.

Python 3.11에서 상대 디렉터리를 지정한 mkdtemp는 상대 경로를 반환한다. 설치 스크립트는 상대 출력 경로 snapshot을 지정하고 PDF 작업자는 작업 디렉터리를 site-packages로 바꾼 뒤 임시 입력과 출력의 상대 경로를 그대로 사용한다. 따라서 작업자가 다른 위치에서 파일을 찾는다. 같은 설치 환경에서 절대 위치로 연 PDF는 23쪽이었다.

코딩 도구 요청은 제품별 1회, RAG 모델 호출은 0회였다. [사전 점검](preflight.json)과 [산출물 검증 스크립트](verify.py)를 함께 보관한다.
