import cv2
import numpy as np
from pdf2image import convert_from_path
from pathlib import Path

def degrade_image(image, noise_level=0.1, blur_kernel=3):
    """Simulates a low-quality phone scan."""
    # 1. Convert to grayscale
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    
    # 2. Add Gaussian Noise
    row, col = gray.shape
    mean = 0
    var = noise_level * 255
    sigma = var**0.5
    gauss = np.random.normal(mean, sigma, (row, col))
    noisy = gray + gauss
    noisy = np.clip(noisy, 0, 255).astype(np.uint8)
    
    # 3. Apply slight Blur (simulating camera shake/focus issues)
    blurred = cv2.GaussianBlur(noisy, (blur_kernel, blur_kernel), 0)
    
    # 4. Simulate uneven lighting/shadows (simple thresholding)
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    return thresh

if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parents[1] / "data"
    pdf_file = base_dir / "statement_0_layoutA.pdf"
    output_img = base_dir / "statement_0_noisy.png"
    
    if pdf_file.exists():
        print(f"Converting {pdf_file.name} to a noisy scan...")
        images = convert_from_path(pdf_file, dpi=150) # Lower DPI to simulate bad scan
        if images:
            noisy_img = degrade_image(images[0])
            cv2.imwrite(str(output_img), noisy_img)
            print(f"Noisy scan saved to: {output_img}")
    else:
        print("PDF not found.")