FROM nvidia/cuda:12.4.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Tokyo

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3.11-venv \
    python3.11-dev \
    python3-pip \
    git \
    curl \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.11 as default
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Upgrade pip
RUN pip install --upgrade pip

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements.txt ./

# Install PyTorch with CUDA 12.4
RUN pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# Install core dependencies
RUN pip install \
    transformers \
    peft \
    safetensors \
    sentencepiece \
    tiktoken \
    numpy \
    scipy \
    einops \
    x_transformers \
    soundfile \
    librosa \
    pydub \
    pypinyin \
    jieba \
    zhconv \
    zhon \
    onnxruntime-gpu \
    contractions \
    inflect \
    emoji \
    regex \
    pydantic \
    PyYAML \
    HyperPyYAML \
    tqdm \
    requests \
    huggingface-hub \
    pronouncing \
    setuptools

# Install WeTextProcessing (works on Linux)
RUN pip install WeTextProcessing

# Install Web UI dependencies
RUN pip install gradio fastapi uvicorn

# Copy application code
COPY . .

# Create ckpt directory for models
RUN mkdir -p ckpt

# Expose Gradio port
EXPOSE 7860

# Default command
CMD ["python", "-m", "tools.gradio_app"]
