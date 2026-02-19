"""
Views for fauna app - Species management
"""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.views import View
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse

from .models import Species, BirdFamily
from .forms import SpeciesForm, BirdFamilyForm
from .services import SpeciesMatcher
from apps.users.models import UserActivity
from apps.common.permissions import has_permission


# Allowed page sizes for user-specifiable pagination
SPECIES_PER_PAGE_CHOICES = [10, 20, 30, 40, 50]
DEFAULT_PER_PAGE = 50


class SpeciesListView(LoginRequiredMixin, ListView):
    """
    Display list of all non-archived species with search functionality

    Accessible by: All authenticated users (view-only for FIELD_WORKER, full access for ADMIN)
    """
    model = Species
    template_name = "fauna/species_list.html"
    context_object_name = "species_list"
    paginate_by = DEFAULT_PER_PAGE

    def get_queryset(self):
        """Return filtered and ordered species with smart matching"""
        queryset = Species.objects.filter(is_archived=False)

        # Apply search filter if provided (with smart matching)
        search_query = self.request.GET.get('search', '').strip()
        if search_query:
            # Use smart matching for species search
            matcher = SpeciesMatcher()
            smart_matches = matcher.find_species(search_query, limit=50)
            
            if smart_matches:
                # Get species IDs from smart matches
                species_ids = [match['species'].id for match in smart_matches]
                queryset = queryset.filter(id__in=species_ids)
            else:
                # Fallback to basic search if no smart matches found
                queryset = queryset.filter(
                    Q(name__icontains=search_query) |
                    Q(scientific_name__icontains=search_query) |
                    Q(family__display_name__icontains=search_query) |
                    Q(description__icontains=search_query)
                )

        # Apply family filter if provided (accepts ID/UUID or display_name)
        family_filter = self.request.GET.get('family', '').strip()
        if family_filter:
            # Try as UUID/ID first (family IDs are UUIDs)
            try:
                import uuid
                family_uuid = uuid.UUID(family_filter)
                queryset = queryset.filter(family_id=family_uuid)
            except (ValueError, TypeError, AttributeError):
                # Fallback to display_name
                queryset = queryset.filter(family__display_name__iexact=family_filter)

        # Apply IUCN status filter if provided
        iucn_filter = self.request.GET.get('iucn_status', '').strip()
        if iucn_filter:
            queryset = queryset.filter(iucn_status=iucn_filter)

        return queryset.order_by("name")

    def get_paginate_by(self, queryset):
        """Allow users to show all species or use user-specifiable page size (10, 20, 30, 40, 50)."""
        show_all = self.request.GET.get('show_all', '').strip()
        if show_all.lower() == 'true':
            return None  # No pagination
        per_page = self.request.GET.get('per_page', '').strip()
        if per_page.isdigit():
            n = int(per_page)
            if n in SPECIES_PER_PAGE_CHOICES:
                return n
        return DEFAULT_PER_PAGE

    def get_context_data(self, **kwargs):
        """Add additional context data with smart matching info"""
        context = super().get_context_data(**kwargs)
        queryset = self.get_queryset()

        context["total_species"] = Species.objects.filter(is_archived=False).count()
        context["current_search"] = self.request.GET.get('search', '')
        context["current_family"] = self.request.GET.get('family', '')
        context["current_iucn"] = self.request.GET.get('iucn_status', '')
        # User-specifiable page size (10, 20, 30, 40, 50)
        per_page_raw = self.request.GET.get('per_page', '').strip()
        if per_page_raw.isdigit() and int(per_page_raw) in SPECIES_PER_PAGE_CHOICES:
            context["current_per_page"] = int(per_page_raw)
        else:
            context["current_per_page"] = DEFAULT_PER_PAGE
        context["per_page_choices"] = SPECIES_PER_PAGE_CHOICES

        # Add IUCN status statistics for all species
        all_species = Species.objects.filter(is_archived=False)
        context["iucn_stats"] = {
            'least_concern': all_species.filter(iucn_status='LC').count(),
            'near_threatened': all_species.filter(iucn_status='NT').count(),
            'vulnerable': all_species.filter(iucn_status='VU').count(),
            'endangered': all_species.filter(iucn_status='EN').count(),
            'critically_endangered': all_species.filter(iucn_status='CR').count(),
        }

        # Add family options for filter dropdown
        context["families"] = sorted(
            Species.objects.filter(is_archived=False).exclude(family__isnull=True).values_list('family__display_name', flat=True).distinct()
        )

        # Add smart matching info if there's a search query
        search_query = context["current_search"]
        if search_query:
            matcher = SpeciesMatcher()
            smart_matches = matcher.find_species(search_query, limit=10)
            context['smart_matches'] = smart_matches
            context['has_smart_matches'] = len(smart_matches) > 0

        return context


class SpeciesDetailView(LoginRequiredMixin, DetailView):
    """
    Display detailed information about a specific species

    Accessible by: All authenticated users (view-only for FIELD_WORKER, full access for ADMIN)
    """
    model = Species
    template_name = "fauna/species_detail.html"
    context_object_name = "species"

    def get_context_data(self, **kwargs):
        """Add additional context data"""
        try:
            context = super().get_context_data(**kwargs)

            # ✅ FIX: Add census observation statistics for this species - use hybrid query
            from apps.locations.models import CensusObservation
            # Query by BOTH FK and name to include all related observations
            observations = CensusObservation.objects.filter(
                Q(species=self.object) | Q(species_name__iexact=self.object.name)
            ).select_related('census', 'census__month', 'census__month__year', 'census__month__year__site').order_by('-census__census_date')
            
            context["observation_count"] = observations.count()
            context["total_birds_observed"] = observations.aggregate(total=Sum('count'))['total'] or 0
            context["observations"] = observations

            return context
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in SpeciesDetailView.get_context_data(): {error_details}")
            # Return minimal context to prevent template errors
            context = super().get_context_data(**kwargs)
            context["observation_count"] = 0
            context["total_birds_observed"] = 0
            context["observations"] = []
            return context


class SpeciesCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """
    Create a new species

    Accessible by: ADMIN only
    """
    model = Species
    form_class = SpeciesForm
    template_name = "fauna/species_form.html"
    success_url = reverse_lazy("fauna:species_list")

    def test_func(self):
        """Check if user has required permissions"""
        user = self.request.user
        if not user.is_authenticated:
            return False

        # Check if user has species modification permission
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {'message': 'Access denied. Admin privileges required.'}, status=403)

    def form_valid(self, form):
        """Handle successful form submission"""
        species = form.instance
        
        # Log the activity
        UserActivity.log_activity(
            user=self.request.user,
            activity_type=UserActivity.ActivityType.SPECIES_ADDED,
            description=f"Created new species: {species.name} ({species.scientific_name})",
            ip_address=self.request.META.get('REMOTE_ADDR'),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'species_id': str(species.id),
                'species_name': species.name,
                'scientific_name': species.scientific_name,
                'family': str(species.family) if species.family else None,
                'iucn_status': species.iucn_status,
            }
        )
        
        messages.success(self.request, f"Species '{species.name}' has been created successfully.")
        return super().form_valid(form)


class SpeciesUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """
    Update an existing species

    Accessible by: ADMIN only
    """
    model = Species
    form_class = SpeciesForm
    template_name = "fauna/species_form.html"

    def test_func(self):
        """Check if user has required permissions"""
        user = self.request.user
        if not user.is_authenticated:
            return False

        # Check if user has species modification permission
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {'message': 'Access denied. Admin privileges required.'}, status=403)

    def form_valid(self, form):
        """Handle successful form submission"""
        try:
            species = form.instance
            old_values = {}
            
            # Get old values for comparison (if available)
            if hasattr(self, 'get_object'):
                try:
                    old_species = self.get_object()
                    old_values = {
                        'old_name': old_species.name,
                        'old_scientific_name': old_species.scientific_name,
                        'old_family': str(old_species.family) if old_species.family else None,
                        'old_iucn_status': old_species.iucn_status,
                        'old_description': old_species.description,
                    }
                except Exception as e:
                    print(f"Warning: Could not get old species values: {e}")
            
            # Log the activity
            UserActivity.log_activity(
                user=self.request.user,
                activity_type=UserActivity.ActivityType.SPECIES_UPDATED,
                description=f"Updated species: {species.name} ({species.scientific_name})",
                ip_address=self.request.META.get('REMOTE_ADDR'),
                user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
                metadata={
                    'species_id': str(species.id),
                    'species_name': species.name,
                    'scientific_name': species.scientific_name,
                    'family': str(species.family) if species.family else None,
                    'iucn_status': species.iucn_status,
                    'old_values': old_values,
                    'new_values': {
                        'name': species.name,
                        'scientific_name': species.scientific_name,
                        'family': str(species.family) if species.family else None,
                        'iucn_status': species.iucn_status,
                        'description': species.description,
                    }
                }
            )
            
            messages.success(self.request, f"Species '{species.name}' has been updated successfully.")
            return super().form_valid(form)
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in SpeciesUpdateView.form_valid(): {error_details}")
            messages.error(self.request, f"Error updating species: {str(e)}")
            return super().form_invalid(form)

    def get_success_url(self):
        """Return URL to redirect to after successful update"""
        return reverse_lazy("fauna:species_detail", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs):
        """Add additional context data"""
        context = super().get_context_data(**kwargs)
        context["is_edit"] = True
        return context


class SpeciesDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """
    Archive a species (soft delete)

    Accessible by: ADMIN only
    """
    model = Species
    template_name = "fauna/species_confirm_delete.html"
    success_url = reverse_lazy("fauna:species_list")

    def test_func(self):
        """Check if user has required permissions"""
        user = self.request.user
        if not user.is_authenticated:
            return False

        # Check if user has species modification permission
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {'message': 'Access denied. Admin privileges required.'}, status=403)

    def delete(self, request, *args, **kwargs):
        """Archive the species instead of deleting"""
        species = self.get_object()
        
        # Log the activity
        UserActivity.log_activity(
            user=request.user,
            activity_type=UserActivity.ActivityType.SPECIES_ARCHIVED,
            description=f"Archived species: {species.name} ({species.scientific_name})",
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'species_id': str(species.id),
                'species_name': species.name,
                'scientific_name': species.scientific_name,
                'family': str(species.family) if species.family else None,
                'iucn_status': species.iucn_status,
                'reason': 'Soft delete - archived instead of permanent deletion'
            }
        )
        
        # Save the archived status first
        species.is_archived = True
        species.save(update_fields=['is_archived'])

        messages.success(request, f"Species '{species.name}' has been archived successfully.")
        return redirect(self.get_success_url())


class SpeciesArchivedListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    """
    Display list of archived species
    
    Accessible by: ADMIN only
    """
    model = Species
    template_name = "fauna/species_archived_list.html"
    context_object_name = "species_list"
    paginate_by = 50

    def test_func(self):
        """Check if user has required permissions"""
        user = self.request.user
        if not user.is_authenticated:
            return False
        if not hasattr(user, "role"):
            return False
        return user.role == "ADMIN"

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(self.request, "Authentication required.")
            return redirect("login")
        from django.shortcuts import render
        return render(self.request, '403.html', {'message': 'Access denied. Admin privileges required.'}, status=403)

    def get_queryset(self):
        """Return only archived species"""
        return Species.objects.filter(is_archived=True).order_by("name")

    def get_context_data(self, **kwargs):
        """Add additional context data"""
        context = super().get_context_data(**kwargs)
        context["total_archived"] = Species.objects.filter(is_archived=True).count()
        return context


class SpeciesRestoreView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """
    Restore an archived species
    
    Accessible by: ADMIN only
    """
    model = Species
    fields = []  # No fields needed, just restore
    template_name = "fauna/species_confirm_restore.html"

    def test_func(self):
        """Check if user has required permissions"""
        user = self.request.user
        if not user.is_authenticated:
            return False
        if not hasattr(user, "role"):
            return False
        return user.role == "ADMIN"

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(self.request, "Authentication required.")
            return redirect("login")
        from django.shortcuts import render
        return render(self.request, '403.html', {'message': 'Access denied. Admin privileges required.'}, status=403)

    def post(self, request, *args, **kwargs):
        """Restore the species"""
        species = self.get_object()
        
        # Log the activity
        UserActivity.log_activity(
            user=request.user,
            activity_type=UserActivity.ActivityType.SPECIES_UPDATED,
            description=f"Restored archived species: {species.name} ({species.scientific_name})",
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'species_id': str(species.id),
                'species_name': species.name,
                'scientific_name': species.scientific_name,
                'action': 'restored_from_archive'
            }
        )
        
        species.is_archived = False
        species.save()

        messages.success(request, f"Species '{species.name}' has been restored successfully.")
        return redirect("fauna:species_archived_list")


class SpeciesBulkDeleteView(LoginRequiredMixin, UserPassesTestMixin, View):
    """
    Permanently delete species records in bulk (admin-only emergency action)
    """

    confirmation_phrase = "DELETE ALL SPECIES"

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Authentication required.")
            return redirect("login")
        messages.error(self.request, "Access denied.")
        return redirect("fauna:species_list")

    def post(self, request, *args, **kwargs):
        confirm_text = request.POST.get("confirm_text", "").strip().upper()
        include_archived = request.POST.get("include_archived") == "on"

        if confirm_text != self.confirmation_phrase:
            messages.error(
                request,
                f"Bulk delete aborted. Please type '{self.confirmation_phrase}' to confirm.",
            )
            return redirect("fauna:species_list")

        species_qs = Species.objects.all() if include_archived else Species.objects.filter(is_archived=False)
        species_ids = list(species_qs.values_list("id", flat=True))
        total_to_delete = len(species_ids)

        if total_to_delete == 0:
            messages.info(request, "No species matched the purge criteria.")
            return redirect("fauna:species_list")

        from apps.locations.models import CensusObservation

        with transaction.atomic():
            CensusObservation.objects.filter(species_id__in=species_ids).update(species=None)
            deleted_count, _ = species_qs.delete()

        UserActivity.log_activity(
            user=request.user,
            activity_type=UserActivity.ActivityType.SPECIES_ARCHIVED,
            description=f"Bulk deleted {total_to_delete} species records",
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            metadata={
                "deleted_count": deleted_count,
                "include_archived": include_archived,
                "confirmation_phrase_used": True,
            },
        )

        messages.success(
            request,
            f"Deleted {total_to_delete} species. Related observations remain but are detached from species records.",
        )
        return redirect("fauna:species_list")


class SpeciesSuggestionsView(LoginRequiredMixin, View):
    """
    API endpoint for smart species suggestions
    
    Accessible by: ADMIN, FIELD_WORKER
    """
    
    def get(self, request):
        """Get species suggestions based on query"""
        query = request.GET.get('q', '').strip()
        
        if not query:
            return JsonResponse({'suggestions': []})
        
        # Check user permissions
        if not hasattr(request.user, 'role') or request.user.role not in ['ADMIN', 'FIELD_WORKER']:
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        # Use smart matching to get suggestions
        matcher = SpeciesMatcher()
        # Use find_species to get full Species objects, not just names
        matches = matcher.find_species(query, limit=10)
        
        # Format suggestions for JSON response
        formatted_suggestions = []
        for match in matches:
            species = match['species']
            formatted_suggestions.append({
                'id': str(species.id),
                'name': species.name,
                'scientific_name': species.scientific_name,
                'family': str(species.family) if species.family else None,
                'iucn_status': species.iucn_status,
                'score': match['score'],
                'match_type': match['match_type']
            })
        
        return JsonResponse({
            'suggestions': formatted_suggestions,
            'query': query,
            'total': len(formatted_suggestions)
        })


# Bird Family Management Views

class BirdFamilyListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    """List all bird families - accessible by users with can_modify_species permission"""
    model = BirdFamily
    template_name = 'fauna/family_list.html'
    context_object_name = 'families'
    paginate_by = 20

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        # Family management requires modify permission (navigation already gates this)
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        messages.error(self.request, "You do not have permission to access bird family management. Contact your administrator to request access.")
        return render(self.request, '403.html', {
            'message': 'Access denied. You do not have permission to access bird family management.',
            'feature': 'Bird Family Management'
        }, status=403)

    def get_queryset(self):
        queryset = BirdFamily.objects.all()
        
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category=category)
        
        # Filter by active status
        is_active = self.request.GET.get('is_active')
        if is_active == 'true':
            queryset = queryset.filter(is_active=True)
        elif is_active == 'false':
            queryset = queryset.filter(is_active=False)
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(display_name__icontains=search) |
                Q(description__icontains=search) |
                Q(scientific_name__icontains=search)
            )
        
        return queryset.order_by('category', 'display_name')

    def get_context_data(self, **kwargs):
        try:
            context = super().get_context_data(**kwargs)
            context['categories'] = BirdFamily.FamilyCategory.choices
            context['current_category'] = self.request.GET.get('category', '')
            context['current_search'] = self.request.GET.get('search', '')
            context['current_is_active'] = self.request.GET.get('is_active', '')
            
            # ✅ FIX: Add usage statistics - iterate over paginated object list
            from apps.locations.models import CensusObservation
            
            # Handle pagination - families could be a Page object
            families_list = context['families']
            if hasattr(families_list, 'object_list'):
                # It's a paginated page object
                families_list = families_list.object_list
            
            for family in families_list:
                try:
                    family.species_count = Species.objects.filter(family=family, is_archived=False).count()
                    
                    # ✅ FIX: Count distinct census records - use hybrid query to include all observations
                    # Get all species in this family
                    family_species = Species.objects.filter(family=family, is_archived=False)
                    family_species_names = list(family_species.values_list('name', flat=True))
                    family_species_ids = list(family_species.values_list('id', flat=True))
                    
                    # Count censuses with observations of these species (by both FK and name)
                    if family_species_ids or family_species_names:
                        family.census_count = CensusObservation.objects.filter(
                            Q(species__in=family_species_ids) | Q(species_name__in=family_species_names)
                        ).values('census').distinct().count()
                    else:
                        family.census_count = 0
                except Exception as e:
                    print(f"Error calculating stats for family {family.id}: {e}")
                    family.species_count = 0
                    family.census_count = 0
            
            return context
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in BirdFamilyListView.get_context_data(): {error_details}")
            # Return minimal context
            context = super().get_context_data(**kwargs)
            context['categories'] = BirdFamily.FamilyCategory.choices
            context['current_category'] = ''
            context['current_search'] = ''
            context['current_is_active'] = ''
            return context


class BirdFamilyDetailView(LoginRequiredMixin, DetailView):
    """View bird family details - accessible by all authenticated users"""
    model = BirdFamily
    template_name = 'fauna/family_detail.html'
    context_object_name = 'family'

    def get_context_data(self, **kwargs):
        try:
            context = super().get_context_data(**kwargs)
            family = self.get_object()
            
            # Get related species (non-archived)
            context['species'] = Species.objects.filter(family=family, is_archived=False).order_by('name')
            context['species_count'] = context['species'].count()
            
            # ✅ FIX: Count census observations - use hybrid query
            from apps.locations.models import CensusObservation
            
            # Get all species in this family
            family_species = Species.objects.filter(family=family, is_archived=False)
            family_species_names = list(family_species.values_list('name', flat=True))
            family_species_ids = list(family_species.values_list('id', flat=True))
            
            # Count censuses with observations of these species (by both FK and name)
            if family_species_ids or family_species_names:
                context['census_count'] = CensusObservation.objects.filter(
                    Q(species__in=family_species_ids) | Q(species_name__in=family_species_names)
                ).values('census').distinct().count()
            else:
                context['census_count'] = 0
            
            return context
        
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Error in BirdFamilyDetailView.get_context_data(): {error_details}")
            # Return minimal context
            context = super().get_context_data(**kwargs)
            context['species'] = []
            context['species_count'] = 0
            context['census_count'] = 0
            return context


class BirdFamilyCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    """Create new bird family"""
    model = BirdFamily
    form_class = BirdFamilyForm
    template_name = 'fauna/family_form.html'
    success_url = reverse_lazy('fauna:family_list')

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {
            'message': 'Access denied. You do not have permission to create bird families.',
            'feature': 'Bird Family Management'
        }, status=403)

    def form_valid(self, form):
        messages.success(self.request, f'Bird family "{form.instance.display_name}" created successfully.')
        
        # Log activity
        UserActivity.log_activity(
            user=self.request.user,
            activity_type=UserActivity.ActivityType.ADMIN_ACTION,
            description=f'Created bird family: {form.instance.display_name} ({form.instance.name})',
            ip_address=self.request.META.get('REMOTE_ADDR'),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'action': 'CREATE',
                'resource_type': 'BIRD_FAMILY',
                'family_id': str(form.instance.id),
                'family_name': form.instance.name,
                'display_name': form.instance.display_name,
            }
        )
        
        return super().form_valid(form)


class BirdFamilyUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Update bird family"""
    model = BirdFamily
    form_class = BirdFamilyForm
    template_name = 'fauna/family_form.html'

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {
            'message': 'Access denied. You do not have permission to edit bird families.',
            'feature': 'Bird Family Management'
        }, status=403)

    def get_success_url(self):
        """Return URL to redirect to after successful update"""
        return reverse_lazy('fauna:family_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        """Add additional context data"""
        context = super().get_context_data(**kwargs)
        context['is_edit'] = True
        return context

    def form_valid(self, form):
        messages.success(self.request, f'Bird family "{form.instance.display_name}" updated successfully.')
        
        # Log activity
        UserActivity.log_activity(
            user=self.request.user,
            activity_type=UserActivity.ActivityType.ADMIN_ACTION,
            description=f'Updated bird family: {form.instance.display_name} ({form.instance.name})',
            ip_address=self.request.META.get('REMOTE_ADDR'),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'action': 'UPDATE',
                'resource_type': 'BIRD_FAMILY',
                'family_id': str(form.instance.id),
                'family_name': form.instance.name,
                'display_name': form.instance.display_name,
            }
        )
        
        return super().form_valid(form)


class BirdFamilyDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """Delete bird family"""
    model = BirdFamily
    template_name = 'fauna/family_confirm_delete.html'
    success_url = reverse_lazy('fauna:family_list')

    def test_func(self):
        user = self.request.user
        if not user.is_authenticated:
            return False
        return has_permission(user, 'can_modify_species')

    def handle_no_permission(self):
        """Handle unauthorized access"""
        if not self.request.user.is_authenticated:
            messages.error(self.request, "Authentication required.")
            return redirect("login")

        from django.shortcuts import render
        return render(self.request, '403.html', {
            'message': 'Access denied. You do not have permission to delete bird families.',
            'feature': 'Bird Family Management'
        }, status=403)

    def delete(self, request, *args, **kwargs):
        family = self.get_object()
        
        # Check if family is being used (check all species)
        species_count = Species.objects.filter(family_id=family.id).count()
        if species_count > 0:
            messages.error(
                request, 
                f'Cannot delete "{family.display_name}" because it is being used by {species_count} species. '
                f'Please reassign or delete those species first.'
            )
            return redirect('fauna:family_list')
        
        # Only delete if no species associated
        messages.success(request, f'Bird family "{family.display_name}" deleted successfully.')
        
        # Log activity
        UserActivity.log_activity(
            user=request.user,
            activity_type=UserActivity.ActivityType.ADMIN_ACTION,
            description=f'Deleted bird family: {family.display_name} ({family.name})',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            metadata={
                'action': 'DELETE',
                'resource_type': 'BIRD_FAMILY',
                'family_id': str(family.id),
                'family_name': family.name,
                'display_name': family.display_name,
            }
        )
        
        # Actually delete the family (only reaches here if no species)
        return super().delete(request, *args, **kwargs)
