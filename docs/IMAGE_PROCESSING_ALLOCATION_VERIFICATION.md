# Image Processing Allocation Verification Guide

## How to Verify if Allocation Worked

### 1. **Visual Indicators**

#### On the Allocation Page:
- **Success Alert**: After successful allocation, you'll see a green success alert at the top: "✅ Successfully allocated..."
- **Result Disappears**: The allocated result should **disappear** from the allocation list (it filters out results with `upload_status='ENGAGED'`)
- **URL Parameter**: After allocation, the URL includes `?allocated=1` which shows a success message

#### On the Result Card:
- **Status Badge**: If a result shows an "Allocated" badge (blue with checkmark), it has been allocated
- **Review Decision**: Results show "APPROVED" or "OVERRIDDEN" badges (green)

### 2. **Check Database/System**

#### Verify in Census Records:
1. Go to **Site Management** → Select the site you allocated to
2. Navigate to the **Year** and **Month** you selected
3. Open the **Census** record for the observation date
4. Check the **Bird Counts** table - you should see the species and counts from the allocated image

#### Verify Processing Result Status:
- **Upload Status**: Should be `ENGAGED` (not `REFLECTED` or `ORGANIZED`)
- **Allocated To**: Should show the site and census record
- **Allocated At**: Should show timestamp of allocation

### 3. **Check Terminal/Debug Logs**

When allocation happens, you should see debug messages like:
```
DEBUG: Allocation POST request received
DEBUG: Allocation params - result_id: ..., site_id: ..., year: ..., month: ..., date: ...
DEBUG: Found existing CensusMonth - Site: ..., Year: ..., Month: ...
DEBUG: Processing multi-species allocation for Census ID: ...
DEBUG: Created CensusObservation - Species: ... (FK: ...), Count: ...
DEBUG: Census ID ... - Final totals: Birds: ..., Species: ...
✅ Successfully allocated '...' (...) to census record at ... - ... ...
```

### 4. **Common Issues & Solutions**

#### Issue: "Result doesn't disappear after allocation"
**Solution**: 
- Refresh the page (F5 or Ctrl+R)
- The result should disappear because it's filtered by `upload_status__in=['REFLECTED', 'ORGANIZED']`
- If it still shows, check if `upload_status` was actually changed to `ENGAGED`

#### Issue: "No success message appears"
**Solution**:
- Check browser console for JavaScript errors
- Check terminal for error messages
- Verify form submission completed (check network tab in browser dev tools)

#### Issue: "Species not found" error
**Solution**:
- Ensure the detected species exists in **Species Management**
- The species name must match (case-insensitive) or be a recognized variant
- Check terminal logs for the exact species name that failed

#### Issue: "Month does not exist" error
**Solution**:
- The selected month/year combination must exist for the selected site
- Create the month first in **Site Management** → Select Site → Select Year → Add Month

#### Issue: "Form submission doesn't work"
**Solution**:
- Check browser console for JavaScript errors
- Verify all required fields are filled (Site, Year, Month, Observation Date)
- Check CSRF token is present (should be automatic)
- Check terminal for POST request received message

### 5. **Manual Verification Steps**

1. **Check Image Upload Status**:
   ```python
   # In Django shell: python manage.py shell
   from apps.image_processing.models import ImageUpload
   upload = ImageUpload.objects.get(title="YOUR_IMAGE_TITLE")
   print(f"Status: {upload.upload_status}")  # Should be 'ENGAGED'
   ```

2. **Check Processing Result**:
   ```python
   from apps.image_processing.models import ProcessingResult
   result = ProcessingResult.objects.get(image_upload__title="YOUR_IMAGE_TITLE")
   print(f"Allocated to site: {result.allocated_to_site}")
   print(f"Allocated to census: {result.allocated_to_census}")
   print(f"Allocated at: {result.allocated_at}")
   ```

3. **Check Census Observations**:
   ```python
   from apps.locations.models import CensusObservation
   census = result.allocated_to_census
   observations = CensusObservation.objects.filter(census=census)
   for obs in observations:
       print(f"{obs.species_name}: {obs.count} birds")
   ```

### 6. **Allocation Flow**

1. **User selects result(s)** → Checkbox selection
2. **Clicks "Allocate Selected"** → Opens allocation form
3. **Fills form** → Site, Year, Month, Observation Date
4. **Submits form** → POST request to `/image-processing/allocate/`
5. **Backend processes**:
   - Validates all fields
   - Checks if month exists
   - Gets/creates census record
   - Processes species from `all_detections`
   - Creates/updates `CensusObservation` records
   - Updates `upload_status` to `ENGAGED`
   - Updates census totals (via signals)
6. **Success** → Redirects with `?allocated=1` and success message
7. **Result disappears** → Filtered out (status is now `ENGAGED`)

### 7. **Debugging Checklist**

- [ ] Check terminal for "DEBUG: Allocation POST request received"
- [ ] Verify all POST parameters are present (result_id, site_id, year, month, observation_date)
- [ ] Check for error messages in terminal
- [ ] Verify species exists in database
- [ ] Verify month/year exists for selected site
- [ ] Check browser console for JavaScript errors
- [ ] Verify CSRF token is present
- [ ] Check network tab for successful POST request (200 status)
- [ ] Verify `upload_status` changed to `ENGAGED` after allocation
- [ ] Check census record for new observations

### 8. **What Happens After Allocation**

1. **CensusObservation Created**: One record per species with count
2. **Census Totals Updated**: `total_birds` and `total_species` recalculated automatically
3. **Month Totals Updated**: Cascades up to month summary
4. **Year Totals Updated**: Cascades up to year summary
5. **Upload Status Changed**: From `REFLECTED`/`ORGANIZED` to `ENGAGED`
6. **Result Hidden**: No longer appears in allocation list
7. **Activity Logged**: User activity record created

---

**Note**: If allocation still doesn't work after checking all these steps, check the terminal output for detailed error messages and share them for further debugging.
