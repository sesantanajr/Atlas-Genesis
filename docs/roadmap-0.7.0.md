# Atlas Genesis 0.7.0 — release gates

The 0.7.x series is intentionally incremental. Version 0.7.0 includes the Windows signing foundation; 0.7.1 adds the first integrated thematic memory and selectable evidence retention; the remaining gates apply to later 0.7.x releases.

- [x] Integrate demand-driven thematic SQLite memory into the existing core, structured evidence/provenance, topic scores, retention and privacy controls; preserve existing databases.
- [ ] In-app Windows updater: check official GitHub stable releases, compare versions, select MSI by architecture/language, stream to a private staging directory, verify size and SHA-256, verify Authenticode publisher and trust, request confirmation, hand off to the interactive Windows Installer. Reject unsigned or publisher-mismatched in-app installation; unsigned legacy users must establish trust with a verified signed installer first. No automatic execution of downloaded code or bypass of SmartScreen/UAC.
- [ ] New original visual identity, README cover and app/installer logo; screenshots captured from the actual app with synthetic data; bilingual README.
- [x] Add opt-in Authenticode signing and required-signing guard to Windows packaging, with verification before hash generation. Review and test on Windows with a real trusted signing provider before claiming signed artifacts.
- [ ] Build PT-BR and en-US MSI with the existing Windows CI, test install/upgrade/uninstall on Windows, and test updater with 0.7.0 -> 0.8.0 fixtures. Publish after build validation, with checksums and explicit signing status.
- [ ] Keep VPS out of scope. Preserve CPU-only, no generative LLM and no paid inference API.
