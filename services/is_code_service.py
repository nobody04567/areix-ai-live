"""
Ariex IS Code Citation Engine
Covers: IS 456, IS 875, IS 1893, IS 2911, IS 800, IS 3370, IS 13920
"""

IS_CODE_DB = {
    # ── IS 456:2000 — Plain & Reinforced Concrete ──────────────────────────
    "concrete_cover_footing":     ("IS 456:2000", "Cl. 26.4.1", "Minimum clear cover for footings = 50 mm"),
    "concrete_cover_slab":        ("IS 456:2000", "Cl. 26.4.1", "Minimum clear cover for slabs = 20 mm"),
    "concrete_cover_beam":        ("IS 456:2000", "Cl. 26.4.1", "Minimum clear cover for beams = 25 mm"),
    "concrete_cover_column":      ("IS 456:2000", "Cl. 26.4.1", "Minimum clear cover for columns = 40 mm"),
    "min_steel_slab":             ("IS 456:2000", "Cl. 26.5.2.1", "Minimum steel in slabs = 0.12% of cross-section for HYSD bars"),
    "min_steel_beam":             ("IS 456:2000", "Cl. 26.5.1.1", "Minimum tension steel in beams = 0.85bd/fy"),
    "min_steel_column":           ("IS 456:2000", "Cl. 26.5.3.1", "Min longitudinal steel in columns = 0.8% of gross area"),
    "max_steel_column":           ("IS 456:2000", "Cl. 26.5.3.1", "Max longitudinal steel in columns = 6% of gross area"),
    "steel_spacing_slab":         ("IS 456:2000", "Cl. 26.3.3", "Max spacing of bars in slabs = 3d or 300 mm, whichever is less"),
    "concrete_grade_footing":     ("IS 456:2000", "Cl. 6.1.2", "Minimum grade of concrete for footings = M20"),
    "concrete_grade_column":      ("IS 456:2000", "Cl. 6.1.2", "Minimum grade of concrete for columns = M20"),
    "lapping_length":             ("IS 456:2000", "Cl. 26.2.5", "Lap length in tension = 50d (d = dia of bar)"),
    "development_length":         ("IS 456:2000", "Cl. 26.2.1", "Development length Ld = (φ × σs) / (4 × τbd)"),
    "slab_thickness_min":         ("IS 456:2000", "Cl. 24.1",   "Minimum slab thickness = 75 mm for simply supported"),
    "crack_width":                ("IS 456:2000", "Cl. 35.3.2", "Max permissible crack width = 0.3 mm for mild exposure"),
    "water_cement_ratio":         ("IS 456:2000", "Table 5",    "Max w/c ratio for moderate exposure = 0.50"),
    "footing_design":             ("IS 456:2000", "Cl. 34",     "Design of footings — bending moment, shear, bond and development length"),
    "column_slenderness":         ("IS 456:2000", "Cl. 25.1.2", "Column is short if leff/D ≤ 12; otherwise it is slender"),
    "punching_shear":             ("IS 456:2000", "Cl. 31.6",   "Punching shear in slabs — critical perimeter at d/2 from face of column"),

    # ── IS 875 — Design Loads ──────────────────────────────────────────────
    "dead_load_slab":             ("IS 875 Part 1", "Table 1",  "Unit weight of RCC = 25 kN/m³"),
    "dead_load_brick":            ("IS 875 Part 1", "Table 1",  "Unit weight of brick masonry = 20 kN/m³"),
    "live_load_residential":      ("IS 875 Part 2", "Table 1",  "Live load for residential floors = 2.0 kN/m²"),
    "live_load_office":           ("IS 875 Part 2", "Table 1",  "Live load for office floors = 2.5 kN/m²"),
    "live_load_roof":             ("IS 875 Part 2", "Table 2",  "Live load for flat roofs with access = 1.5 kN/m²"),
    "wind_load":                  ("IS 875 Part 3", "Cl. 5.3",  "Design wind speed Vz = Vb × k1 × k2 × k3"),
    "seismic_zone":               ("IS 875 Part 5", "Table 1",  "Combination of loads for seismic design"),

    # ── IS 1893 — Earthquake Resistant Design ─────────────────────────────
    "seismic_zone_factor":        ("IS 1893 Part 1:2016", "Table 3",   "Seismic Zone II=0.10, III=0.16, IV=0.24, V=0.36"),
    "response_reduction":         ("IS 1893 Part 1:2016", "Table 9",   "Response reduction factor R: SMRF=5, OMRF=3"),
    "importance_factor":          ("IS 1893 Part 1:2016", "Table 8",   "Importance factor I: hospitals=1.5, residential=1.0"),
    "base_shear":                 ("IS 1893 Part 1:2016", "Cl. 7.6",   "Design seismic base shear VB = Ah × W"),
    "soft_storey":                ("IS 1893 Part 1:2016", "Cl. 7.1",   "Soft storey irregularity — stiffness < 70% of storey above"),

    # ── IS 13920 — Ductile Detailing ──────────────────────────────────────
    "beam_steel_ductile":         ("IS 13920:2016", "Cl. 6.2.1", "Min steel at top and bottom of beam at supports = 2 bars"),
    "column_ties_ductile":        ("IS 13920:2016", "Cl. 7.3.1", "Spacing of ties in column = min(0.5B, 300 mm) in confinement zone"),
    "shear_wall":                 ("IS 13920:2016", "Cl. 9",     "Shear wall thickness ≥ 150 mm; min steel = 0.25% each face"),

    # ── IS 2911 — Pile Foundations ────────────────────────────────────────
    "pile_capacity":              ("IS 2911 Part 1:2010", "Cl. 6",     "Ultimate pile capacity = skin friction + end bearing"),
    "pile_spacing":               ("IS 2911 Part 1:2010", "Cl. 6.7",   "Minimum c/c spacing of piles = 2.5D or 750 mm"),
    "pile_reinforcement":         ("IS 2911 Part 1:2010", "Cl. 6.6",   "Minimum 4 bars in circular pile; min steel = 1.5% of section"),

    # ── IS 800 — Steel Structures ─────────────────────────────────────────
    "steel_grade":                ("IS 800:2007", "Table 1",    "Fe 250, Fe 410, Fe 540 — min yield strength 250/250/410 MPa"),
    "steel_beam_deflection":      ("IS 800:2007", "Cl. 5.6.1",  "Max deflection for beams = Span/300 under live load"),
    "steel_column_slenderness":   ("IS 800:2007", "Cl. 7.2.1",  "Max slenderness ratio for compression members = 180"),
    "weld_size":                  ("IS 800:2007", "Cl. 10.5.2", "Min fillet weld size = 3 mm; max = thickness of thinner part"),

    # ── IS 3370 — Liquid Retaining Structures ─────────────────────────────
    "water_tank_cover":           ("IS 3370 Part 2:2009", "Cl. 8.1",   "Minimum cover in water-retaining structures = 45 mm"),
    "water_tank_crack":           ("IS 3370 Part 2:2009", "Cl. 8.1",   "Max permissible crack width for water-retaining structures = 0.1 mm"),

    # ── IS 1786 — Reinforcing Steel ───────────────────────────────────────
    "fe415_yield":                ("IS 1786:2008", "Table 1",   "Fe415 — min yield strength = 415 MPa; UTS = 485 MPa"),
    "fe500_yield":                ("IS 1786:2008", "Table 1",   "Fe500 — min yield strength = 500 MPa; UTS = 545 MPa"),
    "fe500d_yield":               ("IS 1786:2008", "Table 1",   "Fe500D — higher ductility, recommended in seismic zones"),

    # ── IS 383 — Aggregates ───────────────────────────────────────────────
    "aggregate_size":             ("IS 383:2016", "Cl. 4",      "Max aggregate size ≤ 1/4 slab thickness or 1/5 min dimension"),

    # ── SP 34 — Handbook on Reinforcement ─────────────────────────────────
    "anchorage_length":           ("SP 34:1987", "Cl. 5",       "Standard hook anchorage = 9d (d = diameter) for deformed bars"),
}

# Keyword → IS code key mapping for auto-detection
KEYWORD_MAP = {
    "footing":        ["footing_design", "concrete_cover_footing", "concrete_grade_footing"],
    "slab":           ["min_steel_slab", "steel_spacing_slab", "slab_thickness_min", "concrete_cover_slab", "dead_load_slab"],
    "beam":           ["concrete_cover_beam", "min_steel_beam", "beam_steel_ductile", "steel_beam_deflection"],
    "column":         ["concrete_cover_column", "min_steel_column", "max_steel_column", "column_slenderness", "column_ties_ductile"],
    "cover":          ["concrete_cover_footing", "concrete_cover_slab", "concrete_cover_beam", "concrete_cover_column"],
    "steel":          ["fe415_yield", "fe500_yield", "fe500d_yield", "min_steel_slab", "min_steel_column"],
    "seismic":        ["seismic_zone_factor", "response_reduction", "importance_factor", "base_shear"],
    "earthquake":     ["seismic_zone_factor", "base_shear", "soft_storey", "is13920"],
    "pile":           ["pile_capacity", "pile_spacing", "pile_reinforcement"],
    "water tank":     ["water_tank_cover", "water_tank_crack"],
    "load":           ["dead_load_slab", "live_load_residential", "live_load_office", "wind_load"],
    "wind":           ["wind_load"],
    "live load":      ["live_load_residential", "live_load_office", "live_load_roof"],
    "crack":          ["crack_width", "water_tank_crack"],
    "lapping":        ["lapping_length"],
    "lap":            ["lapping_length"],
    "development":    ["development_length"],
    "grade":          ["concrete_grade_footing", "concrete_grade_column"],
    "m20":            ["concrete_grade_footing"],
    "punching":       ["punching_shear"],
    "shear wall":     ["shear_wall"],
    "aggregate":      ["aggregate_size"],
    "weld":           ["weld_size"],
    "fe415":          ["fe415_yield"],
    "fe500":          ["fe500_yield"],
    "anchor":         ["anchorage_length"],
    "hook":           ["anchorage_length"],
}


def find_relevant_codes(question: str, max_codes: int = 3) -> list[dict]:
    """Return up to max_codes relevant IS code citations for a question."""
    q = question.lower()
    seen_keys = set()
    results = []

    for keyword, code_keys in KEYWORD_MAP.items():
        if keyword in q:
            for key in code_keys:
                if key not in seen_keys and key in IS_CODE_DB:
                    seen_keys.add(key)
                    code, clause, description = IS_CODE_DB[key]
                    results.append({
                        "code":        code,
                        "clause":      clause,
                        "description": description
                    })
                    if len(results) >= max_codes:
                        return results
    return results


def format_citations(citations: list[dict]) -> str:
    """Format citations as a readable string to append to AI responses."""
    if not citations:
        return ""
    lines = ["\n\n📋 IS Code References:"]
    for c in citations:
        lines.append(f"  • {c['code']}, {c['clause']} — {c['description']}")
    return "\n".join(lines)


def get_citation_for_key(key: str) -> dict | None:
    """Get a single citation by key."""
    if key in IS_CODE_DB:
        code, clause, description = IS_CODE_DB[key]
        return {"code": code, "clause": clause, "description": description}
    return None


def search_is_codes(query: str) -> list[dict]:
    """Free-text search across all IS codes."""
    q = query.lower()
    results = []
    for key, (code, clause, description) in IS_CODE_DB.items():
        if q in description.lower() or q in code.lower() or q in clause.lower():
            results.append({
                "key":         key,
                "code":        code,
                "clause":      clause,
                "description": description
            })
    return results[:10]
