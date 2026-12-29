"""Check the three RD3 competency questions against the clause graph."""

from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import RDF

ROOT = Path(__file__).resolve().parents[1]
CR = Namespace("https://ari3217.example/contract-review#")


@pytest.fixture(scope="module")
def clause_graph():
    graph = Graph().parse(ROOT / "kg/clause-catalogue.ttl", format="turtle")
    graph.parse(ROOT / "kg/clause-relations.ttl", format="turtle")
    return graph


def query_ids(graph, sparql):
    return {
        tuple(str(value).removeprefix(str(CR)) for value in row)
        for row in graph.query(sparql, initNs={"cr": CR})
    }


def test_cq1_red_flags_to_read_together(clause_graph):
    observed = query_ids(
        clause_graph,
        """
        SELECT DISTINCT ?flag ?other WHERE {
          ?flag a cr:ClauseCategory ; cr:tier "red flag" .
          ?flag (^cr:exceptionTo|cr:contrastsWith|^cr:contrastsWith|
                 cr:relatedTo|^cr:relatedTo) ?other .
        }
        """,
    )

    assert observed == {
        ("Anti_Assignment", "Change_Of_Control"),
        ("Change_Of_Control", "Anti_Assignment"),
        ("Cap_On_Liability", "Uncapped_Liability"),
        ("Uncapped_Liability", "Cap_On_Liability"),
        ("Exclusivity", "Competitive_Restriction_Exception"),
        ("No_Solicit_Of_Customers", "Competitive_Restriction_Exception"),
        ("Non_Compete", "Competitive_Restriction_Exception"),
    }


def test_cq2_license_grant_refinements(clause_graph):
    observed = query_ids(
        clause_graph,
        "SELECT ?category WHERE { ?category cr:refines cr:License_Grant . }",
    )

    assert observed == {
        ("Non_Transferable_License",),
        ("Affiliate_License_Licensor",),
        ("Affiliate_License_Licensee",),
        ("Irrevocable_Or_Perpetual_License",),
    }


def test_cq3_renewal_notice_dependency_chain(clause_graph):
    observed = query_ids(
        clause_graph,
        """
        SELECT ?first ?second ?third ?fourth WHERE {
          cr:Notice_Period_To_Terminate_Renewal cr:dependsOn ?first .
          ?first cr:dependsOn ?second .
          ?second cr:dependsOn ?third .
          ?third cr:dependsOn ?fourth .
        }
        """,
    )

    assert observed == {
        ("Renewal_Term", "Expiration_Date", "Effective_Date", "Agreement_Date")
    }


def test_clause_relationships_reference_catalogue(clause_graph):
    categories = set(clause_graph.subjects(RDF.type, CR.ClauseCategory))
    assert len(categories) == 41

    for relation in (
        CR.exceptionTo, CR.refines, CR.contrastsWith, CR.relatedTo, CR.dependsOn
    ):
        for source, target in clause_graph.subject_objects(relation):
            assert source in categories, f"Unknown source category: {source}"
            assert target in categories, f"Unknown target category: {target}"
