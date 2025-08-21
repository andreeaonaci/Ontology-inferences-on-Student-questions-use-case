import os
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import OWL

# Folder containing your OWL files
input_folder = "output_owl"  # Change this to your folder path
output_file = "merged2.owl"

# New base IRI for the merged ontology
base_iri = "http://merged.org/ontology#"
MERGED = Namespace(base_iri)

# Create a new RDF graph for the merged ontology
merged_graph = Graph()
merged_graph.bind("merged", MERGED)

# Iterate through all OWL files in the folder
for filename in os.listdir(input_folder):
    if filename.endswith(".owl"):
        filepath = os.path.join(input_folder, filename)
        print(f"Loading: {filepath}")
        g = Graph()
        g.parse(filepath)

        # Optional: Clean up IRIs if they include file:/// or temporary IRIs
        cleaned_graph = Graph()
        for s, p, o in g:
            s_new = URIRef(str(s).replace("file:/", base_iri)) if isinstance(s, URIRef) else s
            p_new = URIRef(str(p).replace("file:/", base_iri)) if isinstance(p, URIRef) else p
            o_new = URIRef(str(o).replace("file:/", base_iri)) if isinstance(o, URIRef) else o
            cleaned_graph.add((s_new, p_new, o_new))

        merged_graph += cleaned_graph

# Add ontology declaration
merged_graph.add((URIRef(base_iri), OWL.imports, URIRef(base_iri)))

# Save merged ontology
merged_graph.serialize(destination=output_file, format="xml")
print(f"Merged ontology saved to: {output_file}")
