"""Seed data for AgroIntel. Idempotent: only seeds if collection is empty (or replaces on demand)."""
import os
import random
from datetime import datetime, date, timedelta, timezone
from .auth import hash_password

random.seed(42)

# ---------- Districts (1 state-total + 12 districts) ----------
DISTRICTS = [
    {"district_id": 1, "district_name": "Punjab (State Total)", "state_name": "Punjab", "centroid_lat": 30.90, "centroid_lng": 75.85, "is_state_total": True},
    {"district_id": 2, "district_name": "Amritsar",   "state_name": "Punjab", "centroid_lat": 31.63, "centroid_lng": 74.87, "is_state_total": False},
    {"district_id": 3, "district_name": "Bathinda",   "state_name": "Punjab", "centroid_lat": 30.21, "centroid_lng": 74.95, "is_state_total": False},
    {"district_id": 4, "district_name": "Ferozepur",  "state_name": "Punjab", "centroid_lat": 30.92, "centroid_lng": 74.61, "is_state_total": False},
    {"district_id": 5, "district_name": "Gurdaspur",  "state_name": "Punjab", "centroid_lat": 32.04, "centroid_lng": 75.41, "is_state_total": False},
    {"district_id": 6, "district_name": "Hoshiarpur", "state_name": "Punjab", "centroid_lat": 31.53, "centroid_lng": 75.91, "is_state_total": False},
    {"district_id": 7, "district_name": "Jalandhar",  "state_name": "Punjab", "centroid_lat": 31.33, "centroid_lng": 75.58, "is_state_total": False},
    {"district_id": 8, "district_name": "Kapurthala", "state_name": "Punjab", "centroid_lat": 31.38, "centroid_lng": 75.38, "is_state_total": False},
    {"district_id": 9, "district_name": "Ludhiana",   "state_name": "Punjab", "centroid_lat": 30.90, "centroid_lng": 75.85, "is_state_total": False},
    {"district_id": 10, "district_name": "Mansa",     "state_name": "Punjab", "centroid_lat": 29.99, "centroid_lng": 75.39, "is_state_total": False},
    {"district_id": 11, "district_name": "Moga",      "state_name": "Punjab", "centroid_lat": 30.82, "centroid_lng": 75.17, "is_state_total": False},
    {"district_id": 12, "district_name": "Patiala",   "state_name": "Punjab", "centroid_lat": 30.34, "centroid_lng": 76.39, "is_state_total": False},
    {"district_id": 13, "district_name": "Sangrur",   "state_name": "Punjab", "centroid_lat": 30.25, "centroid_lng": 75.84, "is_state_total": False},
]

# ---------- Crops ----------
CROPS = [
    {"crop_id": 1, "crop_name": "Rice", "crop_category": "cereal", "season": "kharif", "gdd_base_temp_c": 10.0},
    {"crop_id": 2, "crop_name": "Wheat", "crop_category": "cereal", "season": "rabi", "gdd_base_temp_c": 5.0},
    {"crop_id": 3, "crop_name": "Cotton", "crop_category": "fibre", "season": "kharif", "gdd_base_temp_c": 15.5},
    {"crop_id": 4, "crop_name": "Maize", "crop_category": "cereal", "season": "kharif", "gdd_base_temp_c": 10.0},
    {"crop_id": 5, "crop_name": "Potato", "crop_category": "vegetable", "season": "rabi", "gdd_base_temp_c": 7.0},
    {"crop_id": 6, "crop_name": "Tomato", "crop_category": "vegetable", "season": "rabi", "gdd_base_temp_c": 10.0},
    {"crop_id": 7, "crop_name": "Chillies", "crop_category": "vegetable", "season": "kharif", "gdd_base_temp_c": 12.0},
    {"crop_id": 8, "crop_name": "Brinjal", "crop_category": "vegetable", "season": "kharif", "gdd_base_temp_c": 12.0},
    {"crop_id": 9, "crop_name": "Onion", "crop_category": "vegetable", "season": "rabi", "gdd_base_temp_c": 8.0},
    {"crop_id": 10, "crop_name": "Okra", "crop_category": "vegetable", "season": "kharif", "gdd_base_temp_c": 13.0},
    {"crop_id": 11, "crop_name": "Cole Crops", "crop_category": "vegetable", "season": "rabi", "gdd_base_temp_c": 5.0},
    {"crop_id": 12, "crop_name": "Sugarcane", "crop_category": "cash", "season": "perennial", "gdd_base_temp_c": 12.0},
    {"crop_id": 13, "crop_name": "Mustard", "crop_category": "oilseed", "season": "rabi", "gdd_base_temp_c": 5.0},
    {"crop_id": 14, "crop_name": "Green Gram", "crop_category": "pulse", "season": "kharif", "gdd_base_temp_c": 11.0},
    {"crop_id": 15, "crop_name": "Basmati Rice", "crop_category": "cereal", "season": "kharif", "gdd_base_temp_c": 10.0},
]

# ---------- Active Ingredients ----------
ACTIVE_INGREDIENTS = [
    # ai_id, name, category, cas, moa, who, pan, stockholm, india_status, description
    (1, "Imidacloprid", "Insecticide", "138261-41-3", "IRAC 4A Neonicotinoid", "II", False, False, "registered", "Systemic neonicotinoid used against sucking pests in cotton, rice and vegetables."),
    (2, "Thiamethoxam", "Insecticide", "153719-23-4", "IRAC 4A Neonicotinoid", "II", False, False, "registered", "Broad-spectrum neonicotinoid effective on whiteflies, jassids and BPH."),
    (3, "Acetamiprid", "Insecticide", "135410-20-7", "IRAC 4A Neonicotinoid", "II", False, False, "registered", "Foliar neonicotinoid widely used on cotton and chillies."),
    (4, "Clothianidin", "Insecticide", "210880-92-5", "IRAC 4A Neonicotinoid", "II", True, False, "registered", "High-efficacy neonicotinoid; PAN HHP listed."),
    (5, "Chlorpyrifos", "Insecticide", "2921-88-2", "IRAC 1B Organophosphate", "II", True, False, "restricted", "Broad-spectrum OP, restricted in India; banned in EU."),
    (6, "Profenofos", "Insecticide", "41198-08-7", "IRAC 1B Organophosphate", "II", True, False, "registered", "OP used heavily on cotton bollworms."),
    (7, "Quinalphos", "Insecticide", "13593-03-8", "IRAC 1B Organophosphate", "II", True, False, "registered", "OP active against borers and chewing pests."),
    (8, "Cypermethrin", "Insecticide", "52315-07-8", "IRAC 3A Pyrethroid", "II", False, False, "registered", "Synthetic pyrethroid, contact insecticide."),
    (9, "Lambda-cyhalothrin", "Insecticide", "91465-08-6", "IRAC 3A Pyrethroid", "II", True, False, "registered", "Photostable pyrethroid; PAN HHP listed."),
    (10, "Deltamethrin", "Insecticide", "52918-63-5", "IRAC 3A Pyrethroid", "II", False, False, "registered", "Low-dose pyrethroid for foliar pests."),
    (11, "Diafenthiuron", "Insecticide", "80060-09-9", "IRAC 12A", "II", False, False, "registered", "ProInsecticide active on whitefly and mites."),
    (12, "Buprofezin", "Insecticide", "69327-76-0", "IRAC 16", "III", False, False, "registered", "Chitin-synthesis inhibitor — selective on hoppers and whitefly."),
    (13, "Pymetrozine", "Insecticide", "123312-89-0", "IRAC 9B", "III", False, False, "registered", "Selective anti-feedant; ESG-favourable on BPH and whitefly."),
    (14, "Chlorantraniliprole", "Insecticide", "500008-45-7", "IRAC 28 Diamide", "U", False, False, "registered", "Diamide — high efficacy on lepidoptera, low mammalian toxicity."),
    (15, "Flubendiamide", "Insecticide", "272451-65-7", "IRAC 28 Diamide", "U", False, False, "registered", "Diamide insecticide for borer complex."),
    (16, "Emamectin benzoate", "Insecticide", "155569-91-8", "IRAC 6 Avermectin", "II", False, False, "registered", "Avermectin for lepidoptera and thrips."),
    (17, "Spinosad", "Insecticide", "168316-95-8", "IRAC 5 Spinosyn", "III", False, False, "registered", "Bio-derived spinosyn, ESG-favourable."),
    (18, "Fipronil", "Insecticide", "120068-37-3", "IRAC 2B Phenylpyrazole", "II", True, False, "restricted", "Phenylpyrazole — PAN HHP listed, restricted use."),
    (19, "Dinotefuran", "Insecticide", "165252-70-0", "IRAC 4A Neonicotinoid", "III", False, False, "registered", "Third-gen neonicotinoid, lower bee toxicity than older neonics."),
    (20, "Tricyclazole", "Fungicide", "41814-78-2", "FRAC 16.1", "III", False, False, "registered", "Systemic fungicide for rice blast; EU MRL very low for basmati."),
    (21, "Azoxystrobin", "Fungicide", "131860-33-8", "FRAC 11 Strobilurin", "U", False, False, "registered", "Broad-spectrum strobilurin fungicide."),
    (22, "Difenoconazole", "Fungicide", "119446-68-3", "FRAC 3 Triazole", "II", False, False, "registered", "Triazole fungicide for rusts and blights."),
    (23, "Propiconazole", "Fungicide", "60207-90-1", "FRAC 3 Triazole", "II", False, False, "registered", "Triazole used in cereals."),
    (24, "Mancozeb", "Fungicide", "8018-01-7", "FRAC M3", "U", True, False, "registered", "Contact dithiocarbamate, PAN HHP listed."),
    (25, "Carbendazim", "Fungicide", "10605-21-7", "FRAC 1 Benzimidazole", "U", True, False, "registered", "Benzimidazole — PAN HHP and reproductive toxin."),
    (26, "Hexaconazole", "Fungicide", "79983-71-4", "FRAC 3 Triazole", "III", False, False, "registered", "Triazole used in rice sheath blight."),
    (27, "Copper Oxychloride", "Fungicide", "1332-40-7", "FRAC M1", "III", False, False, "registered", "Contact copper fungicide."),
    (28, "Glyphosate", "Herbicide", "1071-83-6", "HRAC 9", "III", False, False, "restricted", "Non-selective herbicide; restricted in India."),
    (29, "Pendimethalin", "Herbicide", "40487-42-1", "HRAC 3", "II", False, False, "registered", "Pre-emergent herbicide for grasses."),
    (30, "Pretilachlor", "Herbicide", "51218-49-6", "HRAC 15", "III", False, False, "registered", "Rice herbicide for transplanted paddy."),
    (31, "Sulfosulfuron", "Herbicide", "141776-32-1", "HRAC 2", "U", False, False, "registered", "Sulfonylurea for wheat."),
    (32, "2-4-D", "Herbicide", "94-75-7", "HRAC 4", "II", False, False, "registered", "Auxin-mimicking selective herbicide."),
    (33, "Atrazine", "Herbicide", "1912-24-9", "HRAC 5", "III", True, False, "registered", "Triazine herbicide; PAN HHP listed."),
    (34, "Gibberellic Acid", "PGR", "77-06-5", "Plant Growth Regulator", "U", False, False, "registered", "PGR for fruit set and tillering."),
    (35, "Trichoderma viride", "Bio", None, "Biocontrol Agent", "U", False, False, "registered", "Biocontrol fungus, ESG-positive."),
]

# ---------- Products (~50) ----------
PRODUCTS = [
    (1, "Imidacloprid 17.8% SL", 1, 17.8, "SL", 982, "Bayer"),
    (2, "Imidacloprid 30.5% SC", 1, 30.5, "SC", 1840, "UPL"),
    (3, "Thiamethoxam 25% WG", 2, 25.0, "WG", 3200, "Syngenta"),
    (4, "Thiamethoxam 30% FS", 2, 30.0, "FS", 4100, "Bayer"),
    (5, "Acetamiprid 20% SP", 3, 20.0, "SP", 1450, "Rallis"),
    (6, "Clothianidin 50% WDG", 4, 50.0, "WDG", 5600, "Sumitomo"),
    (7, "Chlorpyrifos 20% EC", 5, 20.0, "EC", 420, "Dhanuka"),
    (8, "Chlorpyrifos 50% EC", 5, 50.0, "EC", 720, "PI Industries"),
    (9, "Profenofos 50% EC", 6, 50.0, "EC", 880, "Syngenta"),
    (10, "Quinalphos 25% EC", 7, 25.0, "EC", 520, "Coromandel"),
    (11, "Cypermethrin 10% EC", 8, 10.0, "EC", 285, "UPL"),
    (12, "Cypermethrin 25% EC", 8, 25.0, "EC", 540, "Dhanuka"),
    (13, "Lambda-cyhalothrin 5% EC", 9, 5.0, "EC", 690, "Syngenta"),
    (14, "Deltamethrin 2.8% EC", 10, 2.8, "EC", 410, "Bayer"),
    (15, "Diafenthiuron 50% WP", 11, 50.0, "WP", 2800, "Syngenta"),
    (16, "Buprofezin 25% SC", 12, 25.0, "SC", 1450, "Nichino"),
    (17, "Pymetrozine 50% WG", 13, 50.0, "WG", 4200, "Syngenta"),
    (18, "Chlorantraniliprole 18.5% SC", 14, 18.5, "SC", 6800, "FMC"),
    (19, "Chlorantraniliprole 0.4% GR", 14, 0.4, "GR", 510, "FMC"),
    (20, "Flubendiamide 480 SC", 15, 39.35, "SC", 5200, "Bayer"),
    (21, "Emamectin benzoate 5% SG", 16, 5.0, "SG", 4150, "Syngenta"),
    (22, "Spinosad 45% SC", 17, 45.0, "SC", 6300, "Corteva"),
    (23, "Fipronil 5% SC", 18, 5.0, "SC", 720, "BASF"),
    (24, "Fipronil 0.3% GR", 18, 0.3, "GR", 285, "Bayer"),
    (25, "Dinotefuran 20% SG", 19, 20.0, "SG", 3200, "Mitsui"),
    (26, "Tricyclazole 75% WP", 20, 75.0, "WP", 1850, "PI Industries"),
    (27, "Tricyclazole 18% + Mancozeb 62% WP", 20, 80.0, "WP", 1450, "Indofil"),
    (28, "Azoxystrobin 23% SC", 21, 23.0, "SC", 4200, "Syngenta"),
    (29, "Difenoconazole 25% EC", 22, 25.0, "EC", 1980, "Syngenta"),
    (30, "Propiconazole 25% EC", 23, 25.0, "EC", 1240, "Adama"),
    (31, "Mancozeb 75% WP", 24, 75.0, "WP", 380, "UPL"),
    (32, "Mancozeb 75% WG", 24, 75.0, "WG", 410, "Indofil"),
    (33, "Carbendazim 50% WP", 25, 50.0, "WP", 520, "BASF"),
    (34, "Hexaconazole 5% SC", 26, 5.0, "SC", 680, "Rallis"),
    (35, "Copper Oxychloride 50% WP", 27, 50.0, "WP", 320, "Indofil"),
    (36, "Glyphosate 41% SL", 28, 41.0, "SL", 385, "UPL"),
    (37, "Glyphosate 71% SG", 28, 71.0, "SG", 690, "Excel Crop Care"),
    (38, "Pendimethalin 30% EC", 29, 30.0, "EC", 410, "BASF"),
    (39, "Pendimethalin 38.7% CS", 29, 38.7, "CS", 690, "BASF"),
    (40, "Pretilachlor 50% EC", 30, 50.0, "EC", 580, "Syngenta"),
    (41, "Pretilachlor 30.7% EW", 30, 30.7, "EW", 520, "UPL"),
    (42, "Sulfosulfuron 75% WG", 31, 75.0, "WG", 4200, "Bayer"),
    (43, "2-4-D Amine Salt 58% SL", 32, 58.0, "SL", 320, "Atul"),
    (44, "2-4-D Ethyl Ester 38% EC", 32, 38.0, "EC", 290, "Crystal"),
    (45, "Atrazine 50% WP", 33, 50.0, "WP", 380, "Syngenta"),
    (46, "Gibberellic Acid 0.001% L", 34, 0.001, "L", 240, "Sumitomo"),
    (47, "Gibberellic Acid 40% WSG", 34, 40.0, "WSG", 1850, "Valent"),
    (48, "Trichoderma viride 1% WP", 35, 1.0, "WP", 290, "Multiplex"),
    (49, "Imidacloprid 70% WG", 1, 70.0, "WG", 3800, "Bayer"),
    (50, "Acetamiprid 5% + Lambda-cyhalothrin 1% EC", 3, 6.0, "EC", 580, "Sumitomo"),
]

# ---------- Pests ----------
PESTS = [
    (1, "Brown Plant Hopper", "BPH", "Rice;Basmati Rice", "Major sucking pest of rice causing hopperburn"),
    (2, "Whitefly", "WF", "Cotton;Tomato;Brinjal", "Vector of leaf curl virus, major cotton pest"),
    (3, "Pink Bollworm", "PBW", "Cotton", "Bollworm causing direct yield loss in cotton"),
    (4, "Yellow Stem Borer", "YSB", "Rice;Basmati Rice", "Bores into rice stems causing deadheart"),
    (5, "Aphids", "APH", "Mustard;Wheat;Potato", "Sucking pest affecting multiple crops"),
    (6, "Thrips", "THR", "Chillies;Onion;Cotton", "Sucking pest, vector of viral diseases"),
    (7, "Fruit Borer", "FB", "Tomato;Brinjal;Okra", "Larvae bore into fruits"),
    (8, "Leaf Folder", "LF", "Rice;Basmati Rice", "Folds rice leaves and feeds inside"),
    (9, "Jassids", "JAS", "Cotton;Okra;Brinjal", "Leafhopper causing hopperburn"),
    (10, "Armyworm", "AW", "Maize;Rice;Wheat", "Defoliating caterpillar"),
]

ESG_RULES = [
    (1, "WHO_IA_IB", "WHO Class Ia/Ib Ban", "Molecule classified extremely or highly hazardous by WHO", "RED", 1),
    (2, "PAN_HHP", "PAN Highly Hazardous Listing", "Molecule on PAN International Highly Hazardous Pesticide list", "AMBER", 1),
    (3, "STOCKHOLM_POP", "Stockholm POP", "Persistent Organic Pollutant under Stockholm Convention", "RED", 1),
    (4, "EU_BANNED", "EU Non-Approval", "Molecule not approved or banned in the EU", "RED", 1),
    (5, "EU_RESTRICTED", "EU Restricted Use", "Molecule has restricted approval in the EU", "AMBER", 1),
    (6, "MRL_EXCEEDED", "MRL Risk", "Typical residue at recommended dose may exceed target market MRL", "AMBER", 1),
    (7, "INDIA_BANNED", "India Banned", "Molecule banned by CIBRC in India", "RED", 1),
    (8, "INDIA_RESTRICTED", "India Restricted", "Molecule restricted by CIBRC in India", "AMBER", 1),
]


def _build_regulatory_status():
    """Build regulatory_status rows for 35 molecules across IN/EU/US/JP."""
    rows = []
    # neonics restricted/banned in EU
    eu_banned = {5}  # Chlorpyrifos
    eu_restricted = {1, 2, 4, 18, 20, 24, 25, 33}  # neonics, fipronil, tricyclazole, mancozeb, carbendazim, atrazine
    us_banned = {5, 33}
    jp_restricted = {20, 25}
    for a in ACTIVE_INGREDIENTS:
        ai_id = a[0]
        india_status = a[8]
        for jur in ("IN", "EU", "US", "JP"):
            if jur == "IN":
                status = india_status
                notes = f"CIBRC status: {india_status}"
            elif jur == "EU":
                if ai_id in eu_banned:
                    status = "banned"
                    notes = "Non-approval under EU regulation; reauthorisation rejected."
                elif ai_id in eu_restricted:
                    status = "restricted"
                    notes = "Restricted EU use; outdoor / open-field use prohibited or limited."
                else:
                    status = "registered"
                    notes = "Approved in EU."
            elif jur == "US":
                if ai_id in us_banned:
                    status = "restricted"
                    notes = "EPA cancellation of food-use registrations."
                else:
                    status = "registered"
                    notes = "EPA registered."
            else:  # JP
                if ai_id in jp_restricted:
                    status = "restricted"
                    notes = "Restricted MRLs (esp. basmati rice imports)."
                else:
                    status = "registered"
                    notes = "Japan registered."
            rows.append({
                "ai_id": ai_id,
                "jurisdiction": jur,
                "status": status,
                "effective_date": "2024-01-01",
                "notes": notes,
            })
    return rows


def _build_mrl():
    """20 common molecule × crop MRL rows across markets."""
    combos = [
        (1, 1), (1, 3), (1, 15),  # Imidacloprid x rice/cotton/basmati
        (2, 3), (2, 1),
        (5, 1), (5, 3),  # Chlorpyrifos very low EU
        (20, 1), (20, 15),  # Tricyclazole basmati
        (25, 1), (25, 2),  # Carbendazim
        (24, 3), (24, 5),  # Mancozeb
        (14, 1), (14, 3),  # Chlorantraniliprole — safe
        (17, 7), (17, 6),  # Spinosad
        (28, 2),  # Glyphosate wheat
        (33, 4),  # Atrazine maize
        (13, 1),  # Pymetrozine rice
    ]
    rows = []
    low_eu = {(5, 1): 0.01, (5, 3): 0.01, (20, 15): 0.01, (20, 1): 0.01, (25, 1): 0.02, (25, 2): 0.1, (24, 3): 2.0, (24, 5): 0.3, (33, 4): 0.05}
    for ai_id, crop_id in combos:
        if (ai_id, crop_id) in low_eu:
            eu = low_eu[(ai_id, crop_id)]
        else:
            eu = round(random.uniform(0.1, 5.0), 3)
        us = round(eu * random.uniform(1.5, 8.0), 3)
        jp = round(eu * random.uniform(0.8, 3.0), 3)
        ind = round(max(eu, 0.05) * random.uniform(1.0, 5.0), 3)
        for country, val in (("EU", eu), ("US", us), ("JP", jp), ("IN", ind)):
            rows.append({"ai_id": ai_id, "crop_id": crop_id, "country_code": country, "mrl_mg_per_kg": val})
    return rows


def _build_consumption():
    """Generate consumption rows for each district x AI x crop combination."""
    # primary AI for each crop
    crop_ai_map = {
        1: [1, 2, 13, 17, 20, 21, 26, 30, 41, 14],  # Rice
        15: [20, 26, 21, 30, 14, 13],  # Basmati rice
        3: [1, 2, 3, 4, 11, 15, 9, 14, 16, 24],  # Cotton
        4: [29, 33, 32, 24, 27, 14],  # Maize
        2: [29, 31, 32, 22, 5],  # Wheat
        5: [29, 38, 22, 25],  # Potato
        6: [3, 14, 22, 11, 17],
        7: [3, 16, 22, 17],
        8: [3, 11, 14, 22],
        9: [11, 16, 22, 17],
        10: [3, 14, 16, 22],
        11: [22, 24, 27],
        12: [34, 22, 33],
        13: [3, 8, 22, 21],
        14: [1, 8, 21],
    }
    price_map = {p[2]: p[5] for p in PRODUCTS}
    rows = []
    districts = [d["district_id"] for d in DISTRICTS if d["district_id"] != 1]
    for d_id in districts:
        # bias volumes per district
        bias = 1.0
        if d_id in (3, 9, 13):  # Bathinda, Ludhiana, Sangrur — heavy
            bias = 1.6
        elif d_id in (10, 11):
            bias = 0.6
        cotton_heavy = d_id in (3, 4, 10)
        rice_heavy = d_id in (9, 13, 7, 12)
        for crop_id, ai_ids in crop_ai_map.items():
            for ai_id in ai_ids:
                vol = random.uniform(0.5, 30.0) * bias
                if cotton_heavy and crop_id == 3:
                    vol *= random.uniform(1.5, 2.5)
                if rice_heavy and crop_id in (1, 15):
                    vol *= random.uniform(1.3, 2.0)
                vol = round(vol, 3)
                price = price_map.get(ai_id, 800)
                # value_inr_lakh = (KL * 1000 L/KL * INR/L) / 100,000 = KL * price / 100
                value = round(vol * price / 100, 2)
                rows.append({
                    "district_id": d_id,
                    "ai_id": ai_id,
                    "crop_id": crop_id,
                    "year": 2024,
                    "volume_kl": vol,
                    "value_inr_lakh": value,
                })
    # state-total rows: sum across districts
    from collections import defaultdict
    agg = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        key = (r["ai_id"], r["crop_id"])
        agg[key][0] += r["volume_kl"]
        agg[key][1] += r["value_inr_lakh"]
    for (ai_id, crop_id), (vol, val) in agg.items():
        rows.append({
            "district_id": 1,
            "ai_id": ai_id,
            "crop_id": crop_id,
            "year": 2024,
            "volume_kl": round(vol, 3),
            "value_inr_lakh": round(val, 2),
        })
    return rows


def _build_forecasts():
    """12-month forward forecasts for top 15 molecules x 12 districts."""
    top_ais = [1, 2, 3, 5, 8, 13, 14, 17, 20, 21, 22, 24, 28, 29, 30]
    districts = [d["district_id"] for d in DISTRICTS if d["district_id"] != 1]
    today = date.today().replace(day=1)
    rows = []
    cat_map = {a[0]: a[2] for a in ACTIVE_INGREDIENTS}
    for ai_id in top_ais:
        cat = cat_map.get(ai_id, "Insecticide")
        for d_id in districts:
            for m in range(12):
                target = today.replace(day=1)
                year = target.year + (target.month - 1 + m) // 12
                month = (target.month - 1 + m) % 12 + 1
                target_month = date(year, month, 1)
                # Seasonal pattern
                if cat == "Insecticide":
                    factor = 1.5 if month in (6, 7, 8, 9) else 0.6
                elif cat == "Fungicide":
                    factor = 1.6 if month in (7, 8, 9) else 0.5
                elif cat == "Herbicide":
                    factor = 1.4 if month in (5, 6, 11, 12) else 0.7
                else:
                    factor = 1.0
                base = random.uniform(5, 40) * factor
                pred = round(base, 3)
                rows.append({
                    "ai_id": ai_id,
                    "district_id": d_id,
                    "target_month": target_month.isoformat(),
                    "predicted_volume": pred,
                    "lower_ci": round(pred * 0.8, 3),
                    "upper_ci": round(pred * 1.2, 3),
                    "demand_index": "HIGH" if pred > 25 else ("MEDIUM" if pred > 12 else "LOW"),
                })
    return rows


def _build_pest_risk():
    """Weekly pest-risk rows for next 12 weeks per district x pest."""
    rows = []
    districts = [d["district_id"] for d in DISTRICTS if d["district_id"] != 1]
    today = date.today()
    # Bias: BPH high in Sangrur(13), Ludhiana(9). Whitefly high in Bathinda(3).
    bias_map = {
        (1, 13): 7.8, (1, 9): 7.4, (1, 7): 6.8,
        (2, 3): 7.9, (2, 4): 6.7, (2, 10): 6.4,
        (3, 3): 7.2, (3, 4): 6.5,
        (4, 13): 6.4, (4, 9): 6.0,
        (5, 12): 5.5, (5, 2): 4.8,
        (6, 7): 6.2, (6, 8): 5.4,
        (7, 9): 5.5, (7, 11): 4.6,
        (8, 13): 5.8, (8, 7): 5.2,
        (9, 3): 6.5, (9, 4): 5.3,
        (10, 4): 5.0, (10, 7): 4.8,
    }
    pest_crops = {p[0]: [c.strip() for c in p[3].split(";")] for p in PESTS}
    crop_id_map = {c["crop_name"]: c["crop_id"] for c in CROPS}
    for pest_id, crops_for in pest_crops.items():
        crop_ids = [crop_id_map[c] for c in crops_for if c in crop_id_map]
        for d_id in districts:
            base = bias_map.get((pest_id, d_id), random.uniform(1.5, 4.5))
            for week in range(12):
                # Build a curve that rises then plateaus
                w_factor = 1 + 0.15 * (week % 6)
                score = min(10.0, round(base * w_factor / 1.0 + random.uniform(-0.4, 0.4), 2))
                level = "LOW" if score < 3 else ("MODERATE" if score < 5 else ("HIGH" if score < 7.5 else "SEVERE"))
                for crop_id in crop_ids[:1]:  # one crop per pest for simplicity
                    rows.append({
                        "district_id": d_id,
                        "pest_id": pest_id,
                        "crop_id": crop_id,
                        "week_start": (today + timedelta(weeks=week)).isoformat(),
                        "risk_score": score,
                        "risk_level": level,
                    })
    return rows


def _build_molecule_recommendations():
    """Pest x crop -> ranked molecules."""
    rows = []
    # (pest_id, crop_id, [(ai_id, efficacy, esg, rationale)])
    recs = {
        (1, 1): [  # BPH x Rice
            (13, 90, 85, "Selective anti-feedant — ESG-positive, low bee toxicity. Rotate every 2 sprays."),
            (12, 88, 82, "IGR mode of action — preserves natural enemies. Resistance management partner."),
            (19, 85, 70, "Third-gen neonicotinoid — lower bee impact than imidacloprid."),
            (1, 80, 55, "High efficacy but EU-restricted and neonic — rotate carefully."),
            (5, 78, 25, "Cheap OP — RED in EU. Avoid for basmati export."),
        ],
        (1, 15): [
            (13, 90, 85, "Best for export-bound basmati; ESG-safe."),
            (12, 88, 82, "IGR — fits residue-conscious basmati."),
            (14, 85, 90, "Diamide — extremely low residue."),
        ],
        (2, 3): [  # Whitefly x Cotton
            (11, 92, 80, "Diafenthiuron — excellent on whitefly, IRAC 12A — resistance rotation partner."),
            (13, 88, 85, "Pymetrozine — anti-feedant, very ESG-friendly."),
            (15, 80, 78, "Diamide — pairs with diafenthiuron for resistance rotation."),
            (2, 78, 50, "Thiamethoxam — neonic, EU-restricted for cotton."),
            (1, 75, 55, "Imidacloprid — neonic, watch ESG positioning."),
        ],
        (3, 3): [  # Pink Bollworm x Cotton
            (14, 92, 90, "Chlorantraniliprole — diamide, excellent on bollworm complex."),
            (15, 88, 85, "Flubendiamide — strong PBW efficacy."),
            (16, 85, 80, "Emamectin benzoate — ovicidal-larvicidal action."),
            (6, 75, 40, "Profenofos — OP, traditional but high HHP risk."),
        ],
        (4, 1): [  # YSB x Rice
            (14, 92, 90, "Chlorantraniliprole GR — gold-standard for YSB."),
            (15, 88, 85, "Flubendiamide — diamide rotation partner."),
            (7, 70, 45, "Quinalphos — OP, older chemistry."),
        ],
        (5, 13): [  # Aphids x Mustard
            (3, 88, 65, "Acetamiprid — systemic, controls aphid colonies fast."),
            (1, 85, 55, "Imidacloprid — robust on aphids, watch EU MRL."),
            (13, 80, 85, "Pymetrozine — anti-feedant, ESG-positive option."),
        ],
        (6, 7): [  # Thrips x Chillies
            (16, 90, 80, "Emamectin benzoate — strong thrips efficacy."),
            (17, 88, 90, "Spinosad — bio-derived, ESG-positive."),
            (18, 75, 35, "Fipronil — RED in many markets, last resort."),
        ],
        (7, 6): [  # Fruit Borer x Tomato
            (14, 92, 90, "Chlorantraniliprole — best-in-class for tomato fruit borer."),
            (16, 88, 80, "Emamectin benzoate — ovicidal action."),
            (15, 85, 82, "Flubendiamide — diamide alternative."),
        ],
        (8, 1): [  # Leaf folder x Rice
            (14, 90, 90, "Chlorantraniliprole — diamide."),
            (16, 85, 78, "Emamectin benzoate."),
            (12, 80, 82, "Buprofezin — IGR partner."),
        ],
        (9, 3): [  # Jassids x Cotton
            (1, 85, 55, "Imidacloprid 17.8% SL — classic on jassids."),
            (2, 85, 55, "Thiamethoxam — similar profile."),
            (13, 82, 85, "Pymetrozine — ESG-safer alternative."),
        ],
        (10, 4): [  # Armyworm x Maize
            (14, 92, 90, "Chlorantraniliprole — gold standard for fall armyworm."),
            (16, 88, 80, "Emamectin benzoate."),
            (17, 85, 88, "Spinosad — ESG-positive."),
        ],
    }
    for (pest_id, crop_id), items in recs.items():
        for rank, (ai_id, eff, esg, rat) in enumerate(items, start=1):
            rows.append({
                "pest_id": pest_id,
                "crop_id": crop_id,
                "ai_id": ai_id,
                "efficacy_pct": eff,
                "esg_score": esg,
                "rank": rank,
                "rationale": rat + " Always rotate MoA every 2-3 sprays to manage resistance.",
            })
    return rows


def _build_stock_recommendations():
    """For top 10 molecules — district-level priorities for next 12 weeks."""
    top_ais = [1, 2, 14, 13, 11, 17, 20, 22, 28, 30]
    rows = []
    districts = [d["district_id"] for d in DISTRICTS if d["district_id"] != 1]
    for ai_id in top_ais:
        for d_id in districts:
            # bias high in heavy districts
            base = random.uniform(30, 70)
            if d_id in (3, 9, 13):
                base += random.uniform(15, 25)
            if d_id in (10, 11):
                base -= random.uniform(5, 15)
            score = round(min(100, max(0, base)), 2)
            if score > 75:
                action = "ACT_NOW"
            elif score >= 50:
                action = "MONITOR"
            else:
                action = "HOLD"
            units = round(random.uniform(2000, 15000) * (score / 50), 2)
            reasoning_parts = []
            if score > 75:
                reasoning_parts.append("High forecasted demand & pest pressure")
            elif score >= 50:
                reasoning_parts.append("Moderate demand building")
            else:
                reasoning_parts.append("Below-average demand horizon")
            if ai_id in (1, 2):
                reasoning_parts.append("ESG headwind in EU — favour domestic placement")
            elif ai_id in (13, 14, 17):
                reasoning_parts.append("ESG-safe — defensible against rotation pressure")
            rows.append({
                "ai_id": ai_id,
                "district_id": d_id,
                "recommended_units": units,
                "priority_score": score,
                "action": action,
                "reasoning": ". ".join(reasoning_parts) + ".",
                "horizon_weeks": 12,
            })
    return rows


async def seed_all(db, force: bool = False):
    """Seed all collections. Idempotent unless force=True."""
    # Drop if force
    if force:
        for coll in [
            "districts", "crops", "active_ingredients", "products", "pests",
            "consumption", "forecasts", "pest_risk", "esg_rules", "mrl",
            "regulatory_status", "molecule_recommendations", "stock_recommendations",
        ]:
            await db[coll].drop()

    # Districts
    if await db.districts.count_documents({}) == 0:
        await db.districts.insert_many([dict(d) for d in DISTRICTS])

    # Crops
    if await db.crops.count_documents({}) == 0:
        await db.crops.insert_many([dict(c) for c in CROPS])

    # Active ingredients
    if await db.active_ingredients.count_documents({}) == 0:
        ais = []
        for ai in ACTIVE_INGREDIENTS:
            ais.append({
                "ai_id": ai[0], "ai_name": ai[1], "category": ai[2], "cas_number": ai[3],
                "moa_class": ai[4], "who_hazard_class": ai[5], "pan_hhp_flag": ai[6],
                "stockholm_pop_flag": ai[7], "india_status": ai[8], "description": ai[9],
            })
        await db.active_ingredients.insert_many(ais)

    # Products
    if await db.products.count_documents({}) == 0:
        prods = [{
            "product_id": p[0], "product_name": p[1], "ai_id": p[2],
            "concentration_pct": p[3], "formulation_type": p[4],
            "ndp_price_inr": p[5], "manufacturer": p[6],
        } for p in PRODUCTS]
        await db.products.insert_many(prods)

    # Pests
    if await db.pests.count_documents({}) == 0:
        await db.pests.insert_many([{
            "pest_id": p[0], "pest_name": p[1], "pest_code": p[2],
            "affected_crops": p[3], "description": p[4],
        } for p in PESTS])

    # ESG rules
    if await db.esg_rules.count_documents({}) == 0:
        await db.esg_rules.insert_many([{
            "rule_id": r[0], "rule_code": r[1], "rule_name": r[2],
            "description": r[3], "severity": r[4], "version": r[5],
            "valid_from": "2024-01-01", "valid_to": None,
        } for r in ESG_RULES])

    # Regulatory status
    if await db.regulatory_status.count_documents({}) == 0:
        await db.regulatory_status.insert_many(_build_regulatory_status())

    # MRL
    if await db.mrl.count_documents({}) == 0:
        await db.mrl.insert_many(_build_mrl())

    # Consumption
    if await db.consumption.count_documents({}) == 0:
        await db.consumption.insert_many(_build_consumption())

    # Forecasts
    if await db.forecasts.count_documents({}) == 0:
        await db.forecasts.insert_many(_build_forecasts())

    # Pest risk
    if await db.pest_risk.count_documents({}) == 0:
        await db.pest_risk.insert_many(_build_pest_risk())

    # Molecule recommendations
    if await db.molecule_recommendations.count_documents({}) == 0:
        await db.molecule_recommendations.insert_many(_build_molecule_recommendations())

    # Stock recommendations
    if await db.stock_recommendations.count_documents({}) == 0:
        await db.stock_recommendations.insert_many(_build_stock_recommendations())

    # Users (demo)
    await db.users.create_index("email", unique=True)
    await _seed_users(db)


async def _seed_users(db):
    import uuid
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@agrointel.in")
    admin_pwd = os.environ.get("ADMIN_PASSWORD", "Admin@123")
    analyst_email = os.environ.get("ANALYST_EMAIL", "analyst@agrointel.in")
    analyst_pwd = os.environ.get("ANALYST_PASSWORD", "Analyst@123")
    for email, pwd, name, role, company in [
        (admin_email, admin_pwd, "Admin User", "admin", "AgroIntel"),
        (analyst_email, analyst_pwd, "Demo Analyst", "analyst", "Demo Agrochem Co"),
    ]:
        existing = await db.users.find_one({"email": email})
        if existing is None:
            await db.users.insert_one({
                "id": str(uuid.uuid4()),
                "email": email,
                "hashed_password": hash_password(pwd),
                "full_name": name,
                "role": role,
                "company": company,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        else:
            # Re-sync password if changed in .env
            from .auth import verify_password
            if not verify_password(pwd, existing.get("hashed_password", "")):
                await db.users.update_one(
                    {"email": email},
                    {"$set": {"hashed_password": hash_password(pwd)}},
                )


async def get_counts(db) -> dict:
    out = {}
    for coll in [
        "districts", "crops", "active_ingredients", "products", "pests",
        "consumption", "forecasts", "pest_risk", "esg_rules", "mrl",
        "regulatory_status", "molecule_recommendations", "stock_recommendations",
        "users",
    ]:
        out[coll] = await db[coll].count_documents({})
    return out
