"""Cartoonify NASA Blue Marble for TinyWorld: edge-preserving smoothing -> limited palette (k-means in Lab) -> clean-up -> bolder colours."""
import cv2, numpy as np, sys
src, out, K = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 28
img = cv2.imread(src)                                     # 4096x2048 BGR
sm = img.copy()
for _ in range(3): sm = cv2.bilateralFilter(sm, 9, 34, 6)  # flatten texture, keep coastlines / region edges sharp
lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
rng = np.random.default_rng(1); sample = lab[rng.choice(len(lab), 400_000, replace=False)]
_, _, centers = cv2.kmeans(sample, K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
lbl = np.empty(len(lab), np.int32)
for i in range(0, len(lab), 1_000_000):                   # nearest palette colour, in chunks
    d = ((lab[i:i+1_000_000, None, :] - centers[None]) ** 2).sum(-1); lbl[i:i+1_000_000] = d.argmin(1)
q = centers[lbl].reshape(img.shape).astype(np.uint8)
q = cv2.cvtColor(q, cv2.COLOR_LAB2BGR)
q = cv2.medianBlur(q, 3)                                  # remove speckles -> clean flat patches
q = cv2.bilateralFilter(q, 7, 20, 5)                      # soften patch borders a touch (no stair-steps up close)
hsv = cv2.cvtColor(q, cv2.COLOR_BGR2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.4 + 8, 0, 255)      # bolder colours
hsv[..., 2] = np.clip(hsv[..., 2] * 1.12 + 10, 0, 255)    # a little brighter (satellite imagery is dark)
q = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
cv2.imwrite(out, q, [cv2.IMWRITE_JPEG_QUALITY, 90])
print('palette', K, 'saved', out)
