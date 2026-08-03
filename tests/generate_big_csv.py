import csv
import random

FILE = "../data/big_users.csv"
ROWS = 10000000
names = ["John", "Vlad", "Diana", "Mike", "Anna", "Tom", "Kate"]
stacks = ["Java", "Python", "Rust", "Go"]

with open(FILE, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["name", "age", "stack", "salary", "city"])
    for _ in range(ROWS):
        w.writerow([
            random.choice(names),
            random.randint(18, 60),
            random.choice(stacks),
            random.randint(30000, 150000),
            random.choice(["MSK", "SPB", "NY"])
        ])