# Simple Python Code Examples
# Created for demonstration purposes

# Example 1: Basic Calculator
def calculator():
    """A simple calculator function"""
    print("=== Simple Calculator ===")
    
    try:
        num1 = float(input("Enter first number: "))
        operation = input("Enter operation (+, -, *, /): ")
        num2 = float(input("Enter second number: "))
        
        if operation == '+':
            result = num1 + num2
        elif operation == '-':
            result = num1 - num2
        elif operation == '*':
            result = num1 * num2
        elif operation == '/':
            if num2 != 0:
                result = num1 / num2
            else:
                return "Error: Division by zero!"
        else:
            return "Error: Invalid operation!"
        
        return f"Result: {num1} {operation} {num2} = {result}"
    
    except ValueError:
        return "Error: Please enter valid numbers!"

# Example 2: Number Guessing Game
import random

def number_guessing_game():
    """A fun number guessing game"""
    print("\n=== Number Guessing Game ===")
    
    secret_number = random.randint(1, 100)
    attempts = 0
    max_attempts = 7
    
    print("I'm thinking of a number between 1 and 100!")
    print(f"You have {max_attempts} attempts to guess it.")
    
    while attempts < max_attempts:
        try:
            guess = int(input(f"\nAttempt {attempts + 1}: Enter your guess: "))
            attempts += 1
            
            if guess == secret_number:
                print(f"🎉 Congratulations! You guessed it in {attempts} attempts!")
                return
            elif guess < secret_number:
                print("Too low! Try a higher number.")
            else:
                print("Too high! Try a lower number.")
                
        except ValueError:
            print("Please enter a valid number!")
            continue
    
    print(f"\n😞 Game Over! The number was {secret_number}")

# Example 3: To-Do List Manager
class TodoList:
    """A simple to-do list manager"""
    
    def __init__(self):
        self.tasks = []
    
    def add_task(self, task):
        """Add a new task"""
        self.tasks.append({"task": task, "completed": False})
        print(f"✅ Added: '{task}'")
    
    def complete_task(self, task_number):
        """Mark a task as completed"""
        if 1 <= task_number <= len(self.tasks):
            self.tasks[task_number - 1]["completed"] = True
            task_name = self.tasks[task_number - 1]["task"]
            print(f"🎯 Completed: '{task_name}'")
        else:
            print("❌ Invalid task number!")
    
    def show_tasks(self):
        """Display all tasks"""
        if not self.tasks:
            print("📝 No tasks in your list!")
            return
        
        print("\n📋 Your To-Do List:")
        print("-" * 40)
        for i, task in enumerate(self.tasks, 1):
            status = "✓" if task["completed"] else "○"
            print(f"{i}. [{status}] {task['task']}")
    
    def remove_task(self, task_number):
        """Remove a task from the list"""
        if 1 <= task_number <= len(self.tasks):
            removed_task = self.tasks.pop(task_number - 1)
            print(f"🗑️ Removed: '{removed_task['task']}'")
        else:
            print("❌ Invalid task number!")

# Example 4: Simple Text Analyzer
def analyze_text(text):
    """Analyze text and return statistics"""
    print(f"\n=== Text Analysis ===")
    print(f"Original text: '{text}'")
    print("-" * 50)
    
    # Basic statistics
    word_count = len(text.split())
    char_count = len(text)
    char_count_no_spaces = len(text.replace(" ", ""))
    sentence_count = text.count('.') + text.count('!') + text.count('?')
    
    # Word frequency
    words = text.lower().split()
    word_freq = {}
    for word in words:
        # Remove punctuation
        clean_word = ''.join(char for char in word if char.isalnum())
        if clean_word:
            word_freq[clean_word] = word_freq.get(clean_word, 0) + 1
    
    # Results
    print(f"📊 Word count: {word_count}")
    print(f"📊 Character count: {char_count}")
    print(f"📊 Character count (no spaces): {char_count_no_spaces}")
    print(f"📊 Sentence count: {sentence_count}")
    
    if word_freq:
        most_common_word = max(word_freq, key=word_freq.get)
        print(f"📊 Most common word: '{most_common_word}' ({word_freq[most_common_word]} times)")

# Example 5: Temperature Converter
def temperature_converter():
    """Convert between Celsius, Fahrenheit, and Kelvin"""
    print("\n=== Temperature Converter ===")
    print("1. Celsius to Fahrenheit")
    print("2. Fahrenheit to Celsius")
    print("3. Celsius to Kelvin")
    print("4. Kelvin to Celsius")
    
    try:
        choice = int(input("Choose conversion (1-4): "))
        temp = float(input("Enter temperature: "))
        
        if choice == 1:
            result = (temp * 9/5) + 32
            print(f"{temp}°C = {result:.2f}°F")
        elif choice == 2:
            result = (temp - 32) * 5/9
            print(f"{temp}°F = {result:.2f}°C")
        elif choice == 3:
            result = temp + 273.15
            print(f"{temp}°C = {result:.2f}K")
        elif choice == 4:
            result = temp - 273.15
            print(f"{temp}K = {result:.2f}°C")
        else:
            print("Invalid choice!")
            
    except ValueError:
        print("Please enter valid numbers!")

# Main function to run examples
def main():
    """Main function to demonstrate all examples"""
    print("🐍 Welcome to Simple Python Examples!")
    print("=" * 50)
    
    while True:
        print("\nChoose an example to run:")
        print("1. Calculator")
        print("2. Number Guessing Game")
        print("3. To-Do List Manager")
        print("4. Text Analyzer")
        print("5. Temperature Converter")
        print("6. Exit")
        
        try:
            choice = int(input("\nEnter your choice (1-6): "))
            
            if choice == 1:
                print(calculator())
            elif choice == 2:
                number_guessing_game()
            elif choice == 3:
                todo = TodoList()
                while True:
                    print("\nTo-Do List Options:")
                    print("1. Add task")
                    print("2. Show tasks")
                    print("3. Complete task")
                    print("4. Remove task")
                    print("5. Back to main menu")
                    
                    todo_choice = int(input("Choose option: "))
                    if todo_choice == 1:
                        task = input("Enter task: ")
                        todo.add_task(task)
                    elif todo_choice == 2:
                        todo.show_tasks()
                    elif todo_choice == 3:
                        todo.show_tasks()
                        task_num = int(input("Enter task number to complete: "))
                        todo.complete_task(task_num)
                    elif todo_choice == 4:
                        todo.show_tasks()
                        task_num = int(input("Enter task number to remove: "))
                        todo.remove_task(task_num)
                    elif todo_choice == 5:
                        break
            elif choice == 4:
                text = input("Enter text to analyze: ")
                analyze_text(text)
            elif choice == 5:
                temperature_converter()
            elif choice == 6:
                print("👋 Thanks for using Python examples! Goodbye!")
                break
            else:
                print("❌ Invalid choice! Please enter 1-6.")
                
        except ValueError:
            print("❌ Please enter a valid number!")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break

# Run the main function if script is executed directly
if __name__ == "__main__":
    main()