# Registering https://w3id.org/kweave/

New ontologies mint their IRIs under `https://w3id.org/kweave/` (`ONTOLOGY_IRI` in `src/config.py`). The namespace
resolves only after it is registered:

1. Publish each domain ontology where the redirect points: `ontologies/<domain>.ttl` and `.jsonld` on the repository's
   GitHub Pages site (`https://ucf-photovoltaics.github.io/knowledge_workflow/ontologies/`). To host them elsewhere
   (Zenodo, a lab server), change both targets in `kweave/.htaccess` first.
2. Fork https://github.com/perma-id/w3id.org, copy the `kweave/` folder here to the root of the fork, and open a pull
   request titled "Add kweave". The w3id maintainers merge it after checking the README's contact.
3. Check: `curl -sIL -H "Accept: text/turtle" https://w3id.org/kweave/tea` ends at the Turtle file.

Runs made before 2026-12-01 keep their `http://example.org/kw/` IRIs; the pipeline still recognises them as local
terms when it reads those runs.
