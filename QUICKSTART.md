# Quick Start Guide

Get started with WhatsApp Voice Transcriber in 5 minutes!

## Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Set Up Google Cloud

### Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable these APIs:
   - Cloud Speech-to-Text API
   - Cloud Storage API

### Create a Service Account

1. Navigate to **IAM & Admin** > **Service Accounts**
2. Click **Create Service Account**
3. Grant these roles:
   - **Storage Object Admin**
   - **Cloud Speech Client**
4. Click **Create Key** and download JSON file

### Create a Storage Bucket

1. Navigate to **Cloud Storage** > **Buckets**
2. Click **Create Bucket**
3. Choose a unique name (e.g., `my-transcription-bucket`)
4. Select region closest to you
5. Choose **Standard** storage class

## Step 3: Configure Environment

Create a `.env` file (or set environment variables):

```bash
GCS_BUCKET_NAME=my-transcription-bucket
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
LANGUAGE_CODE=en-US
AUDIO_SUBFOLDER=audio_files
OUTPUT_FILE_PATH=transcription_output.txt
MAX_WORKERS=16
```

## Step 4: Add Audio Files

Place your WhatsApp audio files in the `audio_files/` folder:

```
audio_files/
├── WhatsApp Audio 2025-09-25 at 01.31.37.opus
└── WhatsApp Audio 2025-09-25 at 10.15.22.opus
```

## Step 5: Run the Transcription

### Parallel Processing (Fast)

```bash
python parallel_batch_transcribe.py
```

### Sequential Processing (Slower, but uses less resources)

```bash
python sequential_batch_transcribe.py
```

## Step 6: View Results

Open `transcription_output.txt` to see your transcriptions!

---

## Example Output

```
================================================================================
DATE/TIME: 2025-09-25 01:31:37 | File: WhatsApp Audio 2025-09-25 at 01.31.37.opus
================================================================================
TRANSCRIPT: Hello, this is a test message for transcription.
CONFIDENCE: 0.95

--- WORD-LEVEL DETAILS ---
Word: Hello           | Speaker: 0   | Start: 0.00s
Word: this            | Speaker: 0   | Start: 0.50s
...
```

---

## Tips

- **Language Support**: Change `LANGUAGE_CODE` to match your audio (e.g., `ru-RU`, `es-ES`, `de-DE`)
- **Custom Phrases**: Add domain-specific terms to `CUSTOM_PHRASES` to improve accuracy
- **Performance**: Adjust `MAX_WORKERS` based on your system (default: 16)

## Need Help?

Check the main [README.md](README.md) for detailed documentation and troubleshooting.
