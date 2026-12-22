
from getpass import getpass
from backend.database import create_admin

print("=== PotholeSense Admin Account Setup ===")

name = input("Enter admin name: ").strip()
email = input("Enter admin email: ").strip().lower()
phone = input("Enter admin phone: ").strip()
password = getpass("Create admin password: ")
confirm = getpass("Confirm password: ")

if not all([name, email, phone, password]):
    print("Error: All fields are required.")
elif len(password) < 8:
    print("Error: Password must contain at least 8 characters.")
elif password != confirm:
    print("Error: Passwords do not match.")
else:
    if create_admin(name, email, phone, password):
        print("\nAdmin account created successfully!")
        print("Email:", email)
        print("Role: Admin")
    else:
        print("\nThis email already exists. Try another email.")
