"""Build the versioned clause catalogue from CUAD metadata and the lexicon."""

import json
import re
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF, SKOS

from contract_review.config import load_settings
from contract_review.data import get_raw, load_cuad
from contract_review.features import details
from contract_review.knowledge import LEXICON

CR = Namespace("https://ari3217.example/contract-review#")
KAGGLE_HANDLE = "konradb/atticus-open-contract-dataset-aok-beta"
METADATA = {
    "Document Name", "Parties", "Agreement Date", "Effective Date",
    "Expiration Date", "Renewal Term", "Notice Period To Terminate Renewal",
    "Governing Law", "Warranty Duration",
}


def main():
    settings = load_settings()
    data_dir = Path(settings["data_path"])
    _, _, questions = load_cuad(data_dir)
    readme = get_raw(
        "CUAD_v1/CUAD_v1_README.txt", data_dir / "raw" / "cuad", KAGGLE_HANDLE
    ).read_text(encoding="utf-8")
    red_flags = set(json.loads(Path(settings["red_flags_path"]).read_text()))
    rows = re.findall(
        r"Category:\s*(.+?)\n\s*Description:\s*(.+?)\n"
        r"\s*Answer Format:\s*(.+?)\n\s*Group:\s*(.+?)\n",
        readme.split("CATEGORY LIST", 1)[1].split("=====", 1)[0],
    )
    if len(rows) != len(questions) or len(rows) != 41:
        raise ValueError("Expected 41 categories in both CUAD sources.")

    catalogue = Graph()
    catalogue.bind("cr", CR)
    catalogue.bind("skos", SKOS)

    for item, row in zip(questions.itertuples(index=False), rows, strict=True):
        readme_label, definition, answer_format, group = (
            " ".join(field.split()) for field in row
        )
        category = item.category
        if definition != " ".join(details(item.question).split()):
            raise ValueError(f"README and question definitions differ for {category}.")

        category_id = re.sub(r"[^A-Za-z0-9]+", "_", category).strip("_")
        node = CR[category_id]
        tier = "review"
        if category in red_flags:
            tier = "red flag"
        elif category in METADATA:
            tier = "metadata"

        catalogue.add((node, RDF.type, CR.ClauseCategory))
        catalogue.add((node, SKOS.prefLabel, Literal(category)))
        catalogue.add((node, SKOS.definition, Literal(definition)))
        catalogue.add((node, CR.answerFormat, Literal(answer_format)))
        catalogue.add((node, CR.tier, Literal(tier)))
        if readme_label.lower() != category.lower():
            catalogue.add((node, SKOS.altLabel, Literal(readme_label)))
        if group != "-":
            group_id = CR[f"group{group}"]
            catalogue.add((node, CR.inGroup, group_id))
            catalogue.add((group_id, RDF.type, CR.Group))
        for phrase in LEXICON[category]:
            catalogue.add((node, CR.keyword, Literal(phrase)))

    combined = Graph()
    combined += catalogue
    combined.parse("kg/clause-relations.ttl", format="turtle")
    output = Path("kg/clause-catalogue.ttl")
    with output.open("x", encoding="utf-8") as file:
        file.write(catalogue.serialize(format="turtle"))

    print(f"Clause categories: {len(set(catalogue.subjects(RDF.type, CR.ClauseCategory)))}")
    print(f"Search phrase entries: {sum(1 for _ in catalogue.triples((None, CR.keyword, None)))}")
    print(f"Combined graph triples: {len(combined)}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
