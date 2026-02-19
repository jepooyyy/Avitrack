"""
IUCN Red List Status Mapping for Bird Species
AGENTS.md §6.1 Security - Data validation and accuracy

This file provides a mapping of species names to their IUCN Red List conservation status.
Status codes:
- LC = Least Concern
- NT = Near Threatened
- VU = Vulnerable
- EN = Endangered
- CR = Critically Endangered
- EW = Extinct in the Wild
- EX = Extinct

NOTE: This mapping should be verified against the official IUCN Red List database.
Last verified: 2024
Source: IUCN Red List (https://www.iucnredlist.org/)

For "Unidentified" species, no IUCN status is assigned (None).
"""

IUCN_STATUS_MAPPING = {
    # Herons, Egrets, Bitterns (Ardeidae)
    "YELLOW BITTERN": "LC",  # Botaurus stellaris
    "CINNAMON BITTERN": "LC",  # Ixobrychus cinnamomeus
    "BLACK CROWNED NIGHT HERON": "LC",  # Nycticorax nycticorax
    "BLACK BITTERN": "LC",  # Ixobrychus flavicollis
    "RUFOUS NIGHT HERON": "LC",  # Nycticorax caledonicus
    "CHINESE POND HERON": "LC",  # Ardeola bacchus
    "JAVAN POND HERON": "LC",  # Ardeola speciosa
    "CATTLE EGRET": "LC",  # Bubulcus ibis
    "STRIATED (LITTLE GREEN) HERON": "LC",  # Butorides striata
    "STRIATED HERON": "LC",  # Butorides striata
    "LITTLE GREEN HERON": "LC",  # Butorides striata
    "EASTERN REEF EGRET": "LC",  # Egretta sacra
    "CHINESE (SWINHOES) EGRET": "VU",  # Egretta eulophotes - VULNERABLE
    "CHINESE EGRET": "VU",  # Egretta eulophotes - VULNERABLE
    "SWINHOES EGRET": "VU",  # Egretta eulophotes - VULNERABLE
    "LITTLE EGRET": "LC",  # Egretta garzetta
    "INTERMEDIATE EGRET": "LC",  # Ardea intermedia / Mesophoyx intermedia
    "GREAT EGRET": "LC",  # Ardea alba
    "PURPLE HERON": "LC",  # Ardea purpurea
    "GREY HERON": "LC",  # Ardea cinerea
    "PACIFIC REEF EGRET": "LC",  # Egretta sacra (same as Eastern Reef Egret)
    "UNIDENTIFIED HERONS AND EGRETS": None,  # No status for unidentified
    
    # Ducks (Anatidae)
    "WANDERING WHISTLING DUCK": "LC",  # Dendrocygna arcuata
    "LESSER WHISTLING DUCK": "LC",  # Dendrocygna javanica
    "LESSER TREE DUCK": "LC",  # Dendrocygna javanica (same as above)
    "PHILIPPINE DUCK": "VU",  # Anas luzonica - VULNERABLE (endemic to Philippines)
    "TUFTED DUCK": "LC",  # Aythya fuligula
    "NORTHERN SHOVELER": "LC",  # Spatula clypeata
    
    # Rails, Coots, Moorhens (Rallidae)
    "MOORHEN": "LC",  # Gallinula chloropus
    "COMMON MOORHEN": "LC",  # Gallinula chloropus
    "COMMON MOORHEN (BREEDING)": "LC",  # Gallinula chloropus
    "COMMON MOORHEN (CHICKS)": "LC",  # Gallinula chloropus
    "WHITE BREASTED WATER HEN": "LC",  # Amaurornis phoenicurus
    "WATERCOCK": "LC",  # Gallicrex cinerea
    "BARRED RAIL": "LC",  # Gallirallus torquatus
    "WHITE-BROWN CRAKE": "LC",  # Porzana cinerea
    "BROWN CRAKE": "LC",  # Amaurornis akool
    
    # Stilts, Avocets (Recurvirostridae)
    "BLACK-WINGED STILT": "LC",  # Himantopus himantopus
    "PIED STILT": "LC",  # Himantopus leucocephalus
    
    # Pratincoles (Glareolidae)
    "LITTLE PRANTICOLE": "LC",  # Glareola lactea
    "ORIENTAL PRANTTICOLE": "LC",  # Glareola maldivarum
    
    # Plovers (Charadriidae)
    "PACIFIC GOLDEN PLOVER": "LC",  # Pluvialis fulva
    "GOLDEN PLOVER": "LC",  # Pluvialis fulva (same as above)
    "GREY PLOVER": "LC",  # Pluvialis squatarola
    "KENTISH PLOVER": "LC",  # Charadrius alexandrinus
    "MALAYSIAN PLOVER": "NT",  # Charadrius peronii - NEAR THREATENED
    "MONGOLIAN PLOVER": "LC",  # Charadrius mongolus
    "LITTLE RINGED PLOVER": "LC",  # Charadrius dubius
    "COMMON RINGED PLOVER": "LC",  # Charadrius hiaticula
    "GREATER SAND PLOVER": "LC",  # Charadrius leschenaultii
    "LESSER SAND PLOVER": "LC",  # Charadrius mongolus
    "PACIFIC SAND PLOVER": "LC",  # Charadrius mongolus (same as Lesser Sand Plover)
    "UNIDENTIFIED PLOVER": None,  # No status for unidentified
    
    # Godwits (Scolopacidae)
    "BLACK-TAILED GODWIT": "NT",  # Limosa limosa - NEAR THREATENED
    "BAR-TAILED GODWIT": "LC",  # Limosa lapponica
    "UNIDENTIFIED GODWIT": None,  # No status for unidentified
    
    # Curlews, Whimbrels (Scolopacidae)
    "WHIMBREL": "LC",  # Numenius phaeopus
    "EURASIAN CURLEW": "NT",  # Numenius arquata - NEAR THREATENED
    "FAR EASTERN CURLEW": "EN",  # Numenius madagascariensis - ENDANGERED
    
    # Redshanks, Sandpipers, Stints (Scolopacidae)
    "SPOTTED REDSHANK": "LC",  # Tringa erythropus
    "REDSHANK": "LC",  # Tringa totanus
    "COMMON REDSHANK": "LC",  # Tringa totanus
    "MARSH SANPIPER": "LC",  # Tringa stagnatilis
    "MARSH SANPIPER": "LC",  # Tringa stagnatilis (duplicate entry - keeping for consistency)
    "GREENSHANK": "LC",  # Tringa nebularia
    "WOOD SANDPIPER": "LC",  # Tringa glareola
    "TEREK SANDPIPER": "LC",  # Xenus cinereus
    "COMMON SANDPIPER": "LC",  # Actitis hypoleucos
    "GREATER SANDPIPER": "LC",  # Calidris tenuirostris (likely Great Knot)
    "LESSER SANDPIPER": "LC",  # Calidris minutilla
    "SHARP-TAILED SANDPIPER": "LC",  # Calidris acuminata
    "SHARP TAILED SANDPIPER": "LC",  # Calidris acuminata (variant spelling)
    "CURLEW SANDPIPER": "NT",  # Calidris ferruginea - NEAR THREATENED
    "UNIDENTIFIED SHOREBIRDS": None,  # No status for unidentified
    "UNIDENTIFIED SANDPIPER": None,  # No status for unidentified
    
    # Dowitchers, Knots, Stints (Scolopacidae)
    "ASIATIC DOWITCHER": "NT",  # Limnodromus semipalmatus - NEAR THREATENED
    "ASIAN DOWITCHER": "NT",  # Limnodromus semipalmatus - NEAR THREATENED
    "RED KNOT": "NT",  # Calidris canutus - NEAR THREATENED
    "GREAT KNOT": "VU",  # Calidris tenuirostris - VULNERABLE
    "SANDERLING": "LC",  # Calidris alba
    "RED-NECKED (RUFOUS-NECKED) STINT": "LC",  # Calidris ruficollis
    "RED-NECKED STINT": "LC",  # Calidris ruficollis
    "RUFOUS-NECKED STINT": "LC",  # Calidris ruficollis
    "LONG-TOED STINT": "LC",  # Calidris subminuta
    "BROAD-BILLED SANDPIPER": "LC",  # Calidris falcinellus
    "LITTLE STINT": "LC",  # Calidris minuta
    "STINT": None,  # Generic term - no specific status
    
    # Snipes (Scolopacidae)
    "GREATER SNIPE PAINTED": "LC",  # Rostratula benghalensis (Greater Painted-snipe)
    "COMMON SNIPE": "LC",  # Gallinago gallinago
    
    # Tattlers (Scolopacidae)
    "GREY-TAILED TATTLER": "LC",  # Tringa brevipes
    
    # Turnstones (Scolopacidae)
    "RUDDY TURNSTONE": "LC",  # Arenaria interpres
    
    # Phalaropes (Scolopacidae)
    "RED-NECKED PHALAROPE": "LC",  # Phalaropus lobatus
    
    # Gulls (Laridae)
    "BLACK-HEADED GULL": "LC",  # Chroicocephalus ridibundus
    
    # Terns (Laridae)
    "WHISKERED TERN": "LC",  # Chlidonias hybrida
    "GULL-BILLED TERN": "LC",  # Gelochelidon nilotica
    "COMMON TERN": "LC",  # Sterna hirundo
    "BLACK-NAPED TERN": "LC",  # Sterna sumatrana
    "LITTLE TERN": "LC",  # Sternula albifrons
    "GREAT CRESTED TERN": "LC",  # Thalasseus bergii
    "UNIDENTIFIED TERNS": None,  # No status for unidentified
    
    # Other Birds
    "BRAHMINY KITE": "LC",  # Haliastur indus
    "COMMON KINGFISHER": "LC",  # Alcedo atthis
    "WHITE COLLARED KINGFISHER": "LC",  # Todiramphus chloris
    "BARNES SWALLOW": "LC",  # Hirundo rustica (likely Barn Swallow)
    "BARN SWALLOW": "LC",  # Hirundo rustica
    "OSPREY": "LC",  # Pandion haliaetus
    "LITTLE GREBE": "LC",  # Tachybaptus ruficollis
    "GARGAMEY": None,  # Unclear species - needs verification
}

def get_iucn_status(species_name: str) -> str:
    """
    Get IUCN status for a species name (case-insensitive lookup)
    
    Args:
        species_name: Common name of the species (e.g., "LITTLE EGRET", "Chinese Egret")
    
    Returns:
        IUCN status code (LC, NT, VU, EN, CR, etc.) or None if not found/unidentified
    """
    if not species_name:
        return None
    
    # Normalize: uppercase and strip whitespace
    normalized_name = species_name.upper().strip()
    
    # Direct lookup
    if normalized_name in IUCN_STATUS_MAPPING:
        return IUCN_STATUS_MAPPING[normalized_name]
    
    # Try partial matches for common variations
    for key, status in IUCN_STATUS_MAPPING.items():
        if key in normalized_name or normalized_name in key:
            return status
    
    # Check for "UNIDENTIFIED" patterns
    if "UNIDENTIFIED" in normalized_name:
        return None
    
    # Default: return None (unknown status - should be manually verified)
    return None

def get_iucn_status_from_scientific_name(scientific_name: str) -> str:
    """
    Get IUCN status from scientific name (for future enhancement)
    Currently returns None - can be enhanced with scientific name mapping
    """
    # TODO: Add scientific name mapping if needed
    return None


