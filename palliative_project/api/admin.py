from django.contrib import admin
from .models import Patient, Visit, Inventory, MaterialAllocation, AppSettings

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'age', 'gender', 'current_status', 'condition', 'is_expired')
    search_fields = ('full_name', 'disease')
    list_filter = ('current_status', 'condition', 'is_expired', 'gender')

@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'visit_date', 'scheduled_date', 'condition_assessment', 'is_completed')
    list_filter = ('is_completed', 'visit_date', 'condition_assessment')
    search_fields = ('patient__full_name', 'service_performed')

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('item_name', 'category', 'count')
    list_filter = ('category',)
    search_fields = ('item_name',)

@admin.register(MaterialAllocation)
class MaterialAllocationAdmin(admin.ModelAdmin):
    list_display = ('material_name', 'patient', 'allocation_date', 'is_returnable', 'return_date')
    list_filter = ('is_returnable', 'is_damaged')
    search_fields = ('material_name', 'patient__full_name')

@admin.register(AppSettings)
class AppSettingsAdmin(admin.ModelAdmin):
    list_display = ('ai_provider',)
