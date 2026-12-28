"""Build the application icon from the same artwork as the tray."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from brand import icon

if __name__ == "__main__":
    image = icon(256)
    image.save(root / "assets/g10s.ico", sizes=[(s,s) for s in (16,24,32,48,64,128,256)])
    image.save(root / "assets/g10s.png")
