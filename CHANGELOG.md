# 변경 이력 (Changelog)

이 문서는 프로젝트의 주요 변경 사항을 기록한다.

## [v0.3]

![스키마 개요](docs/schema_v0.3.jpg)

### Added
- 근무지 `WorkLocation` 클래스를 추가
- `WorkLocation`의 하위 클래스로 `CapitalAreaLocation`(수도권), `NonCapitalAreaLocation`(비수도권)을 정의
- 수도권/비수도권 클래스를 상호 배타(disjoint)로 선언하여 데이터 정합성을 강화

### Changed
- 인재(`Talent`)와 근무지를 `prefersWorkLocation` 관계로 연결
- 채용공고(`JobPosting`)와 근무지를 `hasWorkLocation` 관계로 연결

---

## [v0.2]

![스키마 개요](docs/schema_v0.2.jpg)

### Added
- 초기 안정 버전 온톨로지 스키마
- Seed TTL 및 이력서/채용공고 예제
- Neo4j(n10s) 기반 import/추론 파이프라인 스크립트
