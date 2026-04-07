"""
Ariex Drawing Intelligence Service
Uses Groq Vision (llama-3.2-90b-vision-preview) to:
1. Read structural/architectural drawings
2. Extract elements: columns, beams, slabs, footings + dimensions
3. Auto-generate full BOQ from extracted data
"""

import os
import base64
import json
import re
from pathlib import Path
from groq import Groq
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env", override=True)

# Import calculation services
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from services.footing_service import calculate_footing
from services.slab_service import calculate_slab
from models.footing_model import FootingInput


# ── Internal slab model (matches cortex_service) ──────────────────────────
class SlabInput:
    def __init__(self, length, breadth, thickness=0.15):
        self.length = length
        self.breadth = breadth
        self.thickness = thickness
        self.steel_diameter = 12
        self.steel_spacing = 0.15
        self.rcc_rate = 7000
        self.steel_rate = 70


DRAWING_PROMPT = """You are an expert structural engineer AI. Analyze this construction drawing carefully.

Extract the following information and respond ONLY with a valid JSON object (no markdown, no explanation):

{
  "drawing_type": "foundation plan / floor plan / structural layout / elevation / section / unknown",
  "scale": "1:100 or unknown",
  "elements": {
    "footings": [
      {"id": "F1", "length_m": 2.0, "breadth_m": 2.0, "depth_m": 0.5, "count": 4}
    ],
    "slabs": [
      {"id": "S1", "length_m": 5.0, "breadth_m": 4.0, "thickness_m": 0.15, "count": 1}
    ],
    "columns": [
      {"id": "C1", "width_m": 0.3, "depth_m": 0.3, "height_m": 3.0, "count": 4}
    ],
    "beams": [
      {"id": "B1", "width_m": 0.23, "depth_m": 0.45, "span_m": 4.0, "count": 2}
    ]
  },
  "dimensions_found": ["3000x3000", "5000x4000"],
  "notes": "any important observations about the drawing",
  "confidence": "high / medium / low"
}

Rules:
- Convert all dimensions to meters (mm → divide by 1000, feet → multiply by 0.3048)
- If a dimension is unclear, use typical values: footing 2x2x0.5m, slab 150mm thick, column 300x300mm
- If you cannot find specific elements, return empty arrays [] for those types
- Always return valid JSON. No text outside the JSON.
"""


def image_to_base64(image_path: str) -> tuple[str, str]:
    """Convert image file to base64 string and detect media type."""
    ext = Path(image_path).suffix.lower()
    media_type_map = {
        ".jpg":  "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png":  "image/png",
        ".gif":  "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(ext, "image/jpeg")
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return data, media_type


def analyze_drawing_with_vision(image_path: str) -> dict:
    """Send drawing to Groq Vision and extract structured elements."""
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    try:
        img_data, media_type = image_to_base64(image_path)
    except Exception as e:
        return {"error": f"Cannot read image: {str(e)}", "elements": {}}

    try:
        response = client.chat.completions.create(
            model="llama-3.2-90b-vision-preview",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type":      "image_url",
                            "image_url": {"url": f"data:{media_type};base64,{img_data}"}
                        },
                        {
                            "type": "text",
                            "text": DRAWING_PROMPT
                        }
                    ]
                }
            ],
            max_tokens=2048,
            temperature=0.1,
        )

        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if present
        raw = re.sub(r"```json\s*", "", raw)
        raw = re.sub(r"```\s*",     "", raw)
        raw = raw.strip()

        return json.loads(raw)

    except json.JSONDecodeError:
        # Fallback: try to extract JSON from the response
        try:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                return json.loads(match.group())
        except Exception:
            pass
        return {
            "error":        "Could not parse AI response as JSON",
            "raw_response": raw[:500],
            "elements":     {}
        }
    except Exception as e:
        return {"error": str(e), "elements": {}}


def calculate_boq_from_elements(elements: dict) -> dict:
    """Run BOQ calculations for all extracted structural elements."""
    boq_lines = []
    grand_total = 0.0
    errors = []

    DEFAULT_RATES = {
        "excavation_rate": 300,
        "pcc_rate":        4500,
        "rcc_rate":        7000,
        "steel_rate":      70,
    }

    # ── Footings ──────────────────────────────────────────────────────────
    for f in elements.get("footings", []):
        try:
            count = int(f.get("count", 1))
            l     = float(f.get("length_m",  2.0))
            b     = float(f.get("breadth_m", 2.0))
            d     = float(f.get("depth_m",   0.5))

            data = FootingInput(
                number_of_footings=count,
                length=l, breadth=b, footing_depth=d,
                excavation_depth=max(d + 0.5, 1.5),
                pcc_thickness=0.1,
                steel_diameter=12, steel_spacing=0.15,
                **DEFAULT_RATES
            )
            result = calculate_footing(data)
            cost   = result["total_cost"]
            grand_total += cost

            boq_lines.append({
                "item":        f"Footing {f.get('id','F')} ({count} nos, {l}m×{b}m×{d}m)",
                "volume_m3":   round(result["rcc"] * count, 2),
                "steel_kg":    round(result["steel"] * count, 2),
                "cost":        round(cost, 2),
                "breakdown": {
                    "excavation": round(result["excavation_amount"], 2),
                    "pcc":        round(result["pcc_amount"],        2),
                    "rcc":        round(result["rcc_amount"],        2),
                    "steel":      round(result["steel_amount"],      2),
                }
            })
        except Exception as e:
            errors.append(f"Footing {f.get('id','?')}: {str(e)}")

    # ── Slabs ─────────────────────────────────────────────────────────────
    for s in elements.get("slabs", []):
        try:
            count = int(s.get("count", 1))
            l     = float(s.get("length_m",     5.0))
            b     = float(s.get("breadth_m",    4.0))
            t     = float(s.get("thickness_m",  0.15))

            slab_data = SlabInput(l, b, t)
            result    = calculate_slab(slab_data)
            cost      = result["total_cost"] * count
            grand_total += cost

            boq_lines.append({
                "item":      f"Slab {s.get('id','S')} ({count} nos, {l}m×{b}m×{t}m)",
                "volume_m3": round(result["volume"] * count, 2),
                "steel_kg":  round(result["steel_weight"] * count, 2),
                "cost":      round(cost, 2),
                "breakdown": {
                    "concrete": round(result["concrete_amount"] * count, 2),
                    "steel":    round(result["steel_amount"]    * count, 2),
                }
            })
        except Exception as e:
            errors.append(f"Slab {s.get('id','?')}: {str(e)}")

    # ── Columns (RCC estimate) ─────────────────────────────────────────────
    for c in elements.get("columns", []):
        try:
            count  = int(c.get("count", 1))
            w      = float(c.get("width_m",  0.3))
            d      = float(c.get("depth_m",  0.3))
            h      = float(c.get("height_m", 3.0))
            volume = w * d * h * count
            steel  = volume * 100    # ~100 kg/m³ typical column steel
            cost   = (volume * DEFAULT_RATES["rcc_rate"]) + (steel * DEFAULT_RATES["steel_rate"])
            grand_total += cost

            boq_lines.append({
                "item":      f"Column {c.get('id','C')} ({count} nos, {int(w*1000)}×{int(d*1000)}mm, h={h}m)",
                "volume_m3": round(volume, 2),
                "steel_kg":  round(steel, 2),
                "cost":      round(cost, 2),
                "breakdown": {
                    "rcc":   round(volume * DEFAULT_RATES["rcc_rate"],  2),
                    "steel": round(steel  * DEFAULT_RATES["steel_rate"], 2),
                }
            })
        except Exception as e:
            errors.append(f"Column {c.get('id','?')}: {str(e)}")

    # ── Beams (RCC estimate) ──────────────────────────────────────────────
    for bm in elements.get("beams", []):
        try:
            count  = int(bm.get("count", 1))
            w      = float(bm.get("width_m", 0.23))
            d      = float(bm.get("depth_m", 0.45))
            span   = float(bm.get("span_m",  4.0))
            volume = w * d * span * count
            steel  = volume * 120    # ~120 kg/m³ typical beam steel
            cost   = (volume * DEFAULT_RATES["rcc_rate"]) + (steel * DEFAULT_RATES["steel_rate"])
            grand_total += cost

            boq_lines.append({
                "item":      f"Beam {bm.get('id','B')} ({count} nos, {int(w*1000)}×{int(d*1000)}mm, span={span}m)",
                "volume_m3": round(volume, 2),
                "steel_kg":  round(steel, 2),
                "cost":      round(cost, 2),
                "breakdown": {
                    "rcc":   round(volume * DEFAULT_RATES["rcc_rate"],  2),
                    "steel": round(steel  * DEFAULT_RATES["steel_rate"], 2),
                }
            })
        except Exception as e:
            errors.append(f"Beam {bm.get('id','?')}: {str(e)}")

    return {
        "boq":         boq_lines,
        "grand_total": round(grand_total, 2),
        "errors":      errors,
    }


def format_boq_report(vision_data: dict, boq_data: dict, filename: str) -> str:
    """Format the full BOQ report as a readable string for the chat."""
    lines = []
    lines.append(f"🏗️ Drawing Analysis Complete — {filename}")
    lines.append("━" * 44)
    lines.append(f"Type: {vision_data.get('drawing_type', 'Unknown')}")
    lines.append(f"Scale: {vision_data.get('scale', 'Unknown')}")
    lines.append(f"Confidence: {vision_data.get('confidence', 'Unknown').upper()}")
    if vision_data.get("notes"):
        lines.append(f"Notes: {vision_data['notes']}")
    lines.append("")
    lines.append("📋 AUTO-GENERATED BOQ")
    lines.append("━" * 44)

    if not boq_data["boq"]:
        lines.append("⚠️  No structural elements detected. Try a clearer image.")
    else:
        for item in boq_data["boq"]:
            lines.append(f"\n{item['item']}")
            lines.append(f"  Volume : {item['volume_m3']} m³")
            lines.append(f"  Steel  : {item['steel_kg']} kg")
            bd = item.get("breakdown", {})
            for k, v in bd.items():
                lines.append(f"  {k.capitalize():10}: Rs {v:,.2f}")
            lines.append(f"  ─ Subtotal: Rs {item['cost']:,.2f}")

        lines.append("")
        lines.append("━" * 44)
        lines.append(f"💰 GRAND TOTAL: Rs {boq_data['grand_total']:,.2f}")

    if boq_data.get("errors"):
        lines.append("\n⚠️  Calculation warnings:")
        for e in boq_data["errors"]:
            lines.append(f"  • {e}")

    lines.append("\n📌 IS Code References:")
    lines.append("  • IS 456:2000, Cl. 26.4.1 — Cover: footing=50mm, slab=20mm, column=40mm")
    lines.append("  • IS 456:2000, Cl. 6.1.2  — Min concrete grade M20 for all RCC work")
    lines.append("  • IS 875 Part 1, Table 1  — Unit weight of RCC = 25 kN/m³")

    return "\n".join(lines)


def process_drawing(image_path: str) -> dict:
    """
    Full pipeline: image → vision analysis → BOQ calculation → formatted report.
    Returns: { answer: str, category: str, boq_data: dict, vision_data: dict }
    """
    filename = Path(image_path).name

    # Step 1 — Vision analysis
    vision_data = analyze_drawing_with_vision(image_path)

    if "error" in vision_data and "elements" not in vision_data:
        return {
            "answer":   f"❌ Drawing analysis failed: {vision_data.get('error', 'Unknown error')}",
            "category": "error",
        }

    elements = vision_data.get("elements", {})

    # Step 2 — BOQ calculation
    boq_data = calculate_boq_from_elements(elements)

    # Step 3 — Format report
    report = format_boq_report(vision_data, boq_data, filename)

    return {
        "answer":      report,
        "category":    "full_boq",
        "boq_data":    boq_data,
        "vision_data": vision_data,
    }