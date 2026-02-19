"""
Comprehensive test cases for Species Management
AGENTS.md §6.1 Testing - Based on COMPREHENSIVE_SYSTEM_TEST_PLAN.md Section 2

Run tests with:
    python manage.py test apps.fauna.tests
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from io import BytesIO

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from apps.fauna.models import Species, BirdFamily

User = get_user_model()


class SpeciesListAndSearchTestCase(TestCase):
    """Test Section 2.1: Species List & Search"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            employee_id="TEST001",
            username="testuser",
            password="testpass123",
            role=User.Role.ADMIN
        )
        self.client.login(username="testuser", password="testpass123")
        
        # Create test families
        self.family1 = BirdFamily.objects.create(
            name="HERONS_AND_EGRETS",
            display_name="Herons and Egrets",
            category="WATER_BIRDS"
        )
        self.family2 = BirdFamily.objects.create(
            name="SPOONBILLS",
            display_name="Spoonbills",
            category="WATER_BIRDS"
        )
        
        # Create test species
        self.species1 = Species.objects.create(
            name="Chinese Egret",
            scientific_name="Egretta eulophotes",
            family=self.family1,
            iucn_status="VU",
            is_archived=False
        )
        self.species2 = Species.objects.create(
            name="Black-faced Spoonbill",
            scientific_name="Platalea minor",
            family=self.family2,
            iucn_status="EN",
            is_archived=False
        )
        self.species3 = Species.objects.create(
            name="Great Egret",
            scientific_name="Ardea alba",
            family=self.family1,
            iucn_status="LC",
            is_archived=False
        )
        # Archived species (should not appear)
        self.archived_species = Species.objects.create(
            name="Archived Bird",
            scientific_name="Archivedus birdus",
            iucn_status="LC",
            is_archived=True
        )
    
    def test_view_species_list(self):
        """Test Section 2.1: View Species List"""
        response = self.client.get(reverse('fauna:species_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertContains(response, "Black-faced Spoonbill")
        self.assertContains(response, "Great Egret")
        # Archived species should not appear
        self.assertNotContains(response, "Archived Bird")
    
    def test_pagination(self):
        """Test pagination works (50 per page)"""
        # Create 60 species to test pagination
        for i in range(60):
            Species.objects.create(
                name=f"Test Bird {i}",
                scientific_name=f"Testus birdus{i}",
                iucn_status="LC",
                is_archived=False
            )
        
        response = self.client.get(reverse('fauna:species_list'))
        self.assertEqual(response.status_code, 200)
        # Should have pagination
        self.assertIn('is_paginated', response.context)
        self.assertTrue(response.context['is_paginated'])
    
    def test_search_by_common_name(self):
        """Test Section 2.1: Search by common name"""
        response = self.client.get(reverse('fauna:species_list'), {'search': 'Chinese'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertNotContains(response, "Black-faced Spoonbill")
    
    def test_search_by_scientific_name(self):
        """Test Section 2.1: Search by scientific name"""
        response = self.client.get(reverse('fauna:species_list'), {'search': 'Egretta'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertContains(response, "Egretta eulophotes")
    
    def test_search_case_insensitive(self):
        """Test Section 2.1: Case-insensitive search"""
        response = self.client.get(reverse('fauna:species_list'), {'search': 'chinese'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
    
    def test_search_partial_match(self):
        """Test Section 2.1: Partial match search"""
        response = self.client.get(reverse('fauna:species_list'), {'search': 'Egret'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertContains(response, "Great Egret")
    
    def test_filter_by_family(self):
        """Test Section 2.1: Filter by family"""
        response = self.client.get(reverse('fauna:species_list'), {'family': self.family1.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertContains(response, "Great Egret")
        self.assertNotContains(response, "Black-faced Spoonbill")
    
    def test_filter_all_families(self):
        """Test Section 2.1: All Families shows all species"""
        response = self.client.get(reverse('fauna:species_list'), {'family': ''})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chinese Egret")
        self.assertContains(response, "Black-faced Spoonbill")
        self.assertContains(response, "Great Egret")


class SpeciesCRUDTestCase(TestCase):
    """Test Section 2.2: Species CRUD Operations (ADMIN only)"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.admin_user = User.objects.create_user(
            employee_id="ADMIN001",
            username="admin",
            password="admin123",
            role=User.Role.ADMIN
        )
        self.field_worker = User.objects.create_user(
            employee_id="WORKER001",
            username="worker",
            password="worker123",
            role=User.Role.FIELD_WORKER
        )
        
        self.family = BirdFamily.objects.create(
            name="HERONS_AND_EGRETS",
            display_name="Herons and Egrets",
            category="WATER_BIRDS"
        )
    
    def test_create_species_as_admin(self):
        """Test Section 2.2: Create New Species (ADMIN)"""
        self.client.login(username="admin", password="admin123")
        
        response = self.client.post(reverse('fauna:species_create'), {
            'name': 'Test Bird',
            'scientific_name': 'Testus birdus',
            'family': self.family.id,
            'iucn_status': 'LC',
            'description': 'Test description'
        })
        
        # Should redirect to species list on success
        self.assertEqual(response.status_code, 302)
        
        # Verify species was created
        species = Species.objects.get(name='Test Bird')
        self.assertEqual(species.scientific_name, 'Testus birdus')
        self.assertEqual(species.family, self.family)
        self.assertEqual(species.iucn_status, 'LC')
    
    def test_create_species_with_image(self):
        """Test Section 2.2: Create species with image upload"""
        if not PIL_AVAILABLE:
            self.skipTest("PIL/Pillow not available - skipping image upload test")
        
        self.client.login(username="admin", password="admin123")
        
        # Create a simple test image
        image = Image.new('RGB', (100, 100), color='red')
        image_file = BytesIO()
        image.save(image_file, 'PNG')
        image_file.seek(0)
        
        uploaded_file = SimpleUploadedFile(
            "test_bird.png",
            image_file.read(),
            content_type="image/png"
        )
        
        response = self.client.post(reverse('fauna:species_create'), {
            'name': 'Bird with Image',
            'scientific_name': 'Imaginus birdus',
            'family': self.family.id,
            'iucn_status': 'LC',
            'image': uploaded_file
        })
        
        self.assertEqual(response.status_code, 302)
        species = Species.objects.get(name='Bird with Image')
        self.assertTrue(species.image)
    
    def test_create_species_forbidden_for_field_worker(self):
        """Test Section 2.2: Field worker cannot create species"""
        self.client.login(username="worker", password="worker123")
        
        response = self.client.get(reverse('fauna:species_create'))
        # Should return 403 Forbidden
        self.assertEqual(response.status_code, 403)
    
    def test_edit_species(self):
        """Test Section 2.2: Edit Species"""
        self.client.login(username="admin", password="admin123")
        
        species = Species.objects.create(
            name="Original Name",
            scientific_name="Originalus nameus",
            iucn_status="LC"
        )
        
        response = self.client.post(
            reverse('fauna:species_edit', args=[species.id]),
            {
                'name': 'Updated Name',
                'scientific_name': 'Updatedus nameus',
                'iucn_status': 'VU'
            }
        )
        
        self.assertEqual(response.status_code, 302)
        species.refresh_from_db()
        self.assertEqual(species.name, 'Updated Name')
        self.assertEqual(species.iucn_status, 'VU')
    
    def test_view_species_detail(self):
        """Test Section 2.2: View Species Detail"""
        self.client.login(username="admin", password="admin123")
        
        species = Species.objects.create(
            name="Detail Bird",
            scientific_name="Detailus birdus",
            family=self.family,
            iucn_status="EN",
            description="Test description"
        )
        
        response = self.client.get(reverse('fauna:species_detail', args=[species.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Detail Bird")
        self.assertContains(response, "Detailus birdus")
        self.assertContains(response, "Test description")
        self.assertContains(response, "Endangered")  # EN status
    
    def test_archive_species(self):
        """Test Section 2.2: Archive Species (via delete view)"""
        self.client.login(username="admin", password="admin123")
        
        species = Species.objects.create(
            name="To Archive",
            scientific_name="Archivus birdus",
            iucn_status="LC",
            is_archived=False
        )
        
        response = self.client.post(reverse('fauna:species_delete', args=[species.id]))
        self.assertEqual(response.status_code, 302)
        
        species.refresh_from_db()
        self.assertTrue(species.is_archived)
        
        # Should not appear in main list
        list_response = self.client.get(reverse('fauna:species_list'))
        self.assertNotContains(list_response, "To Archive")
    
    def test_restore_archived_species(self):
        """Test Section 2.2: Restore archived species"""
        self.client.login(username="admin", password="admin123")
        
        species = Species.objects.create(
            name="Archived Bird",
            scientific_name="Archivus birdus",
            iucn_status="LC",
            is_archived=True
        )
        
        response = self.client.post(reverse('fauna:species_restore', args=[species.id]))
        self.assertEqual(response.status_code, 302)
        
        species.refresh_from_db()
        self.assertFalse(species.is_archived)
        
        # Should appear in main list
        list_response = self.client.get(reverse('fauna:species_list'))
        self.assertContains(list_response, "Archived Bird")


class FamilyManagementTestCase(TestCase):
    """Test Section 2.3: Family Management"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.admin_user = User.objects.create_user(
            employee_id="ADMIN001",
            username="admin",
            password="admin123",
            role=User.Role.ADMIN
        )
        self.client.login(username="admin", password="admin123")
    
    def test_view_families(self):
        """Test Section 2.3: View Families"""
        family1 = BirdFamily.objects.create(
            name="HERONS_AND_EGRETS",
            display_name="Herons and Egrets",
            category="WATER_BIRDS"
        )
        family2 = BirdFamily.objects.create(
            name="SPOONBILLS",
            display_name="Spoonbills",
            category="WATER_BIRDS"
        )
        
        # Add species to family1
        Species.objects.create(
            name="Test Bird 1",
            scientific_name="Testus birdus1",
            family=family1,
            iucn_status="LC"
        )
        Species.objects.create(
            name="Test Bird 2",
            scientific_name="Testus birdus2",
            family=family1,
            iucn_status="LC"
        )
        
        response = self.client.get(reverse('fauna:family_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Herons and Egrets")
        self.assertContains(response, "Spoonbills")
        # Should show species count
        self.assertContains(response, "2")  # 2 species in family1
    
    def test_create_family(self):
        """Test Section 2.3: Create Family"""
        response = self.client.post(reverse('fauna:family_create'), {
            'name': 'NEW_FAMILY',
            'display_name': 'New Family',
            'category': 'WATER_BIRDS',
            'description': 'Test family description'
        })
        
        self.assertEqual(response.status_code, 302)
        family = BirdFamily.objects.get(name='NEW_FAMILY')
        self.assertEqual(family.display_name, 'New Family')
        self.assertEqual(family.description, 'Test family description')
    
    def test_edit_family(self):
        """Test Section 2.3: Edit Family"""
        family = BirdFamily.objects.create(
            name="ORIGINAL_FAMILY",
            display_name="Original Family",
            category="WATER_BIRDS"
        )
        
        response = self.client.post(
            reverse('fauna:family_edit', args=[family.id]),
            {
                'name': 'ORIGINAL_FAMILY',
                'display_name': 'Updated Family',
                'category': 'LAND_BIRDS',
                'description': 'Updated description'
            }
        )
        
        self.assertEqual(response.status_code, 302)
        family.refresh_from_db()
        self.assertEqual(family.display_name, 'Updated Family')
        self.assertEqual(family.category, 'LAND_BIRDS')
    
    def test_delete_empty_family(self):
        """Test Section 2.3: Delete empty family (should succeed)"""
        family = BirdFamily.objects.create(
            name="EMPTY_FAMILY",
            display_name="Empty Family",
            category="WATER_BIRDS"
        )
        
        response = self.client.post(reverse('fauna:family_delete', args=[family.id]))
        self.assertEqual(response.status_code, 302)
        
        # Family should be deleted
        self.assertFalse(BirdFamily.objects.filter(id=family.id).exists())
    
    def test_delete_family_with_species_fails(self):
        """Test Section 2.3: Delete family with species (should fail)"""
        family = BirdFamily.objects.create(
            name="FAMILY_WITH_SPECIES",
            display_name="Family with Species",
            category="WATER_BIRDS"
        )
        
        # Add species to family
        Species.objects.create(
            name="Test Bird",
            scientific_name="Testus birdus",
            family=family,
            iucn_status="LC"
        )
        
        response = self.client.post(reverse('fauna:family_delete', args=[family.id]))
        # Should not delete (either redirect with error or 400)
        # Family should still exist
        self.assertTrue(BirdFamily.objects.filter(id=family.id).exists())


class SpeciesValidationTestCase(TestCase):
    """Test Section 13.1: Input Validation Errors for Species"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.admin_user = User.objects.create_user(
            employee_id="ADMIN001",
            username="admin",
            password="admin123",
            role=User.Role.ADMIN
        )
        self.client.login(username="admin", password="admin123")
    
    def test_create_species_empty_name(self):
        """Test Section 13.1: Invalid species data - empty name"""
        response = self.client.post(reverse('fauna:species_create'), {
            'name': '',  # Empty name
            'scientific_name': 'Testus birdus',
            'iucn_status': 'LC'
        })
        
        # Should show validation error
        self.assertEqual(response.status_code, 200)  # Form re-displayed with errors
        # Extract form from context and check errors
        form = response.context.get('form')
        self.assertIsNotNone(form, "Form should be in context")
        self.assertFalse(form.is_valid(), "Form should be invalid")
        self.assertIn('name', form.errors)
        self.assertEqual(form.errors['name'], ['This field is required.'])
    
    def test_create_species_invalid_iucn_status(self):
        """Test Section 13.1: Invalid IUCN status"""
        response = self.client.post(reverse('fauna:species_create'), {
            'name': 'Test Bird',
            'scientific_name': 'Testus birdus',
            'iucn_status': 'INVALID'  # Invalid status
        })
        
        # Should show validation error
        self.assertEqual(response.status_code, 200)
        # Extract form from context and check errors
        form = response.context.get('form')
        self.assertIsNotNone(form, "Form should be in context")
        self.assertFalse(form.is_valid(), "Form should be invalid")
        self.assertIn('iucn_status', form.errors, "IUCN status field should have errors")
    
    def test_create_species_duplicate_name(self):
        """Test Section 13.4: Duplicate species name"""
        Species.objects.create(
            name="Existing Bird",
            scientific_name="Existingus birdus",
            iucn_status="LC"
        )
        
        response = self.client.post(reverse('fauna:species_create'), {
            'name': 'Existing Bird',  # Duplicate name
            'scientific_name': 'Differentus birdus',
            'iucn_status': 'LC'
        })
        
        # Should show validation error
        self.assertEqual(response.status_code, 200)
        # Form should have error about duplicate name
