"""
Management command to normalize all existing species names in the database.

This command:
1. Normalizes all Species.name fields to Title Case
2. Normalizes all CensusObservation.species_name fields to Title Case
3. Updates related observations when species names change

Usage:
    python manage.py normalize_species_names
    python manage.py normalize_species_names --dry-run  # Preview changes without saving
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.fauna.models import Species
from apps.locations.models import CensusObservation
from apps.fauna.utils import normalize_common_name


class Command(BaseCommand):
    help = 'Normalize all species names to Title Case (not all caps)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without saving to database',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be saved'))
        
        # Normalize Species names
        self.stdout.write('\n=== Normalizing Species Names ===')
        species_updated = 0
        species_skipped = 0
        
        for species in Species.objects.all():
            original_name = species.name
            normalized_name = normalize_common_name(original_name)
            
            if original_name != normalized_name:
                if dry_run:
                    self.stdout.write(
                        f'  Would update: "{original_name}" -> "{normalized_name}"'
                    )
                else:
                    try:
                        with transaction.atomic():
                            # Update species name (this will trigger related field updates)
                            species.name = normalized_name
                            species.save()
                            species_updated += 1
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f'  ✓ Updated: "{original_name}" -> "{normalized_name}"'
                                )
                            )
                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(
                                f'  ✗ Error updating "{original_name}": {e}'
                            )
                        )
            else:
                species_skipped += 1
        
        self.stdout.write(
            f'\nSpecies: {species_updated} updated, {species_skipped} already normalized'
        )
        
        # Normalize CensusObservation.species_name
        self.stdout.write('\n=== Normalizing CensusObservation Names ===')
        obs_updated = 0
        obs_skipped = 0
        
        # Process in batches to avoid memory issues
        batch_size = 1000
        total_obs = CensusObservation.objects.count()
        
        for offset in range(0, total_obs, batch_size):
            observations = CensusObservation.objects.all()[offset:offset + batch_size]
            
            for obs in observations:
                if not obs.species_name:
                    obs_skipped += 1
                    continue
                
                original_name = obs.species_name
                normalized_name = normalize_common_name(original_name)
                
                if original_name != normalized_name:
                    if dry_run:
                        self.stdout.write(
                            f'  Would update observation {obs.id}: '
                            f'"{original_name}" -> "{normalized_name}"'
                        )
                    else:
                        try:
                            obs.species_name = normalized_name
                            obs.save(update_fields=['species_name'])
                            obs_updated += 1
                        except Exception as e:
                            self.stdout.write(
                                self.style.ERROR(
                                    f'  ✗ Error updating observation {obs.id}: {e}'
                                )
                            )
                else:
                    obs_skipped += 1
            
            if not dry_run and obs_updated > 0:
                self.stdout.write(
                    f'  Processed batch: {obs_updated} updated, {obs_skipped} skipped '
                    f'(offset {offset})'
                )
        
        self.stdout.write(
            f'\nObservations: {obs_updated} updated, {obs_skipped} already normalized'
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    '\n=== DRY RUN COMPLETE ===\n'
                    'Run without --dry-run to apply changes.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\n=== NORMALIZATION COMPLETE ===\n'
                    f'Total updates: {species_updated} species, {obs_updated} observations'
                )
            )
