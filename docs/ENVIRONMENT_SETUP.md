# GLM-TTS 環境構築ガイド（Windows + Docker）

このドキュメントでは、Windows環境でGLM-TTSをDocker経由で構築する手順、発生したエラーとその解決策、およびDockerを選択した背景について説明します。

## 目次

1. [概要](#概要)
2. [システム要件](#システム要件)
3. [なぜDockerが必要か](#なぜdockerが必要か)
4. [環境構築手順](#環境構築手順)
5. [モデルのダウンロード](#モデルのダウンロード)
6. [推論の実行](#推論の実行)
7. [Dockerファイルの構成](#dockerファイルの構成)
8. [トラブルシューティング](#トラブルシューティング)

---

## 概要

GLM-TTSは、大規模言語モデル（LLM）ベースの高品質テキスト音声合成（TTS）システムです。

**主な特徴:**
- **2段階アーキテクチャ**: LLM（Llama）で音声トークンを生成し、Flow Matchingでメルスペクトログラムを生成
- **ゼロショット音声クローニング**: 3-10秒のプロンプト音声から話者の声を再現
- **ストリーミング推論**: リアルタイム音声生成に対応
- **対応言語**: 中国語（メイン）、英語（混合テキスト対応）

---

## システム要件

### 最低要件

| 項目 | 要件 |
|------|------|
| OS | Windows 10/11 (64-bit) |
| CPU | 8コア以上推奨 |
| RAM | 16GB以上 |
| GPU | NVIDIA GPU (VRAM 8GB以上) |
| CUDA Driver | 525以上 |
| ストレージ | 25GB以上（Docker image + モデル） |

### 必須ソフトウェア

| ソフトウェア | 説明 |
|-------------|------|
| Docker Desktop | WSL2バックエンドを有効化 |
| NVIDIA Driver | 最新版を推奨 |
| Git | リポジトリのクローン用 |

### 検証環境

| 項目 | 仕様 |
|------|------|
| OS | Windows 11 Education (64-bit) |
| CPU | AMD Ryzen 9 5900X (12コア/24スレッド) |
| RAM | 64GB |
| GPU | NVIDIA GeForce RTX 4070 SUPER (16GB VRAM) |
| CUDA Driver | 581.57 (CUDA 13.0対応) |
| Docker | Docker Desktop 4.x with WSL2 backend |

---

## なぜDockerが必要か

### Windows環境での問題

GLM-TTSは**WeTextProcessing**ライブラリを使用してテキスト正規化を行います。このライブラリは内部で**pynini**を使用しており、pyniniは**OpenFst**に依存しています。

#### 発生したエラー

Windows環境でWeTextProcessingをインストールしようとすると、以下のエラーが発生します：

```
error: Unable to find a compatible Visual Studio installation
```

#### 試行した解決策

1. **Visual Studio Build Toolsのインストール**
   - Visual Studio 2022 Build Toolsをインストール
   - C++ Build Toolsを追加
   - vcvarsall.batの存在を確認

2. **結果**
   - pyniniのビルドシステムがVisual Studioを検出できない
   - OpenFstのビルドにはLinux環境が必要

#### 結論

WeTextProcessing/pyniniはLinux専用のビルドシステムを使用しており、**Windowsでのネイティブ実行は実質的に不可能**です。Docker環境を使用することで、Linux環境をエミュレートし、すべての依存関係を正しく動作させることができます。

---

## 環境構築手順

### Step 1: Docker Desktopのセットアップ

1. [Docker Desktop](https://www.docker.com/products/docker-desktop/)をダウンロード・インストール
2. WSL2バックエンドを有効化
3. Docker Desktopを起動し、正常に動作することを確認

### Step 2: GPU対応の確認

Docker環境でGPUが認識されることを確認します：

```bash
docker run --rm --gpus all nvidia/cuda:12.4.0-base-ubuntu22.04 nvidia-smi
```

GPUの情報が表示されれば成功です。

### Step 3: リポジトリのクローン

```bash
git clone https://github.com/ayutaz/GLM-TTS.git
cd GLM-TTS
```

### Step 4: モデルのダウンロード

Dockerビルド前にモデルをダウンロードしておきます（約10GB）：

```bash
# ディレクトリ作成
mkdir ckpt

# HuggingFace CLIでダウンロード
pip install huggingface-hub
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt
```

### Step 5: Dockerイメージのビルド

```bash
docker compose build
```

ビルドには10-15分程度かかります（ネットワーク速度による）。

### Step 6: 動作確認

**Web UI（Gradio）で確認:**

```bash
docker compose up glm-tts
```

ブラウザで http://localhost:7860 にアクセスします。

**CLI推論で確認:**

```bash
# 中国語サンプル
docker compose --profile cli run --rm glm-tts-cli

# 英語サンプル
docker compose --profile cli run --rm glm-tts-cli python glmtts_inference.py --data=example_en --exp_name=_test_en --use_cache
```

---

## モデルのダウンロード

### HuggingFaceからのダウンロード

```bash
# HuggingFace CLIを使用
pip install huggingface-hub
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt
```

### ダウンロードされるファイル

```
ckpt/
├── glm_tts/           # LLMモデル (~7GB)
│   ├── model-00001-of-00002.safetensors
│   ├── model-00002-of-00002.safetensors
│   ├── config.json
│   └── ...
├── speech_tokenizer/  # 音声トークナイザー
├── flow/              # Flow Matchingモデル
├── hift/              # HiFTボコーダー (24kHz)
├── vocos/             # Vocosボコーダー (32kHz)
├── frontend/          # フロントエンド（話者埋め込み等）
│   └── campplus.onnx
└── ...
```

**総サイズ**: 約10GB

### Unicode エラーの対処（Windows）

Windowsでhuggingface-cliを使用する際、日本語パスでUnicodeエラーが発生する場合があります：

```
UnicodeEncodeError: 'cp932' codec can't encode character
```

**解決策:**

```bash
set PYTHONIOENCODING=utf-8
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt
```

---

## 推論の実行

### Web UI（Gradio）

```bash
# 起動
docker compose up glm-tts

# 停止
docker compose down
```

ブラウザで http://localhost:7860 にアクセスします。

### CLI推論

```bash
# 中国語サンプル
docker compose --profile cli run --rm glm-tts-cli

# 英語サンプル
docker compose --profile cli run --rm glm-tts-cli python glmtts_inference.py --data=example_en --exp_name=_test_en --use_cache

# カスタムデータ
docker compose --profile cli run --rm glm-tts-cli python glmtts_inference.py --data=<data_name> --exp_name=<exp_name> --use_cache
```

### 入力データ形式

JSONLファイル（`examples/<data_name>.jsonl`）:

```json
{
  "uttid": "0",
  "prompt_text": "I wonder if you'd like to have a burger with me.",
  "prompt_speech": "examples/prompt/jiayan_en.wav",
  "syn_text": "Hello, how are you today?"
}
```

| フィールド | 説明 |
|-----------|------|
| `uttid` | 発話ID（出力ファイル名に使用） |
| `prompt_text` | プロンプト音声のテキスト |
| `prompt_speech` | プロンプト音声ファイルのパス（3-10秒推奨） |
| `syn_text` | 合成したいテキスト |

### 出力

出力ファイルは `outputs/pretrain<exp_name>/<data>/` に保存されます：

```
outputs/pretrain_test_en/example_en/
├── 0.wav
├── 1.wav
├── ...
├── 9.wav
└── text_compare.jsonl
```

---

## Dockerファイルの構成

### Dockerfile

```dockerfile
FROM nvidia/cuda:12.4.0-devel-ubuntu22.04

# 非インタラクティブモード設定
ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Asia/Tokyo

# システム依存関係
RUN apt-get update && apt-get install -y \
    python3.11 python3.11-venv python3.11-dev python3-pip \
    git curl ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Python 3.11をデフォルトに設定
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# pip upgrade
RUN pip install --upgrade pip

WORKDIR /app
COPY requirements.txt ./

# PyTorch (CUDA 12.4)
RUN pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# コア依存関係
RUN pip install \
    transformers peft safetensors sentencepiece tiktoken \
    numpy scipy einops x_transformers soundfile librosa pydub \
    pypinyin jieba zhconv zhon onnxruntime-gpu \
    contractions inflect emoji regex \
    pydantic PyYAML HyperPyYAML tqdm requests \
    huggingface-hub pronouncing setuptools

# テキスト正規化（Linux専用）
RUN pip install WeTextProcessing

# Web UI
RUN pip install gradio fastapi uvicorn

COPY . .
RUN mkdir -p ckpt

EXPOSE 7860
CMD ["python", "-m", "tools.gradio_app"]
```

### docker-compose.yml

```yaml
services:
  glm-tts:
    build:
      context: .
      dockerfile: Dockerfile
    image: glm-tts:latest
    container_name: glm-tts
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
    ports:
      - "7860:7860"
    volumes:
      - ./ckpt:/app/ckpt
      - ./examples:/app/examples
      - ./outputs:/app/outputs
    environment:
      - CUDA_VISIBLE_DEVICES=0
      - GRADIO_SERVER_NAME=0.0.0.0
      - GRADIO_SERVER_PORT=7860
    restart: unless-stopped

  glm-tts-cli:
    build:
      context: .
      dockerfile: Dockerfile
    image: glm-tts:latest
    container_name: glm-tts-cli
    profiles:
      - cli
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
    volumes:
      - ./ckpt:/app/ckpt
      - ./examples:/app/examples
      - ./outputs:/app/outputs
    environment:
      - CUDA_VISIBLE_DEVICES=0
    command: ["python", "glmtts_inference.py", "--data=example_zh", "--exp_name=_test", "--use_cache"]
```

---

## トラブルシューティング

### Docker関連

#### GPUが認識されない

```bash
# NVIDIA Container Toolkitの確認
docker run --rm --gpus all nvidia/cuda:12.4.0-base-ubuntu22.04 nvidia-smi
```

出力がない場合：
1. NVIDIA Driverを最新版に更新
2. Docker Desktopを再起動
3. WSL2を再起動: `wsl --shutdown`

#### ポート7860が使用中

docker-compose.yml の ports を変更：

```yaml
ports:
  - "7861:7860"
```

#### Dockerビルドが失敗する

```bash
# キャッシュを使わずに再ビルド
docker compose build --no-cache
```

### 推論関連

#### ONNX Runtime がCUDAを使用しない

コンテナ内でonnxruntimeがCPUにフォールバックする場合があります。話者埋め込み抽出はCPUでも高速なため、実用上の問題はありません。

#### メモリ不足 (CUDA OOM)

```bash
# 環境変数でGPUを制限
CUDA_VISIBLE_DEVICES=0 docker compose up glm-tts
```

#### テキスト正規化エラー

テキスト正規化は言語を自動検出します。英語テキストでは数字が自動的に単語に変換されます：
- "8 kilometers" → "eight kilometers"
- "Page 45" → "page forty five"

### モデルダウンロード関連

#### huggingface-cliでUnicodeエラー

```bash
set PYTHONIOENCODING=utf-8
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt
```

#### ダウンロードが途中で止まる

```bash
# 再開可能なダウンロード
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt --resume-download
```

---

## まとめ

GLM-TTSは高品質なTTSシステムですが、依存関係（特にWeTextProcessing/pynini）がLinux専用のため、**Windows環境ではDockerを使用することが必須**です。

Docker環境では：
- すべての依存関係が正しく動作
- GPU推論が可能
- 中国語・英語両方のテキストで音声合成が可能

本ドキュメントの手順に従えば、約15-20分で環境構築が完了し、高品質な音声合成を開始できます。
