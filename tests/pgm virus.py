import os

def suspicious_activity():
    files = os.listdir(".")
    print("Scanning files...")
    print("File count:", len(files))

suspicious_activity()