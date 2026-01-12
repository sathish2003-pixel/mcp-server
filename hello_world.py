#!/usr/bin/env python3
"""
Simple Hello World Program in Python
Created using MCP Filesystem Server
"""

def main():
    """Main function that prints Hello World"""
    print("Hello, World!")
    print("This is a simple Python program created using MCP tools!")
    
    # Let's add some interactive features
    name = input("What's your name? ")
    print(f"Hello, {name}! Nice to meet you!")
    
    # Display some system information
    import datetime
    current_time = datetime.datetime.now()
    print(f"Current time: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Simple calculation
    print("\nLet's do a simple calculation:")
    print(f"2 + 2 = {2 + 2}")
    print(f"10 * 5 = {10 * 5}")
    
    print("\nThanks for running this Hello World program! 🎉")

if __name__ == "__main__":
    main()