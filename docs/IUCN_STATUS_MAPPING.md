# IUCN Red List Status Mapping

## Overview

The AVICAST platform now automatically assigns IUCN Red List conservation status to bird species during Excel import, ensuring data accuracy and traceability.

## How It Works

### Automatic Assignment During Import

When importing census data from Excel:

1. **New Species**: If a species doesn't exist in the database, the system:
   - Looks up the IUCN status from the mapping table
   - Creates the species with the correct status (or defaults to "LC" if not found)
   - Logs the status assignment in import results

2. **Existing Species**: If a species already exists but lacks an IUCN status:
   - The system looks up the status from the mapping table
   - Updates the species record with the correct status
   - Logs the update in import results

### Status Codes

- **LC** = Least Concern (most common waterbirds)
- **NT** = Near Threatened
- **VU** = Vulnerable
- **EN** = Endangered
- **CR** = Critically Endangered
- **EW** = Extinct in the Wild
- **EX** = Extinct
- **None** = No status assigned (for "Unidentified" categories)

## Threatened Species in Your List

The following species from your list have **threatened** status and are automatically assigned correctly:

### Endangered (EN)
- **Far Eastern Curlew** (*Numenius madagascariensis*)

### Vulnerable (VU)
- **Chinese (Swinhoe's) Egret** (*Egretta eulophotes*)
- **Philippine Duck** (*Anas luzonica*) - Endemic to Philippines
- **Great Knot** (*Calidris tenuirostris*)

### Near Threatened (NT)
- **Black-tailed Godwit** (*Limosa limosa*)
- **Eurasian Curlew** (*Numenius arquata*)
- **Curlew Sandpiper** (*Calidris ferruginea*)
- **Asiatic/Asian Dowitcher** (*Limnodromus semipalmatus*)
- **Red Knot** (*Calidris canutus*)
- **Malaysian Plover** (*Charadrius peronii*)

## Verification & Updates

### Current Status
- **Mapping File**: `apps/locations/utils/iucn_status_mapping.py`
- **Last Verified**: 2024
- **Source**: IUCN Red List (https://www.iucnredlist.org/)

### How to Verify/Update

1. **Check Official IUCN Red List**:
   - Visit https://www.iucnredlist.org/
   - Search for species by scientific name
   - Verify the current conservation status

2. **Update the Mapping**:
   - Edit `apps/locations/utils/iucn_status_mapping.py`
   - Update the `IUCN_STATUS_MAPPING` dictionary
   - Add new species entries as needed
   - Document the verification date

3. **Test the Import**:
   - Import a test Excel file with the species
   - Check that the correct IUCN status is assigned
   - Review import results messages

## Data Traceability

When asked "How do you know this species is EN/VU/etc.?" you can respond:

> "The IUCN status is automatically assigned from our verified mapping table (`iucn_status_mapping.py`), which is based on the official IUCN Red List database. The status was last verified in 2024 and can be traced back to the IUCN Red List website (https://www.iucnredlist.org/)."

## Notes

- **Unidentified Species**: Species with "Unidentified" in the name receive `None` status (no IUCN status assigned)
- **Default Status**: If a species is not found in the mapping, it defaults to "LC" (Least Concern) but logs a message for manual verification
- **Case Insensitive**: The mapping lookup is case-insensitive and handles common name variations
- **Scientific Names**: Future enhancement could include scientific name lookup

## Maintenance

- **Regular Updates**: Review and update the mapping annually or when IUCN publishes new assessments
- **New Species**: Add new species to the mapping as they appear in imports
- **Documentation**: Keep this document updated with verification dates and changes


