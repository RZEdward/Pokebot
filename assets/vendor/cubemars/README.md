# CubeMars actuator CAD references

Official vendor STEP drawing packages downloaded on 2026-11-02 for packaging review. The ZIP archives are kept beside their extracted STEP files; the filenames, URLs, and SHA-256 values below identify the exact inputs.

| Candidate module | Official drawing package | SHA-256 |
|---|---|---|
| AK80-64 KV80 | [CubeMars support downloads](https://www.cubemars.com/technical-support-and-software-download.html) · [`AK80-64-KV80-2026-02.zip`](AK80-64-KV80-2026-02.zip) | `8679C522AF66C1870B5DFD67FD2E470A86AF4D27F3FABA45F09B45F957AB6776` |
| AK60-39 V3.0 KV80 | [CubeMars product page](https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html) · [`AK60-39-V3-KV80-2026-02.zip`](AK60-39-V3-KV80-2026-02.zip) | `84252FF987BDAB330E90FBFF717DAAADCEA69C9FA98F437CF5DAEE0F45682A66` |
| AK45-36 V3.0 KV80 | [CubeMars support downloads](https://www.cubemars.com/technical-support-and-software-download.html) · [`AK45-36-V3-KV80-2026-07.zip`](AK45-36-V3-KV80-2026-07.zip) | `5D018BA8378BA1C0E4D74CE4DEAF117D3050A8B8E3A2C1021C84BDEB2619B92F` |
| AK45-10 V3.0 KV75 | [CubeMars support downloads](https://www.cubemars.com/technical-support-and-software-download.html) · [`AK45-10-V3-KV75-2026-07.zip`](AK45-10-V3-KV75-2026-07.zip) | `7639AD40ACC1C2D14217E7DD48F71AE9476EA2F1FEC35298D0C3138652126E95` |
| AK70-9 V3.0 KV60 | [CubeMars support downloads](https://www.cubemars.com/technical-support-and-software-download.html) · [`AK70-9-V3-KV60-2026-08.zip`](AK70-9-V3-KV60-2026-08.zip) | `64C7FD41DDA29E292B71FECED488C59548714E4A612596D1D5B69B751E88A28A` |

The packages supply vendor geometry for dimensional and actuator-clearance checks; their inclusion does not select or qualify these motors for the robot. Confirm drawing revision, dimensions, mounting interfaces, and redistribution rights before design release or public redistribution.

The AK60-39 [February 2026 two-dimensional drawing](https://www.cubemars.com/data/cms/202602/ak60-39-v3-0-robotic-actuator-2d-drawing.pdf) was retrieved on 2026-11-03 as `ak60-39-v3-2d-2026-02.pdf` (SHA-256 `fd615d4fa9f04e7fbc6efb8f6c95daa8858b365a666976829c033c0b37858f6f`). Its adjacent PNG is a review rendering. Interface interpretation, source hashes and unresolved fits are recorded in [ak60-interface-evidence.json](../../../design/appearance-v1/ak60-interface-evidence.json). These vendor reference documents are not project-authored fabrication parts or licensed under the repository's MIT license.

## AK45 V3 interface drawings checked 4 November 2026

Primary [AK45-10 V3 PDF](https://www.cubemars.com/data/cms/202607/ak45-10-v3-0-kv75-2d-drawing.pdf) and [AK45-36 V3 PDF](https://www.cubemars.com/data/cms/202607/ak45-36-v3-0-kv80-2d-drawing.pdf) are cached with first-page PNG renders. Drawing revision A is dated 12 June 2026; the product download table lists 22 July 2026. SHA-256 and catalog/version distinctions are recorded in `design/appearance-v1/ak45-interface-evidence.json`. Manufacturer drawings retain their proprietary notice and are engineering references, not open-source robot fabrication files. The older 340g AK45-36 must not be mixed with the 349g V3.0 geometry.
