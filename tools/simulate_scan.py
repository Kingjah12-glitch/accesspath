import cv2
import numpy as np
from pdf2image import convert_from_path
from pathlib import Path


def degrade_image(image, noise_level=0.1, blur_kernel=3):
    """Simulates a low-quality phone photo: grayscale + noise + blur.
    Deliberately does NOT threshold — real photos are not binary."""
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    row, col = gray.shape
    sigma = (noise_level * 255) ** 0.5
    rng = np.random.default_rng(42)  # fixed seed = reproducible benchmark
    gauss = rng.normal(0, sigma, (row, col))
    noisy = np.clip(gray + gauss, 0, 255).astype(np.uint8)
    return cv2.GaussianBlur(noisy, (blur_kernel, blur_kernel), 0)


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parents[1] / "data"
    for name in ["statement_0_layoutA", "statement_1_layoutB"]:
        pdf_file = base_dir / f"{name}.pdf"
        output_img = base_dir / f"{name}_noisy_gray.png"
        if not pdf_file.exists():
            print(f"Missing {pdf_file}, skipping.")
            continue
        print(f"Degrading {pdf_file.name} ...")
        images = convert_from_path(pdf_file, dpi=150)
        if images:
            cv2.imwrite(str(output_img), degrade_image(images[0]))
            print(f"  saved {output_img.name}")