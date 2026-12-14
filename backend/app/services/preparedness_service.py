"""Preparedness checklist generator grounded in verified reference documents."""

from __future__ import annotations

from typing import Any

from app.schemas.risk import PreparednessRequest

EMERGENCY_NUMBERS = [
    {"label": "National Emergency Number (ERSS)", "number": "112", "verified": True},
    {"label": "Medical / Ambulance", "number": "108 / 102", "verified": True},
    {"label": "Fire Services", "number": "101", "verified": True},
    {"label": "State Emergency Operations Center (SEOC)", "number": "1070", "verified": True},
    {"label": "District Emergency Operations Center (DEOC - confirm locally)", "number": "1077", "verified": True},
]

BASE_CHECKLISTS: dict[str, dict[str, list[dict[str, str]]]] = {
    "flood": {
        "before": [
            {
                "id": "fld-b1",
                "task": "Verify whether your building lies in a low-lying floodplain or poor-drainage ward and identify an elevated safe assembly point.",
                "source": "NDMA Flood Guidelines",
            },
            {
                "id": "fld-b2",
                "task": "Assemble a waterproof 72-hour Go-Bag (drinking water 3L/person/day, dry food, prescriptions, ID copies, torch, power bank, whistle).",
                "source": "NDMA / WHO Household Preparedness",
            },
            {
                "id": "fld-b3",
                "task": "Clear courtyard/roof storm drains and elevate main electrical switches, documents, and critical appliances above historical high-water marks.",
                "source": "NDMA Flood Do's & Don'ts",
            },
        ],
        "during": [
            {
                "id": "fld-d1",
                "task": "Follow official DDMA/Police evacuation orders immediately; do not wait for roads to flood.",
                "source": "NDMA Flood Do's & Don'ts",
            },
            {
                "id": "fld-d2",
                "task": "Never walk, swim, or drive through moving floodwater; stay clear of downed wires, transformers, and flooded substations.",
                "source": "NDMA / CWC Safety Advisory",
            },
            {
                "id": "fld-d3",
                "task": "Switch off main electrical supply and close LPG valves before evacuating if safe.",
                "source": "NDMA Flood Do's & Don'ts",
            },
        ],
        "after": [
            {
                "id": "fld-a1",
                "task": "Return only after official clearance; inspect foundations and have wet electrical systems checked by a licensed electrician.",
                "source": "NDMA Post-Flood Recovery",
            },
            {
                "id": "fld-a2",
                "task": "Boil or chlorinate water before drinking and wear sturdy boots/gloves during cleanup to avoid waterborne infections and snakes.",
                "source": "WHO / NDMA Public Health Guidance",
            },
        ],
    },
    "cyclone": {
        "before": [
            {
                "id": "cyc-b1",
                "task": "Secure tin roofing sheets, storm shutters, outdoor signage, and trim weak tree branches near roofs or power lines.",
                "source": "NDMA Cyclone Guidelines",
            },
            {
                "id": "cyc-b2",
                "task": "Confirm your nearest designated Cyclone Shelter and inland travel route with your municipal ward or DDMA.",
                "source": "NDMA Cyclone Do's & Don'ts",
            },
            {
                "id": "cyc-b3",
                "task": "Prepare waterproof document pouches, battery-powered AM/FM radio, 72-hour dry rations, and potable water.",
                "source": "NDMA Cyclone Guidelines",
            },
        ],
        "during": [
            {
                "id": "cyc-d1",
                "task": "Move to an official cyclone shelter or reinforced interior room before gale winds arrive; keep away from glass windows.",
                "source": "NDMA Cyclone Do's & Don'ts",
            },
            {
                "id": "cyc-d2",
                "task": "Do NOT go outside if winds drop suddenly during the calm eye of the cyclone—opposing severe winds resume abruptly.",
                "source": "IMD / NDMA Safety Advisory",
            },
            {
                "id": "cyc-d3",
                "task": "Disconnect main electrical supply and turn off LPG regulators; monitor All India Radio or official SACHET SMS updates.",
                "source": "NDMA Cyclone Guidelines",
            },
        ],
        "after": [
            {
                "id": "cyc-a1",
                "task": "Wait for an official 'All Clear' before leaving shelter; stay clear of hanging cables, coastal surge zones, and damaged poles.",
                "source": "NDMA Cyclone Recovery",
            },
            {
                "id": "cyc-a2",
                "task": "Watch for post-cyclone heavy rain flooding and treat drinking water before consumption.",
                "source": "NDMA / WHO Guidance",
            },
        ],
    },
}

INSTITUTION_ADDONS: dict[str, list[dict[str, str]]] = {
    "household": [
        {"id": "inst-hh1", "task": "Agree on an out-of-district family emergency contact person in case local cellular networks congest.", "source": "NDMA Family Plan"},
    ],
    "school": [
        {"id": "inst-sc1", "task": "Maintain updated offline guardian pickup rosters and suspend outdoor sessions upon IMD Orange/Red alerts.", "source": "NDMA School Safety Policy"},
        {"id": "inst-sc2", "task": "Verify assembly room structural safety and store classroom attendance logs in waterproof sleeves.", "source": "NDMA School Safety Policy"},
    ],
    "college": [
        {"id": "inst-co1", "task": "Issue campus-wide alert bulletins for hostel residents, verify backup generator fuel, and designate floor wardens.", "source": "NDMA Institutional Guidelines"},
    ],
    "hospital": [
        {"id": "inst-ho1", "task": "Verify 72-hour diesel/solar backup for ICUs, elevate oxygen manifolds and pharmacy cold-chain above historical flood marks.", "source": "NDMA Hospital Safety Guidelines"},
        {"id": "inst-ho2", "task": "Pre-arrange inter-facility patient transfer protocols for dialysis/ventilator patients with higher-elevation hospitals.", "source": "NDMA Hospital Safety Guidelines"},
    ],
    "office": [
        {"id": "inst-of1", "task": "Enable remote-work contingency before peak storm/flood warnings and back up local servers off-site.", "source": "NDMA Business Continuity"},
    ],
    "community": [
        {"id": "inst-cm1", "task": "Maintain a consent-based neighborhood registry of vulnerable residents requiring transport or mobility assistance.", "source": "NDMA Community Resilience"},
    ],
}

ACCESSIBILITY_ADDONS: dict[str, dict[str, str]] = {
    "mobility": {
        "id": "acc-mob",
        "task": "Pre-arrange accessible transport and keep spare wheelchair batteries / manual transfer aids ready in dry bags.",
        "source": "NDMA Disability-Inclusive DRR",
    },
    "elderly": {
        "id": "acc-eld",
        "task": "Pack 7-day supply of chronic prescriptions (insulin, cardiac/BP meds) with clear dosage instructions.",
        "source": "NDMA / WHO Inclusive Preparedness",
    },
    "sensory": {
        "id": "acc-sen",
        "task": "Configure visual flash/vibration alert accessories and buddy notification partners for residents with hearing or vision impairment.",
        "source": "NDMA Disability-Inclusive DRR",
    },
}


def generate_preparedness_plan(req: PreparednessRequest, location_name: str, state: str) -> dict[str, Any]:
    hazard_key = "cyclone" if req.disaster_type in ("cyclone", "storm_surge") else "flood"
    sections = BASE_CHECKLISTS[hazard_key]

    before_items = list(sections["before"])
    before_items.extend(INSTITUTION_ADDONS.get(req.profile_type, []))
    for acc in req.accessibility_needs:
        if acc in ACCESSIBILITY_ADDONS:
            before_items.append(ACCESSIBILITY_ADDONS[acc])

    supply_kit = [
        {"item": "Potable drinking water (3L/person/day for 72h)", "category": "Hydration"},
        {"item": "Non-perishable dry rations & ORS packets", "category": "Nutrition"},
        {"item": "Prescribed medications + basic first-aid kit", "category": "Medical"},
        {"item": "Waterproof pouch with IDs, land/medical records, cash", "category": "Documents"},
        {"item": "LED torch, extra batteries, whistle, charged power bank", "category": "Tools"},
        {"item": "Battery-operated AM/FM radio for offline official alerts", "category": "Comms"},
    ]

    return {
        "location_id": req.location_id,
        "location_name": location_name,
        "state": state,
        "disaster_type": req.disaster_type,
        "profile_type": req.profile_type,
        "scenario_level": req.scenario_level,
        "sections": {
            "before": before_items,
            "during": sections["during"],
            "after": sections["after"],
        },
        "supply_kit": supply_kit,
        "emergency_contacts": EMERGENCY_NUMBERS,
        "readiness_disclaimer": (
            "Checklist readiness percentage reflects self-tracked preparedness completion only. "
            "It is NOT a guarantee of physical safety and never replaces official evacuation instructions."
        ),
        "reference_sources": [
            "NDMA India Flood & Cyclone Preparedness Guidelines (ndma.gov.in)",
            "IMD Severe Weather Safety Advisories (mausam.imd.gov.in)",
            "WHO / IFRC Community Emergency Preparedness Reference",
        ],
    }
