# Ontology → Reasoning → Neo4j(n10s) Workflow

이 레포지토리는 OWL/TTL 기반으로 온톨로지를 구현, 이를 이용한 추론을 진행하고,  
추론 결과를 Neo4j에 적재한 뒤 쿼리 결과를 JSON 형태로 얻는 과정을 정리한다.

---

## 1. 준비물
- Java (ROBOT 실행용)
- ROBOT (`robot.jar`)
- Neo4j + n10s 플러그인 (Docker)

---

## 2. 파일 구조

예시:

```text
my-neo4j-n10s/
├─ docker-compose.yml
├─ robot.jar
├─ import/
│  ├─ sample.owl
│  ├─ seed.ttl
│  ├─ run_reasoning.ps1
│  ├─ make_inferred_delta.py
│  ├─ resumes/
│  │  ├─ resume_001.ttl
│  │  └─ resume_002.ttl
│  ├─ jobpostings/
│  │  ├─ jobposting_001.ttl
│  │  └─ jobposting_002.ttl
│  └─ inferences/
│     ├─ jobposting_001_delta.ttl
│     ├─ jobposting_002_delta.ttl
│     ├─ resume_001_delta.ttl
│     └─ resume_002_delta.ttl
└─ data/
```

## 3. ROBOT: merge → reason(HermiT) -> inferred delta(.ttl) 생성
아래 과정들을 한 번에 실행한다.
#### 1. Merge (schema + seed + instance TTL)
#### 2. Reasoning (HermiT)
#### 3. `reasoned.owl - merged.owl = inferred delta(.ttl)` 생성

### 3.1 Resume 입력 처리
```
.\import\run_reasoning.ps1 -Type resume -Id #
```
```
.\import\run_reasoning.ps1 -Type resume -Id #, #, #
```

실행 후 ```.\import\inferences\resume_#_delta.ttl``` 파일이 생성된다.

### 3.2 JobPosting 입력 처리
```
.\import\run_reasoning.ps1 -Type jobposting -Id #
```
```
.\import\run_reasoning.ps1 -Type jobposting -Id #, #, #
```

실행 후 ```.\import\inferences\jobposting_#_delta.ttl``` 파일이 생성된다.

---

## 4. Neo4j(n10s) Import (절대경로)

### 4.1 Neo4j 초기화 (전체 삭제)
```cypher
MATCH (n)
DETACH DELETE n;
```

### 4.2 n10s graph config 초기화
```cypher
CALL n10s.graphconfig.drop();
```

```cypher
CALL n10s.graphconfig.init({
handleVocabUris: "SHORTEN",
handleMultival: "ARRAY"
});
```

### 4.3 스키마 import
```cypher
CALL n10s.rdf.import.fetch(
"file:///var/lib/neo4j/import/sample.owl",
"RDF/XML"
);
```

### 4.4 seed import
```cypher
CALL n10s.rdf.import.fetch(
"file:///var/lib/neo4j/import/seed.ttl",
"Turtle"
);
```

### 4.5 instance import (resume_#, jobposting_#)
```cypher
CALL n10s.rdf.import.fetch(
  "file:///var/lib/neo4j/import/resumes/resume_#.ttl",
  "Turtle"
);
```

```cypher
CALL n10s.rdf.import.fetch(
  "file:///var/lib/neo4j/import/jobpostings/jobposting_#.ttl",
  "Turtle"
);
```

### 4.6 inferred delta import
추론된 부분들만 증분 업데이트가 가능하다.

```cypher
CALL n10s.rdf.import.fetch(
"file:///var/lib/neo4j/import/inferences/resume_#_delta.ttl",
"Turtle"
);
```

```cypher
CALL n10s.rdf.import.fetch(
"file:///var/lib/neo4j/import/inferences/jobposting_#_delta.ttl",
"Turtle"
);
```
