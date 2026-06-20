from pathlib import Path
from PIL import Image, ImageDraw
import csv

# create image dir
img_dir = Path('images/test')
img_dir.mkdir(parents=True, exist_ok=True)

# create a simple image with a circle (simulate a dent)
img = Image.new('RGB', (400, 300), color='white')
d = ImageDraw.Draw(img)
d.ellipse((150, 100, 250, 200), fill='black')
img_path = img_dir / 'img1.jpg'
img.save(img_path)

# create claims.csv
claims = [
    {
        'user_id': 'user_1',
        'claim_id': 'claim_1',
        'conversation': 'There is a dent on the front bumper after the accident.',
        'image_paths': str(img_path)
    }
]
with open('claims.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['user_id','claim_id','conversation','image_paths'])
    writer.writeheader()
    for row in claims:
        writer.writerow(row)

print('Created claims.csv and image at', img_path)
