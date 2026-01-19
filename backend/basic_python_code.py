# Basic Python Code Examples
# Simple and easy to understand

# 1. Hello World
print("Hello, World!")
print("Welcome to Python programming!")

# 2. Variables and Data Types
name = "Sathish"
age = 25
height = 5.8
is_student = True

print(f"Name: {name}")
print(f"Age: {age}")
print(f"Height: {height} feet")
print(f"Is student: {is_student}")

# 3. Simple Math Operations
a = 10
b = 5

print(f"\nMath Operations:")
print(f"{a} + {b} = {a + b}")
print(f"{a} - {b} = {a - b}")
print(f"{a} * {b} = {a * b}")
print(f"{a} / {b} = {a / b}")

# 4. Lists and Loops
fruits = ["apple", "banana", "orange", "mango"]

print(f"\nFruits list: {fruits}")
print("Fruits one by one:")
for fruit in fruits:
    print(f"- {fruit}")

# 5. Simple Function
def greet_user(name):
    return f"Hello, {name}! Nice to meet you!"

# Using the function
user_name = "Admin"
greeting = greet_user(user_name)
print(f"\n{greeting}")

# 6. Conditional Statements
score = 85

if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
elif score >= 70:
    grade = "C"
else:
    grade = "F"

print(f"\nScore: {score}")
print(f"Grade: {grade}")

# 7. Dictionary (Key-Value pairs)
person = {
    "name": "Sathish",
    "age": 25,
    "city": "Chennai",
    "profession": "Developer"
}

print(f"\nPerson Information:")
for key, value in person.items():
    print(f"{key.capitalize()}: {value}")

# 8. Simple Input/Output Example
def simple_calculator():
    print("\n=== Simple Calculator ===")
    num1 = float(input("Enter first number: "))
    num2 = float(input("Enter second number: "))
    
    print(f"Addition: {num1 + num2}")
    print(f"Subtraction: {num1 - num2}")
    print(f"Multiplication: {num1 * num2}")
    if num2 != 0:
        print(f"Division: {num1 / num2}")
    else:
        print("Division: Cannot divide by zero!")

# Uncomment the line below to run the calculator
# simple_calculator()

# 9. Working with Strings
text = "Python Programming"
print(f"\nString Operations:")
print(f"Original: {text}")
print(f"Uppercase: {text.upper()}")
print(f"Lowercase: {text.lower()}")
print(f"Length: {len(text)}")
print(f"First word: {text.split()[0]}")

# 10. Simple Class Example
class Student:
    def __init__(self, name, grade):
        self.name = name
        self.grade = grade
    
    def display_info(self):
        return f"Student: {self.name}, Grade: {self.grade}"
    
    def is_passing(self):
        return self.grade >= 60

# Creating and using objects
student1 = Student("Alice", 85)
student2 = Student("Bob", 55)

print(f"\n{student1.display_info()}")
print(f"Passing: {student1.is_passing()}")

print(f"{student2.display_info()}")
print(f"Passing: {student2.is_passing()}")

print("\n🎉 Python code examples completed!")