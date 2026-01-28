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
├─ README.md
├─ CHANGELOG.md
├─ run_pipeline.py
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
├─ docs/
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
## 4. Neo4j (n10s) Import (CLI 기반)

Neo4j Browser에서 Cypher를 직접 실행하지 않고,  
`run_pipeline.py`를 통해 터미널 명령어로 import를 수행한다.  
모든 파일 경로는 **Neo4j 컨테이너 기준 절대경로**를 사용한다.

---

### 4.1 Neo4j 초기화 (schema + seed)

```
python run_pipeline.py --init
```

기존에 import 되어있는 그래프를 삭제한 뒤, n10s graph config 초기화, 스키마 owl 파일 import, 시드 ttl 파일 import를 진행한다.

### 4.2 Resume / JobPosting instance + inferred delta import
```
python run_pipeline.py --resume #,#,#
```

`/resumes/resume_#.ttl`과 `/inferences/resume_#_delta.ttl`을 import 한다.


```
python run_pipeline.py --job #,#,#
```
`/jobpostings/jobposting_#.ttl`과 `/inferences/jobposting_#_delta.ttl`을 import 한다.

### 4.3 인재 추천 쿼리 실행
```
python run_pipeline.py --query --topk 10
```

jobposting별 top-k 인재 추천 결과를 JSON으로 저장

> [!TIP]
> ### 4.2와 4.3 한번에 실행
> Resume / JobPosting import와 인재 추천 쿼리를 한 번에 실행할 수 있다.

>```
>python run_pipeline.py --resume #,#,# --job #,#,# --query --topk 10
>```
