# 변경 이력 (Changelog)

이 문서는 프로젝트의 주요 변경 사항을 기록한다.

## [v0.3] 근무지 모델링과 역량 기반 추론을 위한 스키마 확장

![스키마 개요](docs/schema_v0.3.jpg)

### Added
- 근무지 `WorkLocation` 클래스 추가
- `WorkLocation`의 하위 클래스로 `CapitalAreaLocation`(수도권), `NonCapitalAreaLocation`(비수도권) 정의
- 수도권/비수도권 클래스를 상호 배타(disjoint)로 선언하여 데이터 정합성 강화

- 역량 `Competency` 클래스 추가
- 스킬이 시사하는 역량 `indicatesCompetency` 관계 추가

### Changed
- 인재(`Talent`)와 근무지를 `prefersWorkLocation` 관계로 연결
- 채용공고(`JobPosting`)와 근무지를 `hasWorkLocation` 관계로 연결

### Inference
- `Skill → Competency` 관계를 기반으로,  
  인재의 보유 스킬로부터 인재의 보유 역량을 추론할 수 있도록 스키마를 확장
- 직군이 요구하는 스킬로부터 채용공고의 요구 역량을 추론할 수 있도록 추론 체인을 확장

---

## [v0.2]

![스키마 개요](docs/schema_v0.2.jpg)

### Added
- 초기 안정 버전 온톨로지 스키마
- Seed TTL 및 이력서/채용공고 예제
- Neo4j(n10s) 기반 import/추론 파이프라인 스크립트
