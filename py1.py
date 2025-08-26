try:
    result = 10 / 0  # This will raise a ZeroDivisionError
    print(result)  
except Exception as e:
    print("Error: Cannot divide by zero!",str({e}))
