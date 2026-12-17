# Competency questions — CDSS ontology

Jalankan di Protégé: buka ontology/cdss-protege.ttl → Reasoner HermiT → Start reasoner → SNAP SPARQL Query.
Semua query mengikuti aturan SNAP: PREFIX : ditulis sendiri, tanpa property path, tanpa FILTER NOT EXISTS.

## CQ1 — Obat apa saja yang tergolong NSAID? (dasar R3, R4, R5, R6)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?d WHERE { ?d rdf:type :NSAID }
# Harapan: Celecoxib, Ibuprofen, Ketoprofen, Meloxicam, Naproxen

## CQ2 — Obat apa yang boleh menggantikan Metformin? (dasar modul alternatif)
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?d WHERE { :Metformin :inGroup ?g . ?d :inGroup ?g . ?d :eligibleAsAlternative true . FILTER(?d != :Metformin) }
# Harapan: InsulinGlargine, Linagliptin, Sitagliptin

## CQ3 — Obat apa yang tidak boleh disarankan sebagai alternatif?
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?d WHERE { ?d :eligibleAsAlternative false }
# Harapan: Atenolol, Glibenclamide

## CQ4 — Aturan klinis apa saja yang ada dan seberapa berat?
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?id ?label ?sev WHERE { ?r rdf:type :ClinicalRule . ?r :ruleId ?id . ?r rdfs:label ?label . ?r :hasSeverity ?sev }
ORDER BY ?id
# Harapan: 9 baris R1–R9 (R1 Contraindicated; R8 Info; lainnya Warning)

## CQ5 — Dari sumber mana setiap aturan berasal? (traceability)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?id ?src WHERE { ?r rdf:type :ClinicalRule . ?r :ruleId ?id . ?r :source ?src }
ORDER BY ?id
# Harapan: 9 baris, satu sumber per aturan

## CQ6 — Pasien mana yang memiliki penyakit ginjal? (inferensi kelas kondisi)
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?p ?c WHERE { ?p :hasCondition ?c . ?c rdf:type :KidneyDisease }
# Harapan: (Patient_02, CKD), (Patient_04, CKD)

## CQ7 — Resep mana yang memenuhi pola R1: Metformin dengan eGFR < 30?
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?rx ?p ?e WHERE { ?rx :hasDrug ?d . ?d rdf:type :Biguanide . ?rx :forPatient ?p . ?p :hasEGFR ?e . FILTER(?e < 30) }
# Harapan: Rx_02, Patient_02, 22.0

## CQ8 — Resep mana yang memenuhi pola R3: NSAID pada pasien ulkus peptikum?
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?rx ?d WHERE { ?rx :hasDrug ?d . ?d rdf:type :NSAID . ?rx :forPatient ?p . ?p :hasCondition ?c . ?c rdf:type :PepticUlcerDisease }
# Harapan: Rx_03, Ibuprofen

## CQ9 — Resep mana yang memenuhi pola R5: triple whammy?
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX : <http://www.semanticweb.org/cdss/ontology#>
SELECT ?rx WHERE { ?rx :hasDrug ?a . ?a rdf:type :RAASInhibitor . ?rx :hasDrug ?b . ?b rdf:type :Diuretic . ?rx :hasDrug ?c . ?c rdf:type :NSAID }
# Harapan: Rx_04