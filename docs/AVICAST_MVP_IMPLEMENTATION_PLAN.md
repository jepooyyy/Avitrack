# AVICAST MVP Implementation Plan: Django + Vue.js + PostgreSQL Stack

## Executive Summary

AVICAST's transformation from traditional biodiversity management (spreadsheets, paper records) to a modern CRM requires rebuilding on a **Django + Vue.js + PostgreSQL** technology stack. This MVP plan outlines the systematic approach to replacing chaotic data management with **centralized databases**, **intuitive interfaces**, and **real-time analytics** for researchers and conservationists.

---

## 1. System Architecture & Technology Stack

### Overview

The MVP uses **three-tier architecture** separating frontend, backend, and database layers. This separation enables **scalability**, **maintainability**, and **independent development** of UI and business logic.

### Core Components

#### **1.1 Backend (Django 5.0+)**

**Purpose**: API server and business logic layer

**Key Technologies**:
- **Django REST Framework (DRF)**: Exposes RESTful APIs for Vue.js frontend
- **Django ORM**: Database abstraction layer for PostgreSQL
- **Django Sessions**: User authentication and session management
- **Celery** (optional): Background task processing for AI image analysis

**Implementation Strategy**:
```python
# apps/api/ structure
api/
├── authentication/     # Login, token management
├── users/             # User CRUD operations
├── species/           # Species management endpoints
├── sites/             # Site and census data
├── image_processing/  # AI detection workflows
└── analytics/         # Data aggregation endpoints
```

**Key Features**:
- **RESTful API Design**: Standard HTTP methods (GET, POST, PUT, DELETE)
- **JWT Authentication**: Secure token-based auth for Vue.js
- **Role-Based Permissions**: SUPERADMIN, ADMIN, FIELD_WORKER access control
- **API Versioning**: `/api/v1/` for future compatibility

---

#### **1.2 Frontend (Vue.js 3)**

**Purpose**: Interactive user interface and data visualization

**Key Technologies**:
- **Vue 3 Composition API**: Modern reactive framework
- **Pinia**: State management for user data, permissions, notifications
- **Axios**: HTTP client for API communication
- **Chart.js**: Analytics visualization
- **Vue Router**: Client-side navigation
- **Element Plus** or **PrimeVue**: UI component library

**Implementation Strategy**:
```javascript
// src/ structure
src/
├── views/
│   ├── auth/           # Login, password reset
│   ├── admin/          # User management dashboard
│   ├── species/        # Species CRUD
│   ├── sites/          # Site management
│   ├── image-processing/  # AI workflow UI
│   └── analytics/      # Charts and reports
├── components/         # Reusable Vue components
├── stores/            # Pinia stores (auth, user, data)
├── services/          # API service layer
└── router/            # Route definitions
```

**Key Features**:
- **Responsive Design**: Mobile-first approach for field workers
- **Real-Time Updates**: WebSocket or polling for live data
- **Form Validation**: Client-side validation with VeeValidate
- **Dark Mode**: Optional theme switching

---

#### **1.3 Database (PostgreSQL 14+)**

**Purpose**: Centralized data storage with **ACID compliance**

**Key Technologies**:
- **PostgreSQL**: Advanced relational database
- **PostGIS Extension**: Geospatial data for site coordinates
- **Full-Text Search**: Fast species name searching
- **JSON Fields**: Flexible data for dynamic fields

**Schema Strategy**:
```sql
-- Core tables
users_user              -- Authentication & roles
fauna_species           -- Species master data
locations_site          -- Monitoring locations
locations_censusobservation  -- Census data
image_processing_imageupload  -- AI processing
analytics_*             -- Pre-aggregated data
```

**Key Features**:
- **Normalization**: Eliminates data redundancy
- **Foreign Keys**: Ensures data integrity
- **Indexes**: Optimizes query performance
- **Backups**: Automated daily backups
- **Migration System**: Django migrations for schema changes

---

## 2. Feature Development Roadmap

### Phase 1: Foundation (Weeks 1-4)

**Core Authentication & User Management**

#### **2.1 User Authentication System**

**Components**:
- **Django Backend**: `apps/users/` models and views
- **Vue Login**: `src/views/auth/Login.vue`
- **JWT Tokens**: Secure API authentication

**Implementation**:
```python
# Django: apps/users/views.py
@api_view(['POST'])
def login(request):
    user = authenticate(
        employee_id=request.data['employee_id'],
        password=request.data['password']
    )
    if user:
        token = generate_jwt_token(user)
        return Response({'token': token, 'role': user.role})
    return Response({'error': 'Invalid credentials'}, status=401)
```

```javascript
// Vue: src/views/auth/Login.vue
const login = async (credentials) => {
  const response = await axios.post('/api/v1/auth/login/', credentials);
  localStorage.setItem('token', response.data.token);
  router.push('/dashboard');
};
```

**Key Features**:
- ✅ Role-based redirect (SUPERADMIN → Admin Portal, ADMIN/FIELD_WORKER → Main App)
- ✅ Password change on first login
- ✅ Session management with token refresh
- ✅ Remember me functionality

---

#### **2.2 User Management (Admin Portal)**

**Components**:
- **Django API**: CRUD endpoints for user management
- **Vue Dashboard**: User list, create, edit, delete interfaces
- **Pinia Store**: User data state management

**Implementation**:
```python
# Django: apps/api/users/serializers.py
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'employee_id', 'first_name', 'last_name', 
                  'role', 'account_status']
        read_only_fields = ['employee_id']
```

```javascript
// Vue: src/stores/userStore.js (Pinia)
export const useUserStore = defineStore('user', {
  state: () => ({
    users: [],
    currentUser: null
  }),
  actions: {
    async fetchUsers() {
      const response = await axios.get('/api/v1/users/');
      this.users = response.data;
    }
  }
});
```

**Key Features**:
- ✅ Auto-generate employee ID (YY-MMDD-NNN format)
- ✅ Bulk actions (archive, disable, activate)
- ✅ Search and filter by role/status
- ✅ Credentials modal display

---

### Phase 2: Species & Site Management (Weeks 5-8)

#### **2.3 Species Management Module**

**Components**:
- **Django API**: Species CRUD, family management
- **Vue Species Pages**: List, create, edit, detail views
- **Image Upload**: Species photo management

**Implementation**:
```python
# Django: apps/fauna/models.py
class Species(models.Model):
    name = models.CharField(max_length=200)
    scientific_name = models.CharField(max_length=200)
    family = models.ForeignKey(BirdFamily, on_delete=models.SET_NULL)
    iucn_status = models.CharField(max_length=20)
    image = models.ImageField(upload_to='species/')
    is_archived = models.BooleanField(default=False)
```

```javascript
// Vue: src/views/species/SpeciesList.vue
<template>
  <div>
    <el-table :data="species" @selection-change="handleSelectionChange">
      <el-table-column type="selection" />
      <el-table-column prop="name" label="Species" />
      <el-table-column prop="iucn_status" label="IUCN Status" />
      <el-table-column label="Actions">
        <template #default="{ row }">
          <el-button @click="editSpecies(row)">Edit</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>
```

**Key Features**:
- ✅ Family categorization (Water Birds, Raptors, etc.)
- ✅ IUCN status tracking
- ✅ Species image upload with optimization
- ✅ Archive functionality (soft delete)
- ✅ Species detail view with observation history

---

#### **2.4 Site & Census Management**

**Components**:
- **Django API**: Hierarchical data (Site → Year → Month → Census → Observations)
- **Vue Site Dashboard**: Card-based site listing
- **Census Forms**: Multi-level navigation and data entry

**Implementation**:
```python
# Django: apps/locations/models.py
class Site(models.Model):
    name = models.CharField(max_length=200)
    coordinates = models.CharField(max_length=100)  # GPS coordinates
    site_type = models.CharField(max_length=50)
    status = models.CharField(max_length=50)
    image = models.ImageField(upload_to='sites/')

class CensusObservation(models.Model):
    census = models.ForeignKey(Census, on_delete=models.CASCADE)
    species = models.ForeignKey('fauna.Species', on_delete=models.CASCADE)
    count = models.IntegerField()
    notes = models.TextField(blank=True)
```

```javascript
// Vue: src/views/sites/SiteDetail.vue
<template>
  <div>
    <el-card>
      <h2>{{ site.name }}</h2>
      <el-button @click="viewCensus">View Census Data</el-button>
      <el-button @click="addObservation">Add Observation</el-button>
    </el-card>
    
    <!-- Years List -->
    <el-tabs v-model="activeTab">
      <el-tab-pane v-for="year in years" :key="year" :label="year">
        <MonthList :year="year" :site-id="siteId" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>
```

**Key Features**:
- ✅ Hierarchical navigation (Year → Month → Census → Observations)
- ✅ Auto-calculation of totals (census → month → year)
- ✅ Import/Export Excel functionality
- ✅ GPS coordinate validation and parsing
- ✅ Batch observation entry

---

### Phase 3: AI Image Processing (Weeks 9-12)

#### **2.5 Image Processing Workflow**

**Components**:
- **Django Backend**: YOLO model integration, processing pipeline
- **Vue UI**: Multi-stage workflow (Upload → Process → Review → Allocate)
- **Celery** (optional): Async processing for large batches

**Implementation**:
```python
# Django: apps/image_processing/services.py
from ultralytics import YOLO

def process_bird_image(image_path):
    model = YOLO('models/egret_500_model.pt')
    results = model(image_path)
    
    detections = []
    for result in results:
        boxes = result.boxes
        for box in boxes:
            detections.append({
                'species': model.names[int(box.cls)],
                'confidence': float(box.conf),
                'bbox': box.xyxy[0].tolist()
            })
    return detections
```

```javascript
// Vue: src/views/image-processing/ProcessView.vue
<template>
  <div>
    <el-upload
      :action="uploadUrl"
      :on-success="handleUploadSuccess"
      multiple
      drag>
      <i class="el-icon-upload"></i>
      <div>Drag images here or click to upload</div>
    </el-upload>
    
    <el-button @click="startProcessing" :loading="processing">
      Process Images
    </el-button>
  </div>
</template>
```

**Key Features**:
- ✅ 5-stage workflow: CAPTURE → CLARIFY → ORGANIZE → REFLECT → ENGAGE
- ✅ YOLO model for 6 egret species detection
- ✅ Bounding box visualization on images
- ✅ Approval/rejection workflow
- ✅ Allocate results to census data
- ✅ Batch processing with progress tracking

---

### Phase 4: Analytics & Reporting (Weeks 13-16)

#### **2.6 Analytics Dashboard**

**Components**:
- **Django API**: Data aggregation endpoints
- **Vue Charts**: Chart.js visualizations
- **Report Generation**: PDF/Excel export

**Implementation**:
```python
# Django: apps/analytics/api_views.py
@api_view(['GET'])
def species_distribution(request):
    data = CensusObservation.objects.values('species__name')\
        .annotate(total=Sum('count'))\
        .order_by('-total')
    return Response(data)
```

```javascript
// Vue: src/views/analytics/Dashboard.vue
<script setup>
import { Line } from 'vue-chartjs';

const chartData = ref({
  labels: ['Jan', 'Feb', 'Mar'],
  datasets: [{
    label: 'Bird Count',
    data: [12, 19, 3]
  }]
});
</script>

<template>
  <Line :data="chartData" />
</template>
```

**Key Features**:
- ✅ Species distribution charts (bar, pie, line)
- ✅ Site performance analytics
- ✅ Population trends over time
- ✅ Annual comparison reports
- ✅ Print and download functionality (PDF, Excel, CSV)

---

## 3. Key Implementation Patterns

### **3.1 API-First Development**

**Pattern**: Backend APIs drive frontend functionality

**Benefits**:
- ✅ Frontend and backend develop independently
- ✅ API testing before UI implementation
- ✅ Mobile app can reuse same APIs
- ✅ API documentation with Swagger/OpenAPI

**Example**:
```python
# Django: apps/species/api_views.py
class SpeciesViewSet(viewsets.ModelViewSet):
    queryset = Species.objects.filter(is_archived=False)
    serializer_class = SpeciesSerializer
    permission_classes = [IsAuthenticated, HasPermission]
    
    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        species = self.get_object()
        species.is_archived = True
        species.save()
        return Response({'status': 'archived'})
```

---

### **3.2 State Management with Pinia**

**Pattern**: Centralized state for user data, permissions, notifications

**Benefits**:
- ✅ Single source of truth for data
- ✅ Reactive updates across components
- ✅ Persistent state on page refresh
- ✅ DevTools debugging

**Example**:
```javascript
// Pinia: src/stores/authStore.js
export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    token: localStorage.getItem('token'),
    permissions: []
  }),
  getters: {
    isAuthenticated: (state) => !!state.token,
    userRole: (state) => state.user?.role
  },
  actions: {
    async login(credentials) {
      const response = await axios.post('/api/v1/auth/login/', credentials);
      this.token = response.data.token;
      this.user = response.data.user;
      localStorage.setItem('token', this.token);
    }
  }
});
```

---

### **3.3 Component-Based Architecture**

**Pattern**: Reusable Vue components for common UI elements

**Benefits**:
- ✅ Consistent UI across application
- ✅ Faster development with pre-built components
- ✅ Easier maintenance and updates
- ✅ Component testing

**Example**:
```javascript
// Vue: src/components/UserCard.vue
<template>
  <el-card>
    <el-avatar :src="user.avatar" />
    <h3>{{ user.first_name }} {{ user.last_name }}</h3>
    <el-tag :type="getStatusType(user.status)">{{ user.status }}</el-tag>
  </el-card>
</template>
```

---

## 4. Deployment & DevOps

### **4.1 Development Environment Setup**

**Tools**:
- **Docker**: Containerized development environment
- **Docker Compose**: Multi-container orchestration
- **npm/pip**: Package management
- **Git**: Version control

**Setup Commands**:
```bash
# Backend
cd backend/
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver

# Frontend
cd frontend/
npm install
npm run dev
```

---

### **4.2 Database Management**

**Strategies**:
- **Migrations**: Django manages schema changes
- **Fixtures**: Seed data for development
- **Backups**: Automated daily PostgreSQL dumps
- **Restore**: Script to restore from backup

**Key Commands**:
```bash
# Create migration
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create backup
pg_dump -U postgres avicast > backup.sql

# Restore backup
psql -U postgres avicast < backup.sql
```

---

### **4.3 Security Best Practices**

**Implementation**:
- ✅ **CORS Configuration**: Restrict API access to frontend domain
- ✅ **JWT Token Expiration**: 24-hour token lifetime
- ✅ **Password Hashing**: Django's PBKDF2 algorithm
- ✅ **HTTPS**: SSL certificates for production
- ✅ **SQL Injection Prevention**: Django ORM protects queries
- ✅ **XSS Protection**: Vue's built-in escaping
- ✅ **Rate Limiting**: API request throttling

---

## 5. Recommended Resources

### **5.1 Django Backend Development**

1. **Official Django Documentation**: https://docs.djangoproject.com/en/5.0/
2. **Django REST Framework Tutorial**: https://www.django-rest-framework.org/tutorial/
3. **Real Python - Django Series**: https://realpython.com/tutorials/django/
4. **Django for APIs Book** (William S. Vincent): Complete DRF guide

---

### **5.2 Vue.js Frontend Development**

1. **Vue.js Official Guide**: https://vuejs.org/guide/
2. **Pinia Documentation**: https://pinia.vuejs.org/
3. **Vue Mastery Courses**: https://www.vuemastery.com/
4. **Vue Router Guide**: https://router.vuejs.org/guide/

---

### **5.3 PostgreSQL Database**

1. **PostgreSQL Official Documentation**: https://www.postgresql.org/docs/
2. **PostGIS Spatial Database**: https://postgis.net/documentation/
3. **Django Database Best Practices**: https://docs.djangoproject.com/en/5.0/topics/db/
4. **PostgreSQL Performance Tips**: https://wiki.postgresql.org/wiki/Performance_Optimization

---

## Conclusion

The **Django + Vue.js + PostgreSQL** MVP transforms AVICAST from traditional chaotic methods into a **modern, efficient biodiversity CRM**. This 16-week implementation roadmap delivers:

✅ **Phase 1**: Core authentication and user management (4 weeks)  
✅ **Phase 2**: Species and site management modules (4 weeks)  
✅ **Phase 3**: AI image processing workflow (4 weeks)  
✅ **Phase 4**: Analytics and reporting (4 weeks)

**Key Success Factors**:
- **API-first development** enables parallel frontend/backend work
- **Component-based architecture** speeds up UI development
- **PostgreSQL** provides reliable, scalable data storage
- **Modern tech stack** attracts developers and ensures long-term maintainability

This MVP replaces spreadsheets with **structured databases**, eliminates paper records with **digital workflows**, and provides **real-time analytics** for research and conservation decision-making.










