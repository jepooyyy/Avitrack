"""
Script to create code screenshots for thesis appendices
Creates images with Times New Roman font, 2-column layout, and readable font size
"""

from PIL import Image, ImageDraw, ImageFont
import os
from pathlib import Path
import textwrap

# Code snippets for each feature - using actual source code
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
    "census_management": {
        "title": "Census Management",
        "file": "apps/locations/models.py",
        "code": """class Census(models.Model):
    '''Individual census record with bird observations'''

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    month = models.ForeignKey(CensusMonth, on_delete=models.CASCADE)
    census_date = models.DateField()

    # Personnel
    lead_observer = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )
    field_team = models.ManyToManyField(User, blank=True)

    # Weather and conditions
    weather_conditions = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    # Census data
    total_birds = models.PositiveIntegerField(default=0)
    total_species = models.PositiveIntegerField(default=0)

    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "locations"
        ordering = ["census_date"]
        unique_together = ["month", "census_date"]

    def get_observations(self):
        return CensusObservation.objects.filter(
            census=self, is_archived=False
        )

    def update_totals(self):
        observations = self.get_observations()
        self.total_birds = sum(obs.count for obs in observations)
        distinct_species = observations.values('species_name').distinct().count()
        self.total_species = distinct_species
        self.save(update_fields=['total_birds', 'total_species'])"""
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=200)
    site_type = models.CharField(max_length=20, choices=SITE_TYPES)
    coordinates = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    # Image support
    image = models.ImageField(
        upload_to=site_image_upload_path, null=True, blank=True
    )

    status = models.CharField(max_length=20, choices=SITE_STATUS)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        app_label = "locations"
        ordering = ["name"]

    def __str__(self):
        return self.name"""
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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=255, unique=True)
    scientific_name = models.CharField(max_length=255, unique=True)
    family = models.ForeignKey(
        BirdFamily, on_delete=models.SET_NULL, null=True, blank=True
    )
    iucn_status = models.CharField(
        max_length=2, choices=IUCNStatus.choices
    )
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="species_images/", blank=True, null=True
    )
    is_archived = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        '''Override save to update related text fields'''
        if self.pk:
            try:
                old_species = Species.objects.get(pk=self.pk)
                if old_species.name != self.name:
                    self._update_related_text_fields(
                        old_species.name, self.name
                    )
            except Species.DoesNotExist:
                pass
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name"""
    },
    "analytics": {
        "title": "Analytics",
        "file": "apps/analytics_new/views.py",
        "code": """@login_required
@permission_required('can_access_analytics')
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

    # Count species with observations - handle both FK and name
    species_with_fk = CensusObservation.objects.exclude(
        species__isnull=True
    ).values('species').distinct().count()
    species_without_fk = CensusObservation.objects.filter(
        species__isnull=True
    ).values('species_name').distinct().count()
    species_with_observations = species_with_fk + species_without_fk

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

    context = {
        'total_birds': total_birds,
        'total_sites': total_sites,
        'total_species': species_with_observations,
        'recent_census': recent_census,
        'species_data': top_species_data,
        'page_title': 'Analytics Dashboard',
    }

    return render(request, 'analytics_new/dashboard.html', context)"""
    },
    "weather_forecasting": {
        "title": "Weather Forecasting",
        "file": "apps/weather/models.py",
        "code": """class WeatherForecast(models.Model):
    '''Model for storing weather forecast data'''

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)

    # Location and timing
    site = models.ForeignKey(
        "locations.Site", on_delete=models.CASCADE, null=True, blank=True
    )
    forecast_date = models.DateField()
    forecast_time = models.TimeField()

    # Weather data
    temperature = models.DecimalField(max_digits=4, decimal_places=1)
    humidity = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    wind_speed = models.DecimalField(max_digits=4, decimal_places=1)
    wind_direction = models.CharField(max_length=10)
    precipitation = models.DecimalField(max_digits=5, decimal_places=2)
    precipitation_probability = models.IntegerField(null=True, blank=True)
    pressure = models.DecimalField(max_digits=6, decimal_places=2)
    weather_code = models.IntegerField(null=True, blank=True)
    cloud_cover = models.IntegerField(null=True, blank=True)

    # Condition classifications
    weather_condition = models.CharField(
        max_length=20, choices=WeatherCondition.choices
    )
    visibility = models.DecimalField(max_digits=4, decimal_places=1)

    # Tide information (for coastal sites)
    tide_condition = models.CharField(
        max_length=20, choices=TideCondition.choices, null=True, blank=True
    )
    tide_height = models.DecimalField(
        max_digits=4, decimal_places=2, null=True, blank=True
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
    }
}

# Pair features for 2-column layout
FEATURE_PAIRS = [
    ("user_management", "census_management"),
    ("site_management", "species_management"),
    ("analytics", "weather_forecasting"),
]


def get_times_new_roman_font(size):
    """Get Times New Roman font with fallback options"""
    font_paths = [
        'C:/Windows/Fonts/times.ttf',  # Times New Roman
        'C:/Windows/Fonts/timesi.ttf',  # Times New Roman Italic
        'C:/Windows/Fonts/timesbd.ttf',  # Times New Roman Bold
        '/System/Library/Fonts/Times.ttc',  # macOS
        '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',  # Linux
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except:
                continue
    
    # Fallback to default font
    return ImageFont.load_default()


def wrap_text(text, font, max_width):
    """Wrap text to fit within max_width"""
    lines = []
    for line in text.split('\n'):
        words = line.split(' ')
        current_line = []
        current_width = 0
        
        for word in words:
            word_width = font.getlength(word + ' ')
            if current_width + word_width > max_width and current_line:
                lines.append(' '.join(current_line))
                current_line = [word]
                current_width = word_width
            else:
                current_line.append(word)
                current_width += word_width
        
        if current_line:
            lines.append(' '.join(current_line))
    
    return lines


def draw_code_column(draw, code_text, title, file_path, x_start, y_start, width, font_size=60):
    """Draw code in a column with Times New Roman font - optimized for readability"""
    # Use Times New Roman font - larger for readability when zoomed
    code_font = get_times_new_roman_font(font_size)
    title_font = get_times_new_roman_font(font_size + 5)  # Larger title
    file_font = get_times_new_roman_font(font_size - 2)  # Smaller file path
    
    y = y_start
    
    # Draw title (bold/larger)
    draw.text((x_start, y), title, fill='black', font=title_font)
    y += int(font_size * 2.0)
    
    # Draw file path (greyed out, smaller)
    draw.text((x_start, y), file_path, fill='#666666', font=file_font)
    y += int(font_size * 1.3)
    
    # Draw thin separator line
    draw.line([(x_start, y), (x_start + width - 10, y)], fill='#cccccc', width=1)
    y += int(font_size * 1.2)
    
    # Draw code - preserve original formatting
    line_height = int(font_size * 1.4)  # Tighter line spacing
    available_width = width - 10
    
    lines = code_text.split('\n')
    for line in lines:
        # Check if line fits
        line_width = code_font.getlength(line)
        
        if line_width <= available_width:
            # Line fits, draw as-is (preserves indentation)
            draw.text((x_start, y), line, fill='black', font=code_font)
            y += line_height
        else:
            # Line too long - wrap intelligently
            # Preserve indentation
            stripped_line = line.lstrip()
            indent = len(line) - len(stripped_line)
            indent_spaces = ' ' * indent
            
            # Try to wrap at spaces or operators
            words = stripped_line.split(' ')
            current_line = indent_spaces
            
            for word in words:
                test_line = current_line + word + ' '
                test_width = code_font.getlength(test_line)
                
                if test_width <= available_width:
                    current_line = test_line
                else:
                    # Draw current line if it has content
                    if current_line.strip():
                        draw.text((x_start, y), current_line.rstrip(), fill='black', font=code_font)
                        y += line_height
                    # Start new line with indentation
                    current_line = indent_spaces + word + ' '
            
            # Draw remaining line
            if current_line.strip():
                draw.text((x_start, y), current_line.rstrip(), fill='black', font=code_font)
                y += line_height
    
    return y


def create_two_column_screenshot(feature1_key, feature2_key, output_path, width=2400, height=3200, font_size=60):
    """Create a screenshot with two features side by side - optimized for readability"""
    # Create white image
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Column settings - 1cm spacing between columns, larger font for readability
    margin = 40
    column_spacing = 118  # 1cm spacing at 300 DPI (1cm ≈ 118 pixels)
    column_width = (width - 2 * margin - column_spacing) // 2
    
    # Get feature data
    feature1 = CODE_SNIPPETS[feature1_key]
    feature2 = CODE_SNIPPETS[feature2_key]
    
    # Left column
    x_left = margin
    y_left = margin + 10
    y_left_end = draw_code_column(
        draw, feature1['code'], feature1['title'], feature1['file'],
        x_left, y_left, column_width, font_size
    )
    
    # Right column - closer to left column
    x_right = margin + column_width + column_spacing
    y_right = margin + 10
    y_right_end = draw_code_column(
        draw, feature2['code'], feature2['title'], feature2['file'],
        x_right, y_right, column_width, font_size
    )
    
    # Crop to actual content height + margin
    actual_height = max(y_left_end, y_right_end) + margin
    if actual_height < height:
        img = img.crop((0, 0, width, actual_height))
    
    # Save image
    img.save(output_path, 'PNG', dpi=(300, 300))  # High DPI for print quality
    print(f"Created: {output_path} ({width}x{actual_height})")


def main():
    """Generate all code screenshots with 2-column layout"""
    output_dir = Path("docs/code_screenshots")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Font sizes for each pair
    font_sizes = [60, 46, 46]  # Different font sizes for each pair
    
    for idx, (feature1_key, feature2_key) in enumerate(FEATURE_PAIRS, 1):
        output_path = output_dir / f"thesis_code_screenshot_{idx}.png"
        font_size = font_sizes[idx - 1]  # Get font size for this pair
        create_two_column_screenshot(
            feature1_key,
            feature2_key,
            str(output_path),
            font_size=font_size
        )
    
    print(f"\nAll thesis screenshots created in: {output_dir}")
    print("Features paired as:")
    print("  1. User Management + Census Management (font size: 60)")
    print("  2. Site Management + Species Management (font size: 46)")
    print("  3. Analytics + Weather Forecasting (font size: 46)")


if __name__ == "__main__":
    main()
