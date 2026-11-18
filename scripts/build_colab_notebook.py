import json
from pathlib import Path

server_code = Path("colab/server.py").read_text(encoding="utf-8")

nb = {
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# 🎬 StoryVerse Tamil – Free Google Colab GPU Backend (v2.2)\n",
                "\n",
                "This notebook turns a **free Google Colab T4 GPU (15GB VRAM)** into your own private AI Video Generation server.\n",
                "\n",
                "### ⚡ Features:\n",
                "1. **Lightricks LTX-Video** photorealistic model in `fp16` with VRAM tiling (<10GB VRAM).\n",
                "2. **Asynchronous Job Polling**: Prevents Cloudflare 100-second 524 timeouts.\n",
                "3. **Live Streaming Logs**: Model download, inference progress, and render times stream directly into the cell output.\n",
                "4. **Free HTTPS Cloudflare Tunnel**: Connects directly to local StoryVerse Tamil at **$0.00 cost**.\n",
                "\n",
                "---\n",
                "### 🚀 Step 1: Ensure you are on a T4 GPU\n",
                "Go to menu: **Runtime** -> **Change runtime type** -> select **T4 GPU** -> click **Save**."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "# Verify GPU allocation\n",
                "!nvidia-smi"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 📦 Step 2: Install Open-Source AI Video Stack\n",
                "Installs Diffusers, Transformers, PyTorch, FastAPI, and Cloudflare Tunnel."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "!pip install -q --upgrade pip\n",
                "!pip install -q diffusers transformers accelerate torch torchvision torchaudio sentencepiece\n",
                "!pip install -q fastapi uvicorn pycloudflared imageio-ffmpeg pydantic python-multipart"
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 📝 Step 3: Write Server Script (`server.py`)"
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "%%writefile server.py\n" + server_code
            ]
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "### 🧠 Step 4: Start the GPU Server & Cloudflare Tunnel\n",
                "Starts FastAPI with live console streaming, pre-warms the model in VRAM, and prints the public tunnel URL."
            ]
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "import os\n",
                "import sys\n",
                "import time\n",
                "import subprocess\n",
                "import threading\n",
                "from pycloudflared import try_cloudflare\n",
                "\n",
                "# Launch FastAPI server with unbuffered stdout/stderr streaming\n",
                "proc = subprocess.Popen(\n",
                "    [sys.executable, \"-u\", \"server.py\"],\n",
                "    stdout=subprocess.PIPE,\n",
                "    stderr=subprocess.STDOUT,\n",
                "    text=True,\n",
                "    bufsize=1\n",
                ")\n",
                "\n",
                "def stream_logs():\n",
                "    for line in iter(proc.stdout.readline, ''):\n",
                "        print(line, end='', flush=True)\n",
                "\n",
                "log_thread = threading.Thread(target=stream_logs, daemon=True)\n",
                "log_thread.start()\n",
                "\n",
                "# Wait for uvicorn to bind port 8000\n",
                "time.sleep(3)\n",
                "\n",
                "# Launch Cloudflare Tunnel (100% Free, No Login / Token Needed)\n",
                "tunnel_url = try_cloudflare(port=8000)\n",
                "public_url = tunnel_url.tunnel\n",
                "\n",
                "print(\"\\n\" + \"=\" * 75)\n",
                "print(\"🚀 STORYVERSE TAMIL FREE GPU BACKEND IS RUNNING!\")\n",
                "print(\"=\" * 75)\n",
                "print(f\"\\n👉 COPY THIS URL TO YOUR LOCAL .env FILE:\")\n",
                "print(f\"   COLAB_GPU_URL={public_url}\")\n",
                "print(f\"   VIDEO_PROVIDER=colab_gpu\")\n",
                "print(f\"   GENERATION_QUALITY_MODE=premium\")\n",
                "print(\"=\" * 75 + \"\\n\")\n",
                "\n",
                "# Keep cell active\n",
                "try:\n",
                "    proc.wait()\n",
                "except KeyboardInterrupt:\n",
                "    proc.terminate()\n"
            ]
        }
    ],
    "metadata": {
        "accelerator": "GPU",
        "colab": {
            "gpuType": "T4",
            "provenance": []
        },
        "language_info": {
            "name": "python"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 0
}

Path("colab/storyverse_gpu_backend.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("Successfully generated colab/storyverse_gpu_backend.ipynb with %%writefile pattern!")
