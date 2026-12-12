# NEXUS supplementary handoff

Base the integration on D004-A `72aa5a961c22e77d864ada242ad5527a02befda7`. This archive is a source overlay, suitable for a disposable copy of that checkout. The final NEXUS commit is `72bdcbfcfc61e1ba62e59b06562754ec4b898a03`.

After extraction into the copied checkout, verify `sha256sum --check MANIFEST.sha256`, activate the same Python 3.12 locked environment as D004-A and run `python -m aion.domains.nexus demo` from the repository root. The synthetic fixture, wire examples, graph mapping and role guidance live under `domains/cybersecurity/nexus/`.
