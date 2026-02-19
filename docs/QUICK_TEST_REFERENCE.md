# AVICAST Quick Test Reference

**Quick checklist for testing all system functionality**

---

## 🚀 **Quick Start Testing**

### **1. Authentication (5 min)**
```
✓ Login: http://127.0.0.1:8000/login/
  - SUPERADMIN (010101/avicast123) → /admin-system/
  - ADMIN/FIELD_WORKER → /fauna/
✓ Logout works
✓ Invalid credentials show error
```

### **2. Species Management (10 min)**
```
✓ View list: /fauna/
✓ Search by name/scientific name
✓ Filter by family
✓ Create species (ADMIN only): /fauna/species/add/
✓ Edit species (ADMIN only)
✓ View detail page
✓ Archive/restore species
```

### **3. Site & Census (15 min)**
```
✓ View sites: /locations/
✓ Create site: /locations/sites/add/
✓ Create year → month → census
✓ Add observations to census
✓ Verify totals calculate automatically
✓ View family totals: /locations/sites/<id>/family-totals/
```

### **4. Data Import/Export (10 min)**
```
✓ Download template: /locations/data/template/
✓ Import Excel: /locations/data/import/
✓ Verify preview works
✓ Confirm import
✓ Export data: /locations/data/export/
✓ View totals: /locations/data/totals/
```

### **5. Image Processing (15 min)**
```
✓ Upload image: /image-processing/upload/
✓ Process with AI: /image-processing/process/
✓ View results
✓ Review (ADMIN only): /image-processing/review/
  - Approve/Reject/Override
✓ Allocate to census: /image-processing/allocate/
✓ Verify observation created
```

### **6. Analytics (10 min)**
```
✓ Dashboard: /analytics/
✓ Annual trends: /analytics/annual-trends/
  ⚠️ CHECK: Species count includes both species FK and species_name
✓ Population trends: /analytics/population-trends/
✓ Generate report: /analytics/reports/generate/
✓ Site analytics: /analytics/sites/
```

### **7. Weather (5 min)**
```
✓ Dashboard: /weather/
✓ Fetch weather: /weather/forecast/
✓ View alerts: /weather/alerts/
✓ Filter by status/severity
```

### **8. Admin System (10 min) - SUPERADMIN only**
```
✓ Dashboard: /admin-system/
✓ User management: /admin-system/users/
✓ Role permissions: /admin-system/roles/
✓ Permission override: /admin-system/users/<id>/permissions/
✓ System logs: /system-logs/activity/
```

### **9. Permissions (10 min)**
```
✓ FIELD_WORKER cannot access /admin-system/ (403)
✓ FIELD_WORKER can view species (read-only)
✓ FIELD_WORKER cannot modify species
✓ FIELD_WORKER can process images
✓ FIELD_WORKER cannot review AI results (ADMIN only)
✓ Permission override works
✓ Reset to defaults works
```

### **10. Error Handling (15 min)**
```
✓ Invalid input validation (empty fields, wrong format)
✓ Negative numbers rejected
✓ Invalid file types rejected
✓ 403 errors for unauthorized access
✓ 404 errors for missing resources
✓ Duplicate data rejected
✓ SQL injection attempts blocked
✓ XSS attempts escaped
✓ CSRF protection works
✓ Error messages are user-friendly
```

---

## 🎯 **Critical Tests**

### **Must Test These:**
1. ✅ **Species count in analytics** - Verify includes both `species` FK and `species_name`
2. ✅ **Permission enforcement** - Verify 403 errors for unauthorized access
3. ✅ **Totals calculation** - Verify automatic updates when observations added/removed
4. ✅ **Image processing workflow** - Complete pipeline: Upload → Process → Review → Allocate
5. ✅ **Data import** - Verify Excel import creates correct census records
6. ✅ **Error handling** - Verify all error cases handled gracefully
7. ✅ **Security** - Verify SQL injection and XSS protection
8. ✅ **Validation** - Verify all form validations work correctly

---

## 📝 **Test Data Setup**

**Minimum required:**
- 3 sites
- 2 years (2024, 2025)
- 10-15 species
- 50+ observations
- 5-10 images
- 3 users (one per role)

---

## 🐛 **Common Issues to Verify**

1. **Species Count Bug** - Fixed in analytics, verify it works
2. **Permission Override** - Verify None values work correctly
3. **Image Status** - Verify status transitions correctly
4. **Static Files** - Verify CSS/JS load (run `collectstatic` if needed)

---

## 🧪 **Automated Test Script**

Run automated tests:
```bash
python scripts/testing/comprehensive_system_test.py
```

---

## 📊 **Test Results Template**

```
Date: ___________
Tester: ___________

✅ Authentication: PASS / FAIL
✅ Species Management: PASS / FAIL
✅ Site & Census: PASS / FAIL
✅ Import/Export: PASS / FAIL
✅ Image Processing: PASS / FAIL
✅ Analytics: PASS / FAIL
✅ Weather: PASS / FAIL
✅ Admin System: PASS / FAIL
✅ Permissions: PASS / FAIL
✅ Error Handling: PASS / FAIL

Issues Found:
1. 
2. 
```

---

**For detailed test steps, see: `docs/COMPREHENSIVE_SYSTEM_TEST_PLAN.md`**

