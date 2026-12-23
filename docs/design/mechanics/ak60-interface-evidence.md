# AK60-39 V3 interface evidence

The [manufacturer drawing](https://www.cubemars.com/data/cms/202602/ak60-39-v3-0-robotic-actuator-2d-drawing.pdf) was downloaded, rendered and visually checked. The versioned [evidence](../../../design/appearance-v1/ak60-interface-evidence.json) records local file hashes and dimensions. The product page's relative PDF link is broken under `/product/`; its root `/data/cms/` file works.

The previous Ø79 × 67 mm cylinder is conservative: the drawing separates an Ø57 × 18.5 mm output flange, Ø79 × 42.5 mm case and Ø56 × 6 mm rear region. The analytical profile can improve package decisions without treating the invalid downloaded STEP as collision authority.

The output uses three M4 threads, 4 mm deep, on a 28.5 mm bolt circle, plus three locating bores. Casing mounts use eight M3 threads on a 68 mm circle, with different front/rear depths. Clocking, actual usable thread engagement and any pilot fit still need confirmation.

The [product specifications](https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html) distinguish 24 N·m rated torque from 72 N·m peak. Peak duration and installed thermal duty remain unresolved. A remote belt must be sized for transmitted tension and tooth engagement; fitting a narrow belt envelope does not qualify that drive.
