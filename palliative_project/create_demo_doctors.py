from django.contrib.auth.models import User
from api.models import Doctor

def create_demo_doctors():
    doctors_data = [
        {"username": "doctor_smith", "password": "password123", "name": "John Smith", "contact": "1234567890"},
        {"username": "doctor_jones", "password": "password123", "name": "Sarah Jones", "contact": "0987654321"}
    ]
    
    for d in doctors_data:
        user, created = User.objects.get_or_create(username=d["username"])
        if created:
            user.set_password(d["password"])
            user.save()
            print(f"Created user {d['username']}")
        
        doctor, d_created = Doctor.objects.get_or_create(user=user, name=d["name"], contact_number=d["contact"])
        if d_created:
            print(f"Created doctor profile for Dr. {d['name']}")

if __name__ == "__main__":
    create_demo_doctors()
