"""
Management command to fix species-family links from existing census observations
AGENTS.md §6.1 Security - Data integrity maintenance command
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from apps.fauna.models import Species, BirdFamily
from apps.locations.models import CensusObservation


class Command(BaseCommand):
    help = 'Link existing species to families based on census observation data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Find species without family links
        species_without_families = Species.objects.filter(family__isnull=True)
        
        if not species_without_families.exists():
            self.stdout.write(self.style.SUCCESS('All species already have family links!'))
            return
        
        self.stdout.write(f'Found {species_without_families.count()} species without family links')
        
        updated_count = 0
        created_families = 0
        
        with transaction.atomic():
            for species in species_without_families:
                # Look for census observations with family data for this species
                observations = CensusObservation.objects.filter(
                    species=species,
                    family__isnull=False
                ).exclude(family='').distinct('family')
                
                if observations.exists():
                    # Get the most common family for this species
                    family_counts = {}
                    for obs in CensusObservation.objects.filter(species=species).exclude(family=''):
                        family_name = obs.family.strip()
                        if family_name:
                            family_counts[family_name] = family_counts.get(family_name, 0) + 1
                    
                    if family_counts:
                        # Get the most common family
                        most_common_family = max(family_counts.keys(), key=lambda k: family_counts[k])
                        
                        # Find or create BirdFamily
                        bird_family, created = BirdFamily.objects.get_or_create(
                            name__iexact=most_common_family,
                            defaults={
                                'name': most_common_family,
                                'display_name': most_common_family.title(),
                                'category': 'WATER_BIRDS',  # Default category
                                'is_active': True
                            }
                        )
                        
                        if not dry_run:
                            species.family = bird_family
                            species.save(update_fields=['family'])
                        
                        if created:
                            created_families += 1
                            self.stdout.write(f'  Created family "{most_common_family}" for species "{species.name}"')
                        else:
                            self.stdout.write(f'  Linked existing family "{most_common_family}" to species "{species.name}"')
                        
                        updated_count += 1
                    else:
                        self.stdout.write(f'  No family data found for species "{species.name}"')
                else:
                    self.stdout.write(f'  No census observations with family data found for species "{species.name}"')
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'DRY RUN: Would update {updated_count} species and create {created_families} families'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully updated {updated_count} species and created {created_families} families'))
