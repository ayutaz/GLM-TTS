# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## プロジェクト概要

GLM-TTSは、大規模言語モデル（LLM）ベースの高品質テキスト音声合成（TTS）システムです。ゼロショット音声クローニングとストリーミング推論をサポートしています。

**対応言語:** 中国語（メイン）、英語（混合テキスト対応）
※日本語は非対応

**2段階アーキテクチャ:**
1. **LLM (Llama)**: テキスト → 音声トークン列を生成
2. **Flow Matching**: 音声トークン → メルスペクトログラム → ボコーダーで波形生成

## 環境構築（Windows + Docker）

WeTextProcessing等のLinux専用ライブラリが必要なため、**Docker環境が必須**です。

### 前提条件

- **Docker Desktop** (WSL2バックエンド有効)
- **NVIDIA GPU** + 最新ドライバー
- **Git**

### セットアップ手順

```bash
# 1. リポジトリのクローン
git clone https://github.com/ayutaz/GLM-TTS.git
cd GLM-TTS

# 2. モデルのダウンロード（約10GB）
mkdir ckpt
pip install huggingface-hub
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt

# 3. Dockerイメージをビルド（初回のみ、10-15分）
docker compose build

# 4. Web UI起動
docker compose up glm-tts
# ブラウザで http://localhost:7860 にアクセス

# 5. CLI推論（中国語）
docker compose --profile cli run --rm glm-tts-cli

# 6. CLI推論（英語）
docker compose --profile cli run --rm glm-tts-cli python glmtts_inference.py --data=example_en --exp_name=_test_en --use_cache
```

### よく使うコマンド

```bash
# Web UI起動
docker compose up glm-tts

# Web UI停止
docker compose down

# CLI推論（カスタムデータ）
docker compose --profile cli run --rm glm-tts-cli python glmtts_inference.py --data=<data_name> --exp_name=<exp_name> --use_cache

# コンテナ内でシェルを起動
docker compose run --rm glm-tts bash
```

## アーキテクチャ

### 推論パイプライン
```
テキスト入力
    ↓
[Frontend] テキスト正規化 + G2P変換
    ↓
[LLM] 音声トークン生成（RASサンプリング）
    ↓
[Flow] メルスペクトログラム生成
    ↓
[Vocoder] 波形出力（24kHz/32kHz）
```

### コアコンポーネント

| コンポーネント | ファイル | 役割 |
|--------------|---------|------|
| LLMバックエンド | `llm/glmtts.py` | Llama拡張、PRETRAIN/SFT/LORAモード |
| Flow Matching | `flow/flow.py`, `flow/dit.py` | DiTトランスフォーマー、ストリーミング推論 |
| Frontend | `cosyvoice/cli/frontend.py` | テキスト正規化、音声トークン抽出、話者埋め込み |
| ボコーダー | `utils/vocos_util.py`, `utils/hift_util.py` | HiFT(24kHz)、Vocos(32kHz) |

### 話者制御
- **ゼロショット**: 3-10秒のプロンプト音声から話者埋め込み（192次元）を抽出
- **話者埋め込みモデル**: `frontend/campplus.onnx`
- **プロンプトキャッシュ**: MAX_LLM_SEQ_INP_LEN=750トークン

### Phoneme-in制御
ハイブリッド「音素+テキスト」入力で発音を精密制御:
- `configs/G2P_replace_dict.jsonl`: 動的音素置換ルール
- `configs/custom_replace.jsonl`: カスタムテキスト置換

## データ形式

### 入力JSONL
```json
{
  "uttid": "0",
  "prompt_text": "プロンプトテキスト",
  "prompt_speech": "examples/prompt/jiayan_zh.wav",
  "syn_text": "合成したいテキスト"
}
```

### 出力ディレクトリ
```
outputs/pretrain<exp_name>/<data>/
├── 0.wav
├── 1.wav
├── ...
└── text_compare.jsonl
```

### 設定ファイル
- `configs/lora_adapter_configV3.1.json`: LoRA設定（r=8, alpha=16）
- `configs/spk_prompt_dict.yaml`: 話者プロンプト辞書

## 技術仕様

- **Python**: 3.11
- **CUDA**: 12.4
- **サンプルレート**: 24kHz（デフォルト）、32kHz
- **トークンレート**: 入力12.5Hz（sampling=25）、出力86Hz
- **特殊トークン**: `<|audio_0|>` ~ `<|audio_32767|>`, `<|begin_of_audio|>`, `<|user|>`

## トラブルシューティング

### GPUが認識されない
```bash
docker run --rm --gpus all nvidia/cuda:12.4.0-base-ubuntu22.04 nvidia-smi
```

### ポート7860が使用中
docker-compose.yml の ports を `7861:7860` に変更

### メモリ不足 (CUDA OOM)
`CUDA_VISIBLE_DEVICES` を調整するか、バッチサイズを小さくする

### huggingface-cliでUnicodeエラー（Windows）
```bash
set PYTHONIOENCODING=utf-8
huggingface-cli download zai-org/GLM-TTS --local-dir ckpt
```
