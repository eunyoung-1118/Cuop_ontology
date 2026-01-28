import argparse
import json
from pathlib import Path
from datetime import datetime
from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
AUTH = ("neo4j", "neo4jtest")

IMPORT_ROOT = "file:///var/lib/neo4j/import"
SCHEMA = f"{IMPORT_ROOT}/sample.owl"
SEED   = f"{IMPORT_ROOT}/seed.ttl"

def run(driver, q, p=None):
    with driver.session() as s:
        return list(s.run(q, p or {}))

def import_rdf(driver, url, fmt):
    rows = run(driver, "CALL n10s.rdf.import.fetch($u,$f)", {"u": url, "f": fmt})
    return dict(rows[0]) if rows else {"_empty": True}

def save_json(name, payload):
    out = Path("outputs")
    out.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out / f"{name}_{ts}.json"
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"Saved: {path}")

def init_graph(driver):
    # drop existing graph config if present
    try:
        run(driver, "CALL n10s.graphconfig.drop()")
    except:
        pass

    # IMPORTANT: clear graph before init
    run(driver, "MATCH (n) DETACH DELETE n")

    run(driver, """
    CALL n10s.graphconfig.init({
      handleVocabUris: "SHORTEN",
      handleMultival: "ARRAY"
    })
    """)

    sch = import_rdf(driver, SCHEMA, "RDF/XML")
    sed = import_rdf(driver, SEED,   "Turtle")

    # init은 저장하지 않고 콘솔 요약만
    print("=== INIT SUMMARY ===")
    print(f"schema: status={sch.get('terminationStatus')} loaded={sch.get('triplesLoaded')} parsed={sch.get('triplesParsed')} info={sch.get('extraInfo')}")
    print(f"seed  : status={sed.get('terminationStatus')} loaded={sed.get('triplesLoaded')} parsed={sed.get('triplesParsed')} info={sed.get('extraInfo')}")

def import_resumes(driver, ids):
    ok, ko = 0, 0
    for i in ids:
        inst  = f"{IMPORT_ROOT}/resumes/resume_{i:03d}.ttl"
        delta = f"{IMPORT_ROOT}/inferences/resume_{i:03d}_delta.ttl"

        r1 = import_rdf(driver, inst, "Turtle")
        r2 = import_rdf(driver, delta, "Turtle")

        ok += (1 if r1.get("terminationStatus") == "OK" else 0)
        ok += (1 if r2.get("terminationStatus") == "OK" else 0)
        ko += (1 if r1.get("terminationStatus") == "KO" else 0)
        ko += (1 if r2.get("terminationStatus") == "KO" else 0)

    print("=== RESUME IMPORT SUMMARY ===")
    print(f"count={len(ids)} (instance+delta each), OK={ok}, KO={ko}")

def import_jobs(driver, ids):
    ok, ko = 0, 0
    for i in ids:
        inst  = f"{IMPORT_ROOT}/jobpostings/jobposting_{i:03d}.ttl"
        delta = f"{IMPORT_ROOT}/inferences/jobposting_{i:03d}_delta.ttl"

        r1 = import_rdf(driver, inst, "Turtle")
        r2 = import_rdf(driver, delta, "Turtle")

        ok += (1 if r1.get("terminationStatus") == "OK" else 0)
        ok += (1 if r2.get("terminationStatus") == "OK" else 0)
        ko += (1 if r1.get("terminationStatus") == "KO" else 0)
        ko += (1 if r2.get("terminationStatus") == "KO" else 0)

    print("=== JOBPOSTING IMPORT SUMMARY ===")
    print(f"count={len(ids)} (instance+delta each), OK={ok}, KO={ko}")

def run_query_topk(driver, topk: int):
    """
    return format (최종 저장 포맷):
    {
      "generated_at": "...",
      "topk": 10,
      "recommendations": [
        {
          "jobPostingUri": "...",
          "candidates": [
            {"talentUri": "...", "score": 12.3, "locScore": 10, ...},
            ...
          ]
        },
        ...
      ]
    }
    """
    rows = run(driver, """
    MATCH (jp:ns0__JobPosting)-[:ns0__hasWorkLocation]->(jpLoc)
    WHERE jpLoc:ns0__CapitalAreaLocation OR jpLoc:ns0__NonCapitalAreaLocation

    MATCH (jp)-[:ns0__belongsToJobFamily]->(jf:ns0__JobFamily)

    OPTIONAL MATCH (jf)-[:ns0__needsSkill]->(reqSkill:ns0__Skill)
    OPTIONAL MATCH (jf)-[:ns0__needsSkill]->(:ns0__Skill)
                -[:ns0__indicatesCompetency]->(reqComp:ns0__Competency)

    WITH jp, jpLoc,
        collect(DISTINCT reqSkill) AS reqSkills,
        collect(DISTINCT reqComp)  AS reqComps

    MATCH (t:ns0__Talent)-[:ns0__prefersWorkLocation]->(tLoc)
    WHERE tLoc:ns0__CapitalAreaLocation OR tLoc:ns0__NonCapitalAreaLocation

    OPTIONAL MATCH (t)-[:ns0__hasSkill]->(tSkill:ns0__Skill)
    OPTIONAL MATCH (t)-[:ns0__hasSkill]->(:ns0__Skill)
                -[:ns0__indicatesCompetency]->(tComp:ns0__Competency)

    WITH jp, jpLoc, reqSkills, reqComps,
        t, tLoc,
        collect(DISTINCT tSkill) AS tSkills,
        collect(DISTINCT tComp)  AS tComps

    WITH jp, jpLoc, reqSkills, reqComps, t, tLoc, tSkills, tComps,
        CASE
        WHEN tLoc = jpLoc THEN 10
        WHEN (tLoc:ns0__CapitalAreaLocation AND jpLoc:ns0__CapitalAreaLocation)
            OR (tLoc:ns0__NonCapitalAreaLocation AND jpLoc:ns0__NonCapitalAreaLocation)
        THEN 6
        ELSE 0
        END AS locScore

    WITH jp, t, locScore, reqSkills, reqComps, tSkills, tComps,
        [s IN reqSkills WHERE s IN tSkills] AS matchedSkills

    WITH jp, t, locScore, reqSkills, reqComps, tComps, matchedSkills,
        CASE
        WHEN size(reqSkills) = 0 THEN 0.0
        ELSE toFloat(size(matchedSkills)) / size(reqSkills)
        END AS skillRatio

    WITH jp, t, locScore, reqSkills, reqComps, tComps, matchedSkills,
        (skillRatio * 40.0) AS skillScore

    WITH jp, t, locScore, skillScore, reqSkills, matchedSkills, reqComps, tComps,
        [c IN reqComps WHERE c IN tComps] AS matchedComps

    WITH jp, t, locScore, skillScore, reqSkills, matchedSkills, reqComps, matchedComps,
        CASE
        WHEN size(reqComps) = 0 THEN 0.0
        ELSE toFloat(size(matchedComps)) / size(reqComps)
        END AS compRatio

    WITH jp, t,
        locScore,
        skillScore,
        (compRatio * 20.0) AS compScore,
        reqSkills, matchedSkills, reqComps, matchedComps

    WITH jp,
        collect({
            talentUri: t.uri,
            score: (locScore + skillScore + compScore),
            locScore: locScore,
            skillScore: skillScore,
            compScore: compScore,
            matchedSkillCount: size(matchedSkills),
            requiredSkillCount: size(reqSkills),
            matchedCompCount: size(matchedComps),
            requiredCompCount: size(reqComps)
        }) AS candidates
    WITH jp, candidates
    UNWIND candidates AS c
    WITH jp, c
    ORDER BY jp.uri, c.score DESC
    WITH jp, collect(c) AS sorted
    RETURN jp.uri AS jobPostingUri,
           sorted[0..$topk] AS candidates
    ORDER BY jobPostingUri;
    """, {"topk": topk})

    recs = [{"jobPostingUri": r["jobPostingUri"], "candidates": r["candidates"]} for r in rows]
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "topk": topk,
        "recommendations": recs
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true", help="init schema + seed (no json output)")
    parser.add_argument("--resume", type=str, help="resume ids: 1,2,3")
    parser.add_argument("--job", type=str, help="jobposting ids: 1,2,3")
    parser.add_argument("--query", action="store_true", help="save ONLY jobposting->talent recommendations json")
    parser.add_argument("--topk", type=int, default=10, help="top-k candidates per jobposting (default: 10)")
    args = parser.parse_args()

    # init은 단독 실행 (실수 방지)
    if args.init and (args.resume or args.job or args.query):
        raise SystemExit("ERROR: --init은 단독으로만 실행하세요. (예: python run_pipeline.py --init)")

    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        if args.init:
            init_graph(driver)
            raise SystemExit(0)

        did_anything = False

        if args.resume:
            ids = [int(x.strip()) for x in args.resume.split(",") if x.strip()]
            import_resumes(driver, ids)
            did_anything = True

        if args.job:
            ids = [int(x.strip()) for x in args.job.split(",") if x.strip()]
            import_jobs(driver, ids)
            did_anything = True

        if args.query:
            payload = run_query_topk(driver, args.topk)
            # ✅ query일 때만 파일 저장
            save_json("recommendations", payload)
            did_anything = True
        else:
            print("No query executed. JSON output skipped.")

        if not did_anything:
            raise SystemExit("ERROR: 실행할 작업이 없습니다. (--resume / --job / --query 중 하나를 지정하세요)")
