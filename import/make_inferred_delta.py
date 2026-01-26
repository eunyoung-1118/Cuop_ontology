import os
import re
import argparse

from rdflib import Graph, Namespace, RDF
from rdflib.namespace import RDFS, OWL, XSD

BASE = "http://www.semanticweb.org/d168i/ontologies/2026/0/Sample#"
EX = Namespace(BASE)

HERE = os.path.dirname(os.path.abspath(__file__))

# 입력 파일(고정)
MERGED_OWL = os.path.join(HERE, "merged.owl")
REASONED_OWL = os.path.join(HERE, "reasoned.owl")

# 출력 폴더
INFER_DIR = os.path.join(HERE, "inferences")
os.makedirs(INFER_DIR, exist_ok=True)

# 스키마성 트리플 제거용 (원하면 추가/삭제 가능)
SCHEMA_PREDICATES = {
    RDFS.subClassOf,
    RDFS.subPropertyOf,
    RDFS.domain,
    RDFS.range,
    OWL.equivalentClass,
    OWL.equivalentProperty,
    OWL.inverseOf,
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True, choices=["resume", "jobposting"])
    parser.add_argument("--id", required=True, help="예: 001")
    args = parser.parse_args()

    # id를 3자리로 맞춤
    id_str = str(args.id).zfill(3)

    out_name = f"{args.type}_{id_str}_delta.ttl"
    out_path = os.path.join(INFER_DIR, out_name)

    # --- load graphs ---
    g_merged = Graph()
    g_reasoned = Graph()

    g_merged.parse(MERGED_OWL, format="xml")      # RDF/XML
    g_reasoned.parse(REASONED_OWL, format="xml")  # RDF/XML

    # --- diff: reasoned - merged ---
    delta = Graph()
    for t in g_reasoned:
        if t not in g_merged:
            delta.add(t)

    # --- filter schema-ish triples ---
    filtered = Graph()
    for s, p, o in delta:
        if p in SCHEMA_PREDICATES:
            continue
        filtered.add((s, p, o))

    # --- bind prefixes ---
    filtered.bind("ex", EX)
    filtered.bind("rdf", RDF)
    filtered.bind("rdfs", RDFS)
    filtered.bind("owl", OWL)
    filtered.bind("xsd", XSD)

    filtered.serialize(destination=out_path, format="turtle")

    print("DONE")
    print("output ->", out_path)
    print("filtered delta triples:", len(filtered))


if __name__ == "__main__":
    main()
