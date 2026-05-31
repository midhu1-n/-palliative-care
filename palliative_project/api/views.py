from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.forms.models import model_to_dict
from django.core.files.storage import default_storage
import datetime
from django.db import models
from django.db.models import Count
from django.db.models import Count
from .models import Patient, Visit, MaterialAllocation, Inventory, VisitRequest, MaterialRequest, VisitImage, AppSettings, Doctor
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.models import User
import json
from django.shortcuts import get_object_or_404
from deep_translator import GoogleTranslator
from django.utils import timezone

@csrf_exempt
def translate_text(request):
    """
    POST: Translate Malayalam text to English
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            text = data.get('text', '')
            if not text:
                return JsonResponse({"translated": ""})
            
            translated = GoogleTranslator(source='ml', target='en').translate(text)
            return JsonResponse({"translated": translated})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def visit_detail(request, pk):
    """
    GET: Get visit details
    PUT: Update visit (e.g., complete it)
    """
    visit = get_object_or_404(Visit, pk=pk)

    if request.method == 'GET':
        data = model_to_dict(visit)
        data['id'] = visit.id
        # Add patient name for display
        data['patient_name'] = visit.patient.full_name
        return JsonResponse(data)

    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            # Block completing/updating visits for expired patients
            if visit.patient.is_expired:
                return JsonResponse({"error": "Cannot update visit: this patient is marked as expired."}, status=403)
            for field, value in data.items():
                if hasattr(visit, field):
                    setattr(visit, field, value)
            # Safety: if marking as completed and no visit_date was sent, use today's local date
            if data.get('is_completed') and not data.get('visit_date'):
                import datetime
                visit.visit_date = datetime.date.today()
            visit.save()
            return JsonResponse({"message": "Visit updated successfully!"})
        except Exception as e:
            with open('error_debug.txt', 'a') as f:
                f.write(f"ERROR: {str(e)}\n")
            print(f"ERROR visit_detail: {e}")
            return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def patient_list(request):
    """
    GET: List all patients
    POST: Create a new patient
    """
    if request.method == 'GET':
        patients_qs = Patient.objects.prefetch_related('allocations', 'assigned_doctor').all()
        patients_data = []
        for p in patients_qs:
            # Get active (not returned) material names
            active_allocs = [a.material_name for a in p.allocations.all() if not a.return_date]
            p_dict = model_to_dict(p)
            p_dict['allocations'] = active_allocs
            
            # Add doctor details
            if p.assigned_doctor:
                p_dict['assigned_doctor_name'] = p.assigned_doctor.name
                p_dict['assigned_doctor_id'] = p.assigned_doctor.id
            else:
                p_dict['assigned_doctor_name'] = None
                p_dict['assigned_doctor_id'] = None
            
            patients_data.append(p_dict)
            
        return JsonResponse(patients_data, safe=False)

    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            try:
                age = int(data.get('age'))
            except (ValueError, TypeError):
                return JsonResponse({"error": "Invalid Age"}, status=400)

            # Map 'condition' from form (Stable/Moderate/Severe) to 'current_status' if it matches
            # 1. Determine Status (Stable/Moderate/Severe)
            # Default to Stable if not provided or invalid
            status_input = data.get('current_status')
            valid_statuses = ['Stable', 'Moderate', 'Severe']
            current_status = status_input if status_input in valid_statuses else 'Stable'

            # 2. Determine Condition (Bedridden/Not Bedridden)
            # Default to Not Bedridden
            condition_input = data.get('condition')
            valid_conditions = ['Bedridden', 'Not Bedridden']
            condition = condition_input if condition_input in valid_conditions else 'Not Bedridden'

            # Fallback for legacy behavior (if 'condition' contained status)
            if not status_input and condition_input in valid_statuses:
                current_status = condition_input

            # --- Create Django User account if nurse provided a password ---
            user_account = None
            password = data.get('password', '').strip()
            guardian_phone = data.get('guardian_phone', '').strip()
            registered_by_nurse = data.get('registered_by_nurse', False)

            if registered_by_nurse and password and guardian_phone:
                if User.objects.filter(username=guardian_phone).exists():
                    return JsonResponse({"error": f"A user account with phone {guardian_phone} already exists."}, status=400)
                user_account = User.objects.create_user(
                    username=guardian_phone,
                    password=password
                )
                user_account.is_active = True  # Directly active — nurse registered
                user_account.save()

            patient = Patient.objects.create(
                user=user_account,
                full_name=data.get('full_name'),
                gender=data.get('gender'),
                dob=data.get('dob'),
                age=age,
                address=data.get('address'),
                condition=condition,
                current_status=current_status,
                disease=data.get('disease'),
                guardian_name=data.get('guardian_name'),
                # guardian_phone_alt is the actual guardian contact; guardian_phone is the patient's login mobile
                guardian_phone=data.get('guardian_phone_alt') or guardian_phone or data.get('guardian_phone', ''),
                phone=guardian_phone or data.get('guardian_phone', ''),
                relative_name=data.get('relative_name', ''),
                approval_status='Approved'
            )
            return JsonResponse({"message": "Patient registered successfully!", "id": patient.id}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def patient_detail(request, pk):
    """
    GET: Retrieve single patient
    PUT: Update patient details
    """
    patient = get_object_or_404(Patient, pk=pk)
    
    if request.method == 'GET':
        data = model_to_dict(patient)
        
        # Include doctor details if assigned
        if patient.assigned_doctor:
            data['assigned_doctor_name'] = patient.assigned_doctor.name
            data['assigned_doctor_id'] = patient.assigned_doctor.id
        else:
            data['assigned_doctor_name'] = None
            data['assigned_doctor_id'] = None

        # Manually formatting datetime for JSON
        if patient.ai_summary_generated_at:
            data['ai_summary_generated_at'] = patient.ai_summary_generated_at.strftime("%Y-%m-%d %H:%M:%S")
            
        if patient.doctor_suggestions_updated_at:
            data['doctor_suggestions_updated_at'] = patient.doctor_suggestions_updated_at.strftime("%Y-%m-%d %H:%M:%S")
            
        if patient.doctor_suggested_date:
            data['doctor_suggested_date'] = str(patient.doctor_suggested_date)
        else:
            data['doctor_suggested_date'] = None
            
        return JsonResponse(data)
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            # Safely handle latitude and longitude
            if 'latitude' in data:
                try:
                    patient.latitude = float(data['latitude']) if data['latitude'] else None
                except ValueError:
                    pass # Ignore invalid lat
            if 'longitude' in data:
                try:
                    patient.longitude = float(data['longitude']) if data['longitude'] else None
                except ValueError:
                    pass # Ignore invalid lng
                    
            for field, value in data.items():
                if field not in ['latitude', 'longitude'] and hasattr(patient, field):
                    setattr(patient, field, value)
            patient.save()
            return JsonResponse({"message": "Patient updated successfully!"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def visit_list(request, patient_id=None):
    """
    GET: List visits (if patient_id provided, filter by it. If not, list ALL visits)
    POST: Add a new visit
    """
    # Helper to serialize visits with patient names
    def serialize_visits(queryset):
        results = []
        for v in queryset:
            d = model_to_dict(v)
            d['id'] = v.id  # Explicitly add ID
            d['patient_name'] = v.patient.full_name
            d['patient_is_expired'] = v.patient.is_expired  # Expose expired status
            d['scheduled_date'] = str(v.scheduled_date) if v.scheduled_date else None
            d['visit_date'] = str(v.visit_date) if v.visit_date else None
            d['is_completed'] = v.is_completed
            # Explicitly add vitals
            d['bp'] = v.bp
            d['sugar'] = v.sugar
            d['pulse'] = v.pulse
            results.append(d)
        return results

    if request.method == 'GET':
        if patient_id:
            queryset = Visit.objects.filter(patient_id=patient_id)
        else:
            queryset = Visit.objects.all().select_related('patient')

        # Custom Sorting in Python:
        # 1. Scheduled (is_completed=False) -> Sort by scheduled_date (Ascending - Soonest first)
        # 2. Completed (is_completed=True) -> Sort by visit_date (Descending - Recent first)
        
        all_visits = list(queryset)
        
        scheduled = [v for v in all_visits if not v.is_completed]
        completed = [v for v in all_visits if v.is_completed]
        
        # Sort Scheduled: Ascending date (Handle None dates safely)
        scheduled.sort(key=lambda x: x.scheduled_date or x.visit_date or datetime.date(2099, 12, 31))
        
        # Sort Completed: Descending date
        completed.sort(key=lambda x: x.visit_date or x.scheduled_date or datetime.date(1900, 1, 1), reverse=True)
        
        final_list = scheduled + completed
        
        return JsonResponse(serialize_visits(final_list), safe=False)
        
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            # Support creating visit without patient_id in URL if it's in body
            pid = patient_id if patient_id else data.get('patient_id')

            # Block scheduling visits for expired patients
            try:
                patient = Patient.objects.get(pk=pid)
                if patient.is_expired:
                    return JsonResponse({"error": "Cannot schedule a visit: this patient is marked as expired."}, status=403)
            except Patient.DoesNotExist:
                return JsonResponse({"error": "Patient not found."}, status=404)

            visit = Visit.objects.create(
                patient_id=pid,
                scheduled_date=data.get('scheduled_date'),
                visit_date=data.get('visit_date'), # Allow setting actual date
                # Optional fields for direct completion
                service_performed=data.get('service_performed'),
                condition_assessment=data.get('condition_assessment'),
                is_completed=data.get('is_completed', False), # Accept completion status
                # Vitals
                bp=data.get('bp'),
                sugar=data.get('sugar'),
                pulse=data.get('pulse')
            )
            print(f"DEBUG POST visit_list: Created Visit {visit.id}, Completed={visit.is_completed}, BP={visit.bp}") # Debug
            return JsonResponse({"message": "Visit scheduled successfully!", "id": visit.id}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def allocation_list(request, patient_id):
    """
    GET: List material allocations for a patient
    POST: Allocate new material
    """
    if request.method == 'GET':
        allocs = MaterialAllocation.objects.filter(patient_id=patient_id).order_by('-allocation_date')
        results = []
        for a in allocs:
            results.append({
                'id': a.id,
                'material_name': a.material_name,
                'allocation_date': str(a.allocation_date) if a.allocation_date else None,
                'is_returnable': a.is_returnable,
                'return_date': str(a.return_date) if a.return_date else None,
                'inventory_item_id': a.inventory_item_id
            })
        print(f"DEBUG: Returning {len(results)} allocations for patient {patient_id}")
        return JsonResponse(results, safe=False)
        
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Extract Inventory ID from material_name string "Name (Category)" or passed explicitly?
            # It's better to pass it explicitly from frontend, but we can try to extract or expect it in body.
            # Plan says: "Update to accept inventory_id"
            
            inventory_id = data.get('inventory_item_id') # Expecting this field
            print(f"Debug Allocation: inventory_id received = {inventory_id}")
            
            allocation = MaterialAllocation.objects.create(
                patient_id=patient_id,
                material_name=data.get('material_name'),
                inventory_item_id=inventory_id,
                allocation_date=data.get('allocation_date'),
                is_returnable=data.get('is_returnable', False),
                return_date=data.get('return_date'),
                is_damaged=data.get('is_damaged', False),
                quantity=int(data.get('quantity', 1))
            )
            return JsonResponse({"message": "Material allocated successfully!"}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def get_analytics(request):
    """
    GET: Retrieve aggregated analytics data
    """
    if request.method == 'GET':
        total_patients = Patient.objects.count()
        
        # Status Counts
        active = Patient.objects.filter(current_status__in=['Active', 'Stable'], is_expired=False).count()
        moderate = Patient.objects.filter(current_status='Moderate', is_expired=False).count()
        severe = Patient.objects.filter(current_status='Severe', is_expired=False).count()
        expired = Patient.objects.filter(is_expired=True).count()
        
        # Disease Distribution
        diseases = Patient.objects.values('disease').annotate(count=models.Count('disease'))
        disease_data = {d['disease']: d['count'] for d in diseases}
        
        # Age Groups
        age_groups = {
            '0-18': Patient.objects.filter(age__lte=18).count(),
            '19-40': Patient.objects.filter(age__gt=18, age__lte=40).count(),
            '41-60': Patient.objects.filter(age__gt=40, age__lte=60).count(),
            '60+': Patient.objects.filter(age__gt=60).count()
        }
        
        data = {
            'total': total_patients,
            'status': {
                'active': active,
                'moderate': moderate,
                'severe': severe,
                'expired': expired
            },
            'disease_distribution': disease_data,
            'age_groups': age_groups
        }
        
        return JsonResponse(data)
    
@csrf_exempt
def inventory_list(request):
    """
    GET: List all inventory items
    POST: Add new item
    """
    if request.method == 'GET':
        items = list(Inventory.objects.values())
        return JsonResponse(items, safe=False)
    
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            item = Inventory.objects.create(
                item_name=data.get('item_name'),
                category=data.get('category'),
                count=int(data.get('count', 0)),
                description=data.get('description', '')
            )
            return JsonResponse({"message": "Item added successfully!", "id": item.id}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def inventory_detail(request, pk):
    """
    PUT: Update inventory item (e.g. stock count)
    GET: Get detailed info
    """
    item = get_object_or_404(Inventory, pk=pk)
    
    if request.method == 'GET':
        return JsonResponse(model_to_dict(item))
    
    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            
            # Special case: Restocking (adding to existing count)
            if 'add_stock' in data:
                try:
                    val = int(data['add_stock'])
                    if val > 0:
                        item.count += val
                        item.save()
                        return JsonResponse({"message": f"Restocked successfully. New total: {item.count}"})
                except ValueError:
                    return JsonResponse({"error": "Invalid stock value"}, status=400)

            for field, value in data.items():
                if hasattr(item, field):
                    setattr(item, field, value)
            item.save()
            return JsonResponse({"message": "Inventory updated successfully!"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def allocation_detail(request, pk):
    """
    PUT: Update allocation (e.g., mark as returned)
    """
    allocation = get_object_or_404(MaterialAllocation, pk=pk)

    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            
            # Check for return action
            if 'return_date' in data and data['return_date']:
                # ONLY increment stock if it wasn't already returned (Idempotency Check)
                if not allocation.return_date:
                    allocation.return_date = data['return_date']
                    allocation.is_damaged = data.get('is_damaged', False)
                    
                    # Logic: If returnable and not damaged -> Restock
                    print(f"Processing Return: ID={allocation.id}, Returnable={allocation.is_returnable}, Damaged={allocation.is_damaged}")
                    
                    if allocation.is_returnable and not allocation.is_damaged:
                         if allocation.inventory_item:
                             allocation.inventory_item.count += 1
                             allocation.inventory_item.save()
                             print(f"Stock incremented for {allocation.inventory_item.item_name}. New Count: {allocation.inventory_item.count}")
                         else:
                             print("Warning: No inventory item linked to this allocation!")
                else:
                    print(f"Skipping stock update: Allocation {allocation.id} already returned on {allocation.return_date}")
                    # Allow updating the date if needed, but don't touch stock
                    allocation.return_date = data['return_date']
            
            allocation.save()
            return JsonResponse({"message": "Allocation updated successfully!"})
        except Exception as e:
            print(f"Error in allocation_detail: {e}")
            return JsonResponse({"error": str(e)}, status=400)
    
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def inventory_history(request, pk):
    """
    GET: Get full history and stats for an inventory item
    """
    item = get_object_or_404(Inventory, pk=pk)
    
    if request.method == 'GET':
        # 1. Direct Link (New Data)
        allocations = MaterialAllocation.objects.filter(inventory_item=item)
        
        # 2. String Match (Legacy Data fallback)
        # Search for name in "Item Name (Category)" format or just "Item Name"
        legacy_allocs = MaterialAllocation.objects.filter(
            inventory_item__isnull=True, 
            material_name__icontains=item.item_name
        )
        
        # Merge QuerySets
        all_allocs = (allocations | legacy_allocs).distinct().order_by('-allocation_date')
        
        history = []
        stats = {
            "total_allocated": all_allocs.count(),
            "returned_good": 0,
            "returned_damaged": 0,
            "with_patient": 0
        }
        
        for alloc in all_allocs:
            history.append({
                "patient_name": alloc.patient.full_name,
                "allocation_date": str(alloc.allocation_date) if alloc.allocation_date else None,
                "return_date": str(alloc.return_date) if alloc.return_date else None,
                "is_damaged": alloc.is_damaged,
                "is_returnable": alloc.is_returnable
            })
            
            if alloc.return_date:
                if alloc.is_damaged:
                    stats["returned_damaged"] += 1
                else:
                    stats["returned_good"] += 1
            else:
                 # Only count as "with patient" if it IS returnable and NOT returned
                 if alloc.is_returnable:
                     stats["with_patient"] += 1

        return JsonResponse({
            "item": model_to_dict(item),
            "stats": stats,
            "history": history
        })
        
    return JsonResponse({"error": "Method not allowed"}, status=405)

# --- Export Functionality ---
import openpyxl
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from django.http import HttpResponse

@csrf_exempt
def export_patients(request):
    """
    GET: Export patients to Excel/PDF with filters
    """
    if request.method == 'GET':
        # 1. Base Query
        queryset = Patient.objects.all()

        # 2. Apply Filters (Same logic as frontend, but in Python)
        search = request.GET.get('search', '').lower()
        if search:
            queryset = queryset.filter(full_name__icontains=search) | queryset.filter(id__icontains=search)

        status = request.GET.get('status', '')
        if status:
            if status == 'Alive':
                queryset = queryset.filter(is_expired=False)
            elif status == 'Dead':
                queryset = queryset.filter(is_expired=True)
            elif status == 'Stable':
                # Active or Stable
                queryset = queryset.filter(current_status__in=['Active', 'Stable'], is_expired=False)
            elif status == 'Bedridden':
                queryset = queryset.filter(condition='Bedridden', is_expired=False)
            elif status == 'Not Bedridden':
                queryset = queryset.filter(condition='Not Bedridden', is_expired=False)
            else:
                # Moderate / Severe
                queryset = queryset.filter(current_status=status, is_expired=False)
        
        # Age Range
        try:
            min_age = int(request.GET.get('min_age', 0))
            max_age = int(request.GET.get('max_age', 150))
            queryset = queryset.filter(age__gte=min_age, age__lte=max_age)
        except:
            pass # Ignore invalid age input

        # Disease & Material (Basic string match if provided)
        disease = request.GET.get('disease', '')
        if disease:
            queryset = queryset.filter(disease=disease)
        
        # Note: Material filtering in backend would require complex join on Allocation
        # For simplicity, if material is passed, we might skip implementation or do a subquery
        # Here we will implement basic material check if needed:
        material = request.GET.get('material', '')
        if material:
             queryset = queryset.filter(allocations__material_name=material).distinct()

        # 3. sorting (Expired at bottom, then ID desc)
        # Using sorted() for complex sort logic similar to JS
        patients = list(queryset)
        patients.sort(key=lambda p: (p.is_expired, -p.id))

        export_format = request.GET.get('format', 'excel')

        if export_format == 'excel':
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="patients_export.xlsx"'
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Patients"

            # Headers
            headers = ['ID', 'Name', 'Age', 'Gender', 'Condition', 'Status', 'Disease', 'Allocated Items']
            ws.append(headers)

            for p in patients:
                # Get materials string
                mats = ", ".join([a.material_name for a in p.allocations.all()])
                
                # Normalize Status (Active -> Stable)
                raw_status = p.current_status
                if raw_status == 'Active':
                    raw_status = 'Stable'
                
                status_display = "Expired" if p.is_expired else raw_status
                
                ws.append([
                    p.id, p.full_name, p.age, p.gender, 
                    p.condition, status_display, p.disease, mats
                ])
            
            wb.save(response)
            return response

        elif export_format == 'pdf':
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="patients_export.pdf"'
            
            p = canvas.Canvas(response, pagesize=letter)
            width, height = letter
            y = height - 50

            p.setFont("Helvetica-Bold", 16)
            p.drawString(50, y, "Patient Registry Export")
            y -= 30
            
            p.setFont("Helvetica-Bold", 10)
            headers = ["ID", "Name", "Age", "Disease", "Condition", "Status"]
            x_positions = [40, 80, 200, 240, 380, 480]
            
            for i, h in enumerate(headers):
                p.drawString(x_positions[i], y, h)
            
            y -= 20
            p.setFont("Helvetica", 10)

            for pat in patients:
                if y < 50:
                    p.showPage()
                    y = height - 50
                
                # Normalize Status
                raw_status = pat.current_status
                if raw_status == 'Active':
                    raw_status = 'Stable'
                
                status_display = "Expired" if pat.is_expired else raw_status
                
                # Truncate long names/diseases for PDF
                name = pat.full_name[:20] + "..." if len(pat.full_name) > 20 else pat.full_name
                disease = pat.disease[:20] + "..." if len(pat.disease) > 20 else pat.disease

                row_data = [str(pat.id), name, str(pat.age), disease, pat.condition, status_display]
                
                for i, d in enumerate(row_data):
                    p.drawString(x_positions[i], y, d)
                
                y -= 20
            
            p.showPage()
            p.save()
            return response
                


    return JsonResponse({"error": "Invalid request"}, status=400)

@csrf_exempt
def export_visits(request):
    """
    GET: Export visits (filtered) to Excel/PDF
    """
    if request.method == 'GET':
        # 1. Base Query - Get ALL visits (completed and scheduled)
        visits = Visit.objects.select_related('patient').all().order_by('-visit_date')
        
        # 2. Filtering (Match Frontend Logic: effective_date = scheduled_date || visit_date)
        date_filter = request.GET.get('date')
        month_filter = request.GET.get('month')
        
        filtered_visits = []
        for v in visits:
            # Determine effective date (string format YYYY-MM-DD)
            eff_date = v.scheduled_date or v.visit_date
            if not eff_date:
                continue
            
            eff_date_str = str(eff_date)
            
            # Apply Filter
            if date_filter:
                if eff_date_str != date_filter:
                    continue
            elif month_filter:
                if not eff_date_str.startswith(month_filter):
                    continue
            
            filtered_visits.append(v)
            
        # 3. Sort (Date desc)
        filtered_visits.sort(key=lambda x: (x.scheduled_date or x.visit_date), reverse=True)
        
        export_format = request.GET.get('format', 'excel')
        
        if export_format == 'excel':
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = 'attachment; filename="visits_export.xlsx"'
            
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Visits"
            
            headers = ['Date', 'Patient Name', 'Service', 'Condition', 'Status', 'Time Spent']
            ws.append(headers)
            
            for v in filtered_visits:
                status = "Completed" if v.is_completed else "Scheduled"
                eff_date = v.scheduled_date or v.visit_date
                
                # Normalize Active -> Stable
                cond = v.condition_assessment
                if cond == 'Active': cond = 'Stable'
                
                ws.append([
                    eff_date, v.patient.full_name, v.service_performed,
                    cond, status, v.time_spent
                ])
            
            wb.save(response)
            return response
            
        elif export_format == 'pdf':
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="visits_export.pdf"'
            
            p = canvas.Canvas(response, pagesize=letter)
            width, height = letter
            y = height - 50
            
            p.setFont("Helvetica-Bold", 16)
            p.drawString(50, y, "Visits Report")
            y -= 30
            
            p.setFont("Helvetica-Bold", 10)
            # Table Headers
            p.drawString(50, y, "Date")
            p.drawString(130, y, "Patient")
            p.drawString(250, y, "Service")
            p.drawString(400, y, "Status")
            p.drawString(500, y, "Condition")
            
            y -= 20
            p.setFont("Helvetica", 10)
            
            for v in filtered_visits:
                if y < 50:
                    p.showPage()
                    y = height - 50
                
                status = "Completed" if v.is_completed else "Scheduled"
                eff_date = str(v.scheduled_date or v.visit_date)
                
                 # Normalize Active -> Stable
                cond = v.condition_assessment or '-'
                if cond == 'Active': cond = 'Stable'
                
                patient_name = v.patient.full_name[:20]
                service = (v.service_performed or '-')[:25]
                
                p.drawString(50, y, eff_date)
                p.drawString(130, y, patient_name)
                p.drawString(250, y, service)
                p.drawString(400, y, status)
                p.drawString(500, y, cond)
                y -= 15
                
            p.showPage()
            p.save()
            return response

    return JsonResponse({"error": "Method not allowed"}, status=405)

from .ai_utils import correct_medical_text_with_ai, analyze_patient_condition, summarize_image_with_ai, analyze_patient_images_and_medications
import base64

@csrf_exempt
def predict_condition(request):
    """
    POST: Predict patient condition based on inputs and history
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            patient_id = data.get('patient_id')
            
            if not patient_id:
                return JsonResponse({"error": "Patient ID required"}, status=400)
                
            # 1. Fetch Patient Profile
            patient = Patient.objects.get(pk=patient_id)
            profile = {
                "age": patient.age,
                "disease": patient.disease,
                "condition": patient.condition
            }
            
            # 2. Fetch History (Last 3 visits)
            last_visits = Visit.objects.filter(patient_id=patient_id, is_completed=True).order_by('-visit_date')[:3]
            history_str = ""
            for v in last_visits:
                history_str += f"- Date: {v.visit_date}, Status: {v.condition_assessment}, Note: {v.notes_english}\n"
            
            if not history_str:
                history_str = "No previous history available."

            # 3. Current Data
            current = {
                "symptoms": data.get('symptoms', ''),
                "notes": data.get('notes', ''),
                "service": data.get('service', '')
            }

            # 4. Analyze
            result = analyze_patient_condition(current, history_str, profile)
            return JsonResponse(result)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

from .models import AppSettings

@csrf_exempt
def settings_view(request):
    """
    GET: Fetch current settings (masked keys)
    POST: Update settings (keys and provider)
    """
    settings = AppSettings.load()

    if request.method == 'GET':
        return JsonResponse({
            "openai_key": mask_key(settings.openai_api_key),
            "gemini_key": mask_key(settings.gemini_api_key),
            "ai_provider": settings.ai_provider,
            "ollama_api_url": settings.ollama_api_url,
            "ollama_model": settings.ollama_model
        })

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Only update keys if provided and not masked placeholder
            new_openai = data.get('openai_key')
            if new_openai and not new_openai.startswith('sk-proj-********'):
                settings.openai_api_key = new_openai

            new_gemini = data.get('gemini_key')
            if new_gemini and not new_gemini.startswith('AIzaSy********'):
                settings.gemini_api_key = new_gemini

            if 'ai_provider' in data:
                settings.ai_provider = data['ai_provider']
                
            if 'ollama_api_url' in data:
                settings.ollama_api_url = data['ollama_api_url']
                
            if 'ollama_model' in data:
                settings.ollama_model = data['ollama_model']
            
            settings.save()
            return JsonResponse({"message": "Settings updated successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
            
    return JsonResponse({"error": "Method not allowed"}, status=405)

def mask_key(key):
    if not key or len(key) < 10: return ""
    return key[:8] + "********" + key[-4:]

@csrf_exempt
def correct_medical_text(request):
    """
    POST: Correct medical text (Malayalam -> English -> AI Correct -> Malayalam)
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            # 1. Input: Expecting Malayalam (or mixed)
            text_ml = data.get('text', '')
            if not text_ml:
                return JsonResponse({"corrected": ""})

            # 2. Translate ML -> EN (Using Google Translator, NOT AI)
            try:
                text_en = GoogleTranslator(source='auto', target='en').translate(text_ml)
            except Exception as e:
                print(f"Translation Error (ML->EN): {e}")
                text_en = text_ml # Fallback

            # 3. AI Correction on English Text (Using OpenAI)
            corrected_en = correct_medical_text_with_ai(text_en)

            # 4. Translate EN -> ML (Using Google Translator, NOT AI)
            try:
                corrected_ml = GoogleTranslator(source='en', target='ml').translate(corrected_en)
            except Exception as e:
                print(f"Translation Error (EN->ML): {e}")
                corrected_ml = corrected_en # Fallback

            return JsonResponse({
                "corrected": corrected_ml, 
                "english_corrected": corrected_en,
                "original_english": text_en
            })
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

# --- Patient Auth & Requests ---

@csrf_exempt
def patient_signup(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            phone = data.get('phone')
            password = data.get('password')
            full_name = data.get('full_name')
            
            if Patient.objects.filter(phone=phone).exists():
                return JsonResponse({"error": "Phone number already registered"}, status=400)
                
            # Create User (Inactive until approved)
            user = User.objects.create_user(username=phone, password=password)
            user.is_active = False # Require approval
            user.save()
            
            # Create Patient
            patient = Patient.objects.create(
                user=user,
                phone=phone,
                full_name=full_name,
                dob=data.get('dob'),
                age=data.get('age'),
                gender=data.get('gender'),
                address=data.get('address'),
                condition=data.get('condition'),
                disease=data.get('disease'),
                guardian_name=data.get('guardian_name'),
                guardian_phone=data.get('guardian_phone'),
                approval_status='Pending'
            )
            
            return JsonResponse({"message": "Registration successful. Please wait for Head Nurse approval."}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def patient_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            phone = data.get('phone')
            password = data.get('password')
            
            user = authenticate(username=phone, password=password)
            
            if user is not None:
                if not user.is_active:
                    # Check if rejected or just pending
                    try:
                        p = user.patient_profile
                        if p.approval_status == 'Rejected':
                             return JsonResponse({"error": "Registration Rejected by Head Nurse"}, status=403)
                    except: pass
                    return JsonResponse({"error": "Account pending approval"}, status=403)
                
                auth_login(request, user)
                return JsonResponse({"message": "Login successful", "patient_id": user.patient_profile.id})
            else:
                return JsonResponse({"error": "Invalid credentials"}, status=401)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def get_patient_dashboard(request):
    # For now, we trust the patient_id passed or use session (if we implemented session auth fully)
    # Ideally should use request.user.patient_profile
    # We'll allow passing patient_id for simplicity with the current token-less approach (or session based)
    
    patient_id = request.GET.get('patient_id')
    if not patient_id:
         return JsonResponse({"error": "Patient ID required"}, status=400)
         
    try:
        patient = Patient.objects.get(pk=patient_id)
        
        # 1. Confirmed Visits
        visits = Visit.objects.filter(patient=patient)
        visits_data = []
        for v in visits:
            d = model_to_dict(v)
            d['status'] = 'Completed' if v.is_completed else 'Upcoming'
            # Ensure dates are strings
            d['visit_date'] = str(v.visit_date or v.scheduled_date or '')
            d['scheduled_date'] = str(v.scheduled_date or '')
            visits_data.append(d)

        # 2. Requested Visits (Pending & Rejected)
        requests = VisitRequest.objects.filter(patient=patient, is_approved=False)
        for r in requests:
            status = 'Rejected' if r.is_rejected else 'Requested'
            visits_data.append({
                'id': f"req_{r.id}", # distinct ID format
                'visit_date': str(r.requested_date), # Map to visit_date for sorting
                'scheduled_date': str(r.requested_date),
                'service_performed': r.reason, # Map reason to service
                'status': status,
                'is_completed': False,
                'condition_assessment': 'Pending Approval' if not r.is_rejected else 'Request Rejected'
            })
            
        # 3. Sort by date (descending)
        # Handle cases where date might be empty string safely
        def parse_date(d_str):
            try:
                return datetime.datetime.strptime(d_str, "%Y-%m-%d").date()
            except:
                return datetime.date.min

        visits_data.sort(key=lambda x: parse_date(x['visit_date']) if x.get('visit_date') else datetime.date.min, reverse=True)
        
        # Allocations
        allocs = MaterialAllocation.objects.filter(patient=patient).order_by('-allocation_date')
        allocs_data = [model_to_dict(a) for a in allocs]
        
        return JsonResponse({
            "patient": model_to_dict(patient, exclude=['user']),
            "visits": visits_data,
            "allocations": allocs_data
        })
    except Patient.DoesNotExist:
        return JsonResponse({"error": "Patient not found"}, status=404)

from .ai_utils import correct_medical_text_with_ai, analyze_patient_condition, summarize_image_with_ai
import base64

@csrf_exempt
def upload_visit_image(request, visit_id):
    if request.method == 'POST':
        try:
            visit = Visit.objects.get(pk=visit_id)
            image_file = request.FILES.get('image')
            image_type = request.POST.get('image_type', 'Other')

            if not image_file:
                return JsonResponse({"error": "No image file provided"}, status=400)

            # 1. Save Image
            visit_image = VisitImage.objects.create(
                visit=visit,
                image=image_file,
                image_type=image_type,
                nurse_summary=request.POST.get('nurse_summary', '')
            )
            
            # 2. Trigger AI Summarization
            try:
                # Read image as base64 for AI
                image_file.seek(0)
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                
                summary = summarize_image_with_ai(encoded_string, image_type)
                
                if isinstance(summary, str):
                    visit_image.summary = summary
                    visit_image.save()
                else:
                    print(f"AI Error: {summary}")

            except Exception as ai_e:
                print(f"AI Summarization Failed: {ai_e}")

            return JsonResponse({
                "message": "Image uploaded successfully",
                "id": visit_image.id,
                "summary": visit_image.summary,
                "nurse_summary": visit_image.nurse_summary
            })

        except Visit.DoesNotExist:
            return JsonResponse({"error": "Visit not found"}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def get_patient_images(request, patient_id):
    try:
        patient = Patient.objects.get(pk=patient_id)
        # Fetch all images linked to patient's visits
        # Fetch all images linked to COMPLETED patient visits
        images = VisitImage.objects.filter(visit__patient=patient, visit__is_completed=True).order_by('-uploaded_at')
        
        data = []
        for img in images:
            data.append({
                "id": img.id,
                "image_url": img.image.url,
                "type": img.image_type,
                "summary": img.summary,
                "nurse_summary": img.nurse_summary,
                "doctor_summary": img.doctor_summary,
                "date": img.uploaded_at.strftime("%Y-%m-%d"),
                "visit_id": img.visit.id
            })
            
        return JsonResponse(data, safe=False)
    except Patient.DoesNotExist:
        return JsonResponse({"error": "Patient not found"}, status=404)

@csrf_exempt
def create_visit_request(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            patient_id = data.get('patient_id')
            requested_date = data.get('requested_date') # YYYY-MM-DD
            reason = data.get('reason')
            
            patient = Patient.objects.get(id=patient_id)
            
            VisitRequest.objects.create(
                patient=patient,
                requested_date=requested_date,
                reason=reason
            )
            
            return JsonResponse({"message": "Request sent successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def create_material_request(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            req = MaterialRequest.objects.create(
                patient_id=data.get('patient_id'),
                material_name=data.get('material_name'),
                quantity=data.get('quantity', 1),
                reason=data.get('reason')
            )
            return JsonResponse({"message": "Material requested successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def head_nurse_requests(request):
    if request.method == 'GET':
        # 1. Pending Patients
        pending_patients = Patient.objects.filter(approval_status='Pending').values('id', 'full_name', 'phone', 'registration_date', 'condition')
        
        # 2. Visit Requests
        visit_reqs = VisitRequest.objects.filter(is_approved=False, is_rejected=False).values(
            'id', 'patient__full_name', 'requested_date', 'reason'
        )
        
        # 3. Material Requests
        mat_reqs = MaterialRequest.objects.filter(is_approved=False, is_rejected=False).values(
            'id', 'patient__id', 'patient__full_name', 'material_name', 'quantity', 'reason'
        )
        
        return JsonResponse({
            "pending_patients": list(pending_patients),
            "visit_requests": list(visit_reqs),
            "material_requests": list(mat_reqs)
        })
        
    elif request.method == 'POST':
        # Approve/Reject Logic
        try:
            data = json.loads(request.body)
            req_type = data.get('type') # 'patient', 'visit', 'material'
            req_id = data.get('id')
            action = data.get('action') # 'approve', 'reject'
            
            if req_type == 'patient':
                pat = Patient.objects.get(pk=req_id)
                if action == 'approve':
                    pat.approval_status = 'Approved'
                    if pat.user:
                        pat.user.is_active = True
                        pat.user.save()
                else:
                    pat.approval_status = 'Rejected'
                    # Optionally delete user or keep as rejected
                pat.save()
                
            elif req_type == 'visit':
                req = VisitRequest.objects.get(pk=req_id)
                if action == 'approve':
                    req.is_approved = True
                    # Create Scheduled Visit
                    Visit.objects.create(
                        patient=req.patient,
                        scheduled_date=req.requested_date,
                        visit_date=req.requested_date, # Set both for compatibility
                        service_performed=f"Requested: {req.reason}", 
                        condition_assessment="Stable", # Default, can be updated later
                        is_completed=False # Explicitly mark as upcoming
                    )
                else:
                    req.is_rejected = True
                req.save()
                
            elif req_type == 'material':
                req = MaterialRequest.objects.get(pk=req_id)
                if action == 'approve':
                    req.is_approved = True
                else:
                    req.is_rejected = True
                req.save()
                
            return JsonResponse({"message": "Action processed"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
            
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def patient_analysis(request, patient_id):
    """
    GET: specific endpoint to trigger comprehensive AI analysis for a patient
    """
    if request.method == 'GET':
        course = get_object_or_404(Patient, pk=patient_id)
        
        # 1. Profile
        profile = {
            "age": course.age,
            "disease": course.disease
        }
        
        # 2. Images (Last 5)
        # VisitImage is related to Visit, so we need to filter via visit__patient
        images = VisitImage.objects.filter(visit__patient=course).order_by('-uploaded_at')[:5]
        image_summary_text = ""
        for img in images:
            date_str = img.uploaded_at.strftime("%Y-%m-%d")
            # Correct field is 'summary' (AI summary) or 'nurse_summary'
            # We prioritize AI summary for this context, but maybe mention both?
            # Let's stick to AI summary as per plan.
            ai_summary_val = img.summary if img.summary else "No summary"
            image_summary_text += f"- {date_str} ({img.image_type}): {ai_summary_val}\n"
            
        # 3. Visits (Last 5)
        visits = Visit.objects.filter(patient=course).order_by('-visit_date')[:5]
        visit_history_text = ""
        for v in visits:
            date = v.visit_date or v.scheduled_date
            notes = v.service_performed
            visit_history_text += f"- {date}: {notes}. Condition: {v.condition_assessment}\n"
            
        # 4. Analyze
        # TODO: Add force refresh logic if needed later
        analysis = analyze_patient_images_and_medications(profile, image_summary_text, visit_history_text)
        
        # 5. Save to Cache
        if "error" not in analysis and "Error" not in analysis.get('general_summary', ''):
            course.ai_general_summary = analysis.get('general_summary')
            course.ai_trend_analysis = analysis.get('trend_analysis')
            course.ai_image_analysis = analysis.get('image_analysis')
            course.ai_medications = json.dumps(analysis.get('medications'))
            course.ai_summary_generated_at = timezone.now()
            course.save()
        
        return JsonResponse(analysis)
        
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def get_doctors(request):
    if request.method == 'GET':
        doctors = Doctor.objects.all()
        data = [{"id": d.id, "name": d.name, "contact_number": d.contact_number} for d in doctors]
        return JsonResponse(data, safe=False)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def assign_doctor(request, patient_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            doctor_id = data.get('doctor_id')
            patient = get_object_or_404(Patient, pk=patient_id)
            if doctor_id:
                doctor = get_object_or_404(Doctor, pk=doctor_id)
                patient.assigned_doctor = doctor
            else:
                patient.assigned_doctor = None # Unassign
            patient.save()
            return JsonResponse({"message": "Doctor assigned successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def doctor_assigned_patients(request, doctor_id):
    if request.method == 'GET':
        doctor = get_object_or_404(Doctor, pk=doctor_id)
        patients = doctor.patients.prefetch_related('allocations').all()
        data = []
        for p in patients:
            active_allocs = [a.material_name for a in p.allocations.all() if not a.return_date]
            p_dict = model_to_dict(p)
            p_dict['id'] = p.id
            p_dict['allocations'] = active_allocs
            data.append(p_dict)
        return JsonResponse(data, safe=False)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def update_image_summary(request, image_id):
    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            image = get_object_or_404(VisitImage, pk=image_id)
            if 'doctor_summary' in data:
                image.doctor_summary = data['doctor_summary']
                image.save()
                
                # Notify the head nurse
                image.visit.patient.has_doctor_update = True
                image.visit.patient.save()
                return JsonResponse({"message": "Summary updated successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def update_patient_medications(request, patient_id):
    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            patient = get_object_or_404(Patient, pk=patient_id)
            if 'doctor_suggestions' in data:
                patient.doctor_suggestions = data['doctor_suggestions']
                patient.has_doctor_update = True
                
                # Check for suggested date
                if 'doctor_suggested_date' in data:
                    suggested_date_str = data['doctor_suggested_date']
                    if suggested_date_str: # If it's not empty, try to set it
                        patient.doctor_suggested_date = suggested_date_str
                    else:
                        patient.doctor_suggested_date = None # If it is empty, set DB null

                from django.utils import timezone
                patient.doctor_suggestions_updated_at = timezone.now()
                patient.save()
                return JsonResponse({"message": "Medications updated successfully"})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def doctor_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get("username")
            password = data.get("password")
            user = authenticate(username=username, password=password)
            if user is not None:
                try:
                    doctor = user.doctor_profile
                    return JsonResponse({"message": "Login successful", "doctor_id": doctor.id, "name": doctor.name})
                except Doctor.DoesNotExist:
                    return JsonResponse({"error": "User does not have an assigned doctor profile"}, status=403)
            else:
                return JsonResponse({"error": "Invalid credentials"}, status=401)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def clear_doctor_notification(request, patient_id):
    if request.method == 'POST':
        patient = get_object_or_404(Patient, pk=patient_id)
        patient.has_doctor_update = False
        patient.save()
        return JsonResponse({"message": "Notification cleared"})
    return JsonResponse({"error": "Method not allowed"}, status=405)

@csrf_exempt
def batch_schedule_visits(request):
    """
    POST: Batch schedule visits for multiple patients on a specific date
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            date_str = data.get('date')
            patient_ids = data.get('patient_ids', [])
            
            if not date_str or not patient_ids:
                return JsonResponse({"error": "Date and patient IDs are required"}, status=400)
                
            for pid in patient_ids:
                patient = Patient.objects.get(id=pid)
                Visit.objects.create(
                    patient=patient,
                    scheduled_date=date_str,
                    service_performed="Routine Visit",
                    condition_assessment=patient.current_status,
                    is_completed=False
                )
                
            return JsonResponse({"message": f"{len(patient_ids)} visits scheduled correctly."})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Method not allowed"}, status=405)
