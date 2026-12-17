# Query demo SNAP SPARQL — buka cdss-protege.ttl, Reasoner = HermiT (Start reasoner)
# Tidak memakai property path / FILTER NOT EXISTS; HermiT yang menurunkan tipe.

## S1 — Semua NSAID (termasuk COX-2 via subclass)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?d WHERE { ?d rdf:type :NSAID }
# Harapan: Celecoxib, Ibuprofen, Ketoprofen, Meloxicam, Naproxen

## S2 — Analgesik yang boleh disarankan sebagai alternatif
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?d WHERE { ?d rdf:type :NonNSAIDAnalgesic . ?d :eligibleAsAlternative true }
# Harapan: Paracetamol

## S3 — Basis aturan
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?id ?label ?sev WHERE { ?r rdf:type :ClinicalRule . ?r :ruleId ?id . ?r rdfs:label ?label . ?r :hasSeverity ?sev }
ORDER BY ?id
# Harapan: 9 baris R1..R9

## S4 — Pola R1 secara manual (resep Metformin, eGFR < 30)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?rx ?p ?e WHERE { ?rx :hasDrug ?d . ?d rdf:type :Biguanide . ?rx :forPatient ?p . ?p :hasEGFR ?e . FILTER(?e < 30) }
# Harapan: Rx_02, Patient_02, 22.0

## S5 — Pola R5 (triple whammy)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?rx WHERE { ?rx :hasDrug ?a . ?a rdf:type :RAASInhibitor . ?rx :hasDrug ?b . ?b rdf:type :Diuretic . ?rx :hasDrug ?c . ?c rdf:type :NSAID }
# Harapan: Rx_04
