import uvicorn
import sys
import os
from pathlib import Path

# Thêm thư mục gốc của dự án vào PYTHONPATH
ROOT_DIR = Path(__file__).parent.parent
sys.path.append(str(ROOT_DIR))

if __name__ == "__main__":
    uvicorn.run("src.app:app", 
                host="0.0.0.0", 
                port=3000, 
                reload=True,
                reload_dirs=[str(ROOT_DIR)])