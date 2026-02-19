"""
Script to create code screenshots for documentation
Creates 1920x1080 images with white background and syntax-highlighted code
"""

from PIL import Image, ImageDraw, ImageFont
import os
from pathlib import Path

# Code snippets for each feature
CODE_SNIPPETS = {
    "user_management": {
        "title": "User Management",
        "file": "apps/admin_system/views.py",
        "code": """@login_required
@user_passes_test(admin_required)
def user_management(request):
    '''
    Beautiful user management interface
    '''
    users = User.objects.all().order_by('-date_joined')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(employee_id__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Filter by role
    role_filter = request.GET.get('role', '')
    if role_filter:
        users = users.filter(role=role_filter)
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'inactive':
        users = users.filter(is_active=False)
    elif status_filter == 'archived':
        users = users.filter(is_archived=True)
    
    # Pagination
    paginator = Paginator(users, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Statistics
    user_stats = {
        'total': User.objects.count(),
        'active': User.objects.filter(is_active=True).count(),
        'inactive': User.objects.filter(is_active=False).count(),
        'archived': User.objects.filter(is_archived=True).count(),
        'admins': User.objects.filter(role__in=['ADMIN', 'SUPERADMIN']).count(),
        'field_workers': User.objects.filter(role='FIELD_WORKER').count(),
    }
    
    context = {
        'page_obj': page_obj,
        'user_stats': user_stats,
        'search_query': search_query,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'page_title': 'User Management',
    }
    
    return render(request, 'admin_system/user_management.html', context)"""
    },
    "species_management": {
        "title": "Species Management",
        "file": "apps/fauna/models.py",
        "code": """class Species(OptimizableImageMixin):
    class IUCNStatus(models.TextChoices):
        LEAST_CONCERN = "LC", "Least Concern"
        NEAR_THREATENED = "NT", "Near Threatened"
        VULNERABLE = "VU", "Vulnerable"
        ENDANGERED = "EN", "Endangered"
        CRITICALLY_ENDANGERED = "CR", "Critically Endangered"
        EXTINCT_IN_THE_WILD = "EW", "Extinct in the Wild"
        EXTINCT = "EX", "Extinct"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, 
                           help_text="Common name of the species")
    scientific_name = models.CharField(max_length=255, unique=True, 
                                      help_text="Scientific name of the species")
    family = models.ForeignKey(BirdFamily, on_delete=models.SET_NULL, 
                              null=True, blank=True, 
                              help_text="Bird family classification")
    iucn_status = models.CharField(max_length=2, choices=IUCNStatus.choices, 
                                  help_text="IUCN conservation status")
    description = models.TextField(blank=True, 
                                  help_text="Additional description or notes")
    image = models.ImageField(upload_to="species_images/", blank=True, null=True, 
                             help_text="Representative image of the species")
    is_archived = models.BooleanField(default=False, 
                                     help_text="Whether this species is archived")

    def save(self, *args, **kwargs):
        '''Override save to update related text fields when name changes'''
        if self.pk:
            try:
                old_species = Species.objects.get(pk=self.pk)
                if old_species.name != self.name:
                    self._update_related_text_fields(old_species.name, self.name)
            except Species.DoesNotExist:
                pass
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name"""
    },
    "site_management": {
        "title": "Site Management",
        "file": "apps/locations/models.py",
        "code": """class Site(OptimizableImageMixin):
    '''Site model for wildlife monitoring locations'''

    SITE_TYPES = [
        ("wetland", "Wetland"),
        ("forest", "Forest"),
        ("grassland", "Grassland"),
        ("urban", "Urban"),
        ("coastal", "Coastal"),
        ("mountain", "Mountain"),
        ("other", "Other"),
    ]

    SITE_STATUS = [
        ("active", "Active"),
        ("inactive", "Inactive"),
        ("monitoring", "Under Monitoring"),
        ("restricted", "Restricted Access"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    site_type = models.CharField(max_length=20, choices=SITE_TYPES, 
                                 default="other")
    coordinates = models.CharField(max_length=100, blank=False, 
                                  help_text="Latitude, Longitude (e.g., 14.5995, 120.9842)")
    description = models.TextField(blank=True)

    # Image support
    image = models.ImageField(
        upload_to=site_image_upload_path,
        null=True,
        blank=True,
        help_text="Site image for card display"
    )

    status = models.CharField(max_length=20, choices=SITE_STATUS, 
                             default="active")
    is_archived = models.BooleanField(default=False, 
                                     help_text="Archive site instead of deleting")
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.ForeignKey(User, on_delete=models.SET_NULL, 
                                   null=True, blank=True, 
                                   related_name="archived_sites")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, 
                                  null=True, blank=True)

    class Meta:
        app_label = "locations"
        ordering = ["name"]
        verbose_name = "Site"
        verbose_name_plural = "Sites"

    def __str__(self):
        return self.name"""
    },
    "census_management": {
        "title": "Census Management",
        "file": "apps/locations/models.py",
        "code": """class Census(models.Model):
    '''Individual census record with bird observations and personnel'''

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    month = models.ForeignKey(CensusMonth, on_delete=models.CASCADE, 
                             related_name="census_records")
    census_date = models.DateField(help_text="Date when census was conducted")

    # Personnel who conducted the fieldwork
    lead_observer = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lead_census",
        help_text="Primary observer who led the fieldwork"
    )
    field_team = models.ManyToManyField(
        User,
        blank=True,
        related_name="census_team",
        help_text="All personnel who participated in the fieldwork"
    )

    # Weather and conditions
    weather_conditions = models.CharField(
        max_length=200,
        blank=True,
        help_text="Weather conditions during census"
    )
    notes = models.TextField(blank=True, help_text="General census notes")

    # Census data (computed fields)
    total_birds = models.PositiveIntegerField(default=0, 
                                             help_text="Total birds observed")
    total_species = models.PositiveIntegerField(default=0, 
                                               help_text="Total species observed")

    is_archived = models.BooleanField(default=False, 
                                     help_text="Archive census instead of deleting")
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "locations"
        ordering = ["census_date"]
        unique_together = ["month", "census_date"]
        verbose_name = "Census"
        verbose_name_plural = "Census Records"

    def get_observations(self):
        '''Get all bird observations for this census'''
        return CensusObservation.objects.filter(census=self)

    def update_totals(self):
        '''Update total birds and species counts'''
        observations = self.get_observations()
        self.total_birds = sum(obs.count for obs in observations)
        self.total_species = observations.values('species').distinct().count()
        self.save(update_fields=['total_birds', 'total_species', 'updated_at'])"""
    },
    "weather_forecasting": {
        "title": "Weather Forecasting",
        "file": "apps/weather/models.py",
        "code": """class WeatherForecast(models.Model):
    '''Model for storing weather forecast data'''

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Location and timing
    site = models.ForeignKey(
        "locations.Site", on_delete=models.CASCADE, 
        related_name="weather_forecasts",
        null=True, blank=True
    )
    forecast_date = models.DateField()
    forecast_time = models.TimeField()

    # Weather data
    temperature = models.DecimalField(
        max_digits=4, decimal_places=1, help_text="Temperature in Celsius"
    )
    humidity = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)], 
        help_text="Humidity percentage"
    )
    wind_speed = models.DecimalField(max_digits=4, decimal_places=1, 
                                    help_text="Wind speed in km/h")
    wind_direction = models.CharField(
        max_length=10, help_text="Wind direction (N, S, E, W, NE, etc.)"
    )
    precipitation = models.DecimalField(
        max_digits=5, decimal_places=2, help_text="Precipitation in mm"
    )
    precipitation_probability = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)], 
        null=True, blank=True, help_text="Precipitation probability percentage"
    )
    pressure = models.DecimalField(
        max_digits=6, decimal_places=2, help_text="Atmospheric pressure in hPa"
    )
    weather_code = models.IntegerField(
        null=True, blank=True, help_text="WMO weather code"
    )
    cloud_cover = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)], 
        null=True, blank=True, help_text="Cloud cover percentage"
    )

    # Condition classifications
    weather_condition = models.CharField(max_length=20, 
                                        choices=WeatherCondition.choices)
    visibility = models.DecimalField(max_digits=4, decimal_places=1, 
                                    help_text="Visibility in km")

    # Tide information (for coastal sites)
    tide_condition = models.CharField(
        max_length=20, choices=TideCondition.choices, null=True, blank=True
    )
    tide_height = models.DecimalField(
        max_digits=4, decimal_places=2, null=True, blank=True, 
        help_text="Tide height in meters"
    )

    # API source and data
    api_source = models.CharField(max_length=20, choices=WeatherAPI.choices)
    api_response_data = models.JSONField(default=dict, blank=True)
    last_updated = models.DateTimeField(auto_now=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["forecast_date", "forecast_time"]
        verbose_name = "Weather Forecast"
        verbose_name_plural = "Weather Forecasts"."""
    },
    "analytics": {
        "title": "Analytics",
        "file": "apps/analytics_new/views.py",
        "code": """@login_required
def dashboard_view(request):
    '''Main analytics dashboard reading directly from operational data'''

    # Get summary statistics from census observations
    from django.db.models import Sum, Count
    from apps.locations.models import CensusObservation, Census, Site

    # Total birds from all census observations
    total_birds = CensusObservation.objects.aggregate(
        total=Sum('count')
    )['total'] or 0

    # Count active sites and species
    total_sites = Site.objects.filter(is_archived=False).count()

    # Count species with observations
    species_with_observations = CensusObservation.objects.values(
        'species'
    ).distinct().count()

    # Recent census records (last 10 records)
    recent_census = Census.objects.select_related(
        'lead_observer', 'month__year__site'
    ).order_by('-census_date')[:10]

    # Get top 10 species by total count
    top_species_data = CensusObservation.objects.values(
        'species__name', 'species__scientific_name', 'species__iucn_status'
    ).annotate(
        total_count=Sum('count')
    ).order_by('-total_count')[:10]

    species_data = []
    for species_data_item in top_species_data:
        species_data.append({
            'name': species_data_item['species__name'] or 'Unknown Species',
            'scientific_name': species_data_item['species__scientific_name'] or '-',
            'count': species_data_item['total_count'] or 0,
            'iucn_status': species_data_item['species__iucn_status'] or 'LC',
        })

    # Get top sites by bird count
    site_counts = CensusObservation.objects.values(
        'census__month__year__site'
    ).annotate(
        total_birds=Sum('count'),
        species_count=Count('species', distinct=True)
    ).order_by('-total_birds')[:5]

    context = {
        'total_birds': total_birds,
        'total_sites': total_sites,
        'total_species': species_with_observations,
        'recent_census': recent_census,
        'species_data': species_data,
        'top_sites': top_sites,
        'page_title': 'Analytics Dashboard',
    }

    return render(request, 'analytics_new/dashboard.html', context)"""
    }
}


def create_code_screenshot(title, file_path, code, output_path, width=1920, height=1080):
    """Create a screenshot image with code on white background"""
    # Create white image
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a monospace font, fallback to default
    try:
        # Try to use Consolas (Windows) or Courier (Linux/Mac)
        font_paths = [
            'C:/Windows/Fonts/consola.ttf',
            'C:/Windows/Fonts/consolab.ttf',
            '/System/Library/Fonts/Menlo.ttc',
            '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
        ]
        font = None
        for path in font_paths:
            if os.path.exists(path):
                try:
                    font = ImageFont.truetype(path, 20)
                    break
                except:
                    continue
        if font is None:
            font = ImageFont.load_default()
    except:
        font = ImageFont.load_default()
    
    # Draw title
    title_y = 40
    title_font_size = 32
    try:
        title_font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', title_font_size)
    except:
        try:
            title_font = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', title_font_size)
        except:
            title_font = ImageFont.load_default()
    
    draw.text((50, title_y), title, fill='black', font=title_font)
    
    # Draw file path
    file_y = title_y + 50
    draw.text((50, file_y), file_path, fill='#666666', font=font)
    
    # Draw separator line
    line_y = file_y + 30
    draw.line([(50, line_y), (width - 50, line_y)], fill='#cccccc', width=2)
    
    # Draw code
    code_start_y = line_y + 40
    line_height = 28
    max_lines = (height - code_start_y - 40) // line_height
    
    lines = code.split('\n')
    lines = lines[:max_lines]  # Limit lines to fit
    
    x = 50
    y = code_start_y
    
    for line in lines:
        # Truncate long lines
        max_chars = (width - 100) // 12  # Approximate character width
        if len(line) > max_chars:
            line = line[:max_chars - 3] + '...'
        
        draw.text((x, y), line, fill='black', font=font)
        y += line_height
        
        if y + line_height > height - 40:
            break
    
    # Save image
    img.save(output_path, 'PNG')
    print(f"Created: {output_path}")


def main():
    """Generate all code screenshots"""
    output_dir = Path("docs/code_screenshots")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for key, snippet in CODE_SNIPPETS.items():
        output_path = output_dir / f"{key}_code.png"
        create_code_screenshot(
            snippet["title"],
            snippet["file"],
            snippet["code"],
            str(output_path)
        )
    
    print(f"\nAll screenshots created in: {output_dir}")


if __name__ == "__main__":
    main()




