"""Validate the released clause catalogue and its relationships."""

from pathlib import Path

from pyshacl import validate
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]


def test_clause_knowledge_conforms_to_shapes():
    graph = Graph().parse(ROOT / "kg/clause-catalogue.ttl", format="turtle")
    graph.parse(ROOT / "kg/clause-relations.ttl", format="turtle")
    shapes = Graph().parse(ROOT / "kg/clause-shapes.ttl", format="turtle")

    conforms, _, report = validate(graph, shacl_graph=shapes)

    assert conforms, report
