"""Simplify the NASA Deep Star Map (starmap.jpg) into sky-cartoon.jpg: still the real photo, just less colour detail.

The stars are left exactly as they are in the photo. Only the soft glow (Milky Way, Magellanic Clouds)
is simplified, the same way the Earth map was: smoothed with an edge-keeping filter and reduced to a
small palette of its own natural colours, so the dust lanes and bright clouds read as clean shapes
instead of fine grain.

Run:  python cartoonify_sky.py starmap.jpg sky-cartoon.jpg   (needs opencv-python, numpy)
"""
import sys
import numpy as np, cv2

src, dst = (sys.argv[1:3] + ['starmap.jpg', 'sky-cartoon.jpg'])[:2]
W, H = 4096, 2048
img = cv2.resize(cv2.imread(src), (W, H), interpolation=cv2.INTER_AREA)

# split: an opening wipes out the small star points, leaving the glow; stars = photo minus glow
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
glow = cv2.GaussianBlur(cv2.morphologyEx(img, cv2.MORPH_OPEN, k), (0, 0), 1.5)
stars = cv2.subtract(img, glow)

# simplify the glow: edge-keeping smoothing, then its own colours reduced to a small palette (in Lab, so steps look even)
g = glow.copy()
for _ in range(3): g = cv2.bilateralFilter(g, 9, 18, 6)
lab = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
sample = lab[np.random.default_rng(1).choice(len(lab), 200000, replace=False)]
_, _, cent = cv2.kmeans(sample, 20, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
d = np.zeros((len(lab), len(cent)), np.float32)
for i, c in enumerate(cent): d[:, i] = ((lab - c) ** 2).sum(1)
q = cent[d.argmin(1)].reshape(H, W, 3).astype(np.uint8)
q = cv2.medianBlur(cv2.cvtColor(q, cv2.COLOR_LAB2BGR), 5)
q = cv2.GaussianBlur(q, (0, 0), 2.0)                  # soften the step edges a touch so it still reads as a photo
# calmer colour: pull the glow a little toward grey so it's not muddy brown
hsv = cv2.cvtColor(q, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] *= 0.8
q = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)

out = cv2.add(q, stars)                               # the real stars back on top, untouched
cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, 92])
print(dst, out.shape)
