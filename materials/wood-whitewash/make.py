"""Old white paint rubbed thin over wood grain, grain along v. uv run --with numpy --with pillow make.py"""
import numpy as np, pathlib
from PIL import Image
N, out, rng = 1024, pathlib.Path(__file__).parent, np.random.default_rng(9); f = np.fft.fftfreq(N) * N; X, Y = np.meshgrid(f, f)
def noise(ax, ay):                                         # ax, ay: how many waves across and along
    a = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(X / ax) ** 2 - (Y / ay) ** 2)).real; return a / a.std()
grain = noise(160, 5) * 0.6 + noise(60, 3) * 0.6 + noise(300, 14) * 0.4; blotch = noise(5, 4); worn = np.clip((grain * 0.6 + blotch * 0.45 + noise(14, 6) * 0.3 - 1.3) * 0.7, 0, 1) * 0.5
paint, wood = np.array([0.80, 0.755, 0.71]), np.array([0.33, 0.25, 0.19]); tone = 1 + grain * 0.035 + blotch * 0.03 + noise(200, 200) * 0.012
c = (paint * (1 - worn[..., None]) + wood * worn[..., None]) * tone[..., None]; Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(out / "color.jpg", quality=92)
h = grain * 0.5 - worn * 1.2; gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx * .5, gy * .5, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(out / "normal.jpg", quality=92)
