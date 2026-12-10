import csv
import sys

csv_path = sys.argv[1] if len(sys.argv) > 1 else 'videos/urfd/urfall-cam0-falls.csv'
FPS = 30.0

first = {}
with open(csv_path) as f:
    for row in csv.reader(f):
        try:
            seq, frame, label = row[0], int(row[1]), int(row[2])
        except (ValueError, IndexError):
            continue  # skip a header row or blank lines
        if label >= 0 and seq not in first:
            first[seq] = frame / FPS  # seconds into the clip

with open('videos/urfd/reference_fall_times.csv', 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['sequence', 'reference_fall_sec'])
    for seq, t in first.items():
        w.writerow([seq, f'{t:.2f}'])

print(first)

