# WhatsApp Voice Transcriber

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![GCP](https://img.shields.io/badge/GCP-Speech--to--Text-orange.svg)

Parallel batch transcription tool for WhatsApp voice messages using Google Cloud Speech-to-Text API. Features speaker diarization, word-level timestamps, and concurrent processing for high throughput.

## Features

- ✅ **Parallel Processing**: Process up to 16 files concurrently (configurable)
- ✅ **Speaker Diarization**: Automatically identifies different speakers
- ✅ **Word-Level Timestamps**: Track when each word was spoken
- ✅ **Custom Phrase Hints**: Improve accuracy for domain-specific terminology
- ✅ **Automatic Punctuation**: Adds punctuation to transcripts
- ✅ **Multiple Formats**: Supports OPUS and MP3 audio files
- ✅ **WhatsApp Integration**: Extracts timestamps from WhatsApp filename format
- ✅ **Confidence Scores**: Shows transcription confidence for quality assessment
- ✅ **Chronological Sorting**: Processes files in time order

## Use Cases

- Transcribing voice message archives
- Converting audio conversations to text
- Medical/legal documentation from voice recordings
- Interview transcription
- Meeting notes from audio recordings

## Prerequisites

- Python 3.8 or higher
- Google Cloud Platform account
- Google Cloud Speech-to-Text API enabled
- Google Cloud Storage bucket

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/whatsapp-voice-transcriber.git
cd whatsapp-voice-transcriber
```

### 2. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up Google Cloud credentials

1. Create a GCP project at [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the Speech-to-Text API and Cloud Storage API
3. Create a service account and download the JSON key file
4. Create a Cloud Storage bucket for temporary audio uploads

### 5. Configure environment variables

Copy `.env.example` to `.env` and fill in your settings:

```bash
cp .env.example .env
```

Edit `.env`:

```bash
GCS_BUCKET_NAME=your-bucket-name
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
LANGUAGE_CODE=en-US
AUDIO_SUBFOLDER=audio_files
OUTPUT_FILE_PATH=transcription_output.txt
MAX_WORKERS=16
CUSTOM_PHRASES=proper_name,technical_term
```

## Usage

### Parallel Processing (Recommended)

For fast processing of multiple files:

```bash
python parallel_batch_transcribe.py
```

### Sequential Processing

For systems with limited resources or debugging:

```bash
python sequential_batch_transcribe.py
```

### Setting Environment Variables (Alternative to .env file)

**Linux/Mac:**
```bash
export GCS_BUCKET_NAME="your-bucket-name"
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"
export LANGUAGE_CODE="en-US"
export AUDIO_SUBFOLDER="audio_files"
export MAX_WORKERS="16"
```

**Windows PowerShell:**
```powershell
$env:GCS_BUCKET_NAME="your-bucket-name"
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\key.json"
$env:LANGUAGE_CODE="en-US"
$env:AUDIO_SUBFOLDER="audio_files"
$env:MAX_WORKERS="16"
```

## Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `GCS_BUCKET_NAME` | Google Cloud Storage bucket name | `your-bucket-name` |
| `LANGUAGE_CODE` | Language code (e.g., en-US, ru-RU, de-DE) | `en-US` |
| `AUDIO_SUBFOLDER` | Folder containing audio files | `audio_files` |
| `OUTPUT_FILE_PATH` | Output transcript file path | `transcription_output.txt` |
| `MAX_WORKERS` | Number of parallel workers | `16` |
| `CUSTOM_PHRASES` | Comma-separated custom vocabulary | `""` |

### Supported Language Codes

- `en-US` - English (US)
- `en-GB` - English (UK)
- `es-ES` - Spanish (Spain)
- `fr-FR` - French
- `de-DE` - German
- `ru-RU` - Russian
- `zh-CN` - Chinese (Mandarin)
- `ja-JP` - Japanese
- [Full list of supported languages](https://cloud.google.com/speech-to-text/docs/speech-to-text-supported-languages)

## Project Structure

```
whatsapp-voice-transcriber/
├── parallel_batch_transcribe.py    # Parallel processing script
├── sequential_batch_transcribe.py  # Sequential processing script
├── requirements.txt                # Python dependencies
├── .env.example                    # Example environment variables
├── .gitignore                      # Git ignore rules
├── LICENSE                         # MIT License
├── README.md                       # This file
└── audio_files/                    # Place your audio files here (not tracked)
```

## Output Format

The transcription output includes:

- Timestamp from filename
- Full transcript
- Confidence score
- Word-level details with speaker tags and timestamps

**Example:**

```
================================================================================
DATE/TIME: 2025-09-25 01:31:37 | File: WhatsApp Audio 2025-09-25 at 01.31.37.opus
================================================================================
TRANSCRIPT: Hello, this is a test message for transcription.
CONFIDENCE: 0.95

--- WORD-LEVEL DETAILS ---
Word: Hello           | Speaker: 0   | Start: 0.00s
Word: this            | Speaker: 0   | Start: 0.50s
Word: is              | Speaker: 0   | Start: 0.70s
Word: a               | Speaker: 0   | Start: 0.90s
Word: test            | Speaker: 1   | Start: 1.10s
Word: message         | Speaker: 1   | Start: 1.40s
--------------------------------------------------
```

## Performance

- **Parallel mode**: Processes 100 files in ~5-10 minutes (depending on file length)
- **Sequential mode**: Processes 100 files in ~30-60 minutes
- **Speedup**: ~6-10x faster with parallel processing

## Cost Estimation

Google Cloud Speech-to-Text API pricing (as of 2026):
- First 60 minutes/month: Free
- Beyond 60 minutes: $0.006 per 15 seconds

Example: 100 voice messages of 30 seconds each = 50 minutes ≈ **Free** (within free tier)

## Troubleshooting

### Authentication Errors

```
FATAL ERROR: Could not initialize Google Cloud clients.
```

**Solution:**
- Verify `GOOGLE_APPLICATION_CREDENTIALS` points to a valid JSON key file
- Or run: `gcloud auth application-default login`

### Bucket Not Found

```
ERROR: GCS Bucket 'your-bucket-name' not found.
```

**Solution:**
- Verify the bucket exists in your GCP project
- Check bucket name in configuration
- Ensure service account has Storage Object Admin permissions

### No Audio Files Found

```
ERROR: No .opus or .mp3 files found in the 'audio_files' subfolder.
```

**Solution:**
- Create the `audio_files` folder
- Add your `.opus` or `.mp3` files to the folder
- Verify file extensions are lowercase

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Alexey Grinin**

## Acknowledgments

- Google Cloud Speech-to-Text API
- WhatsApp filename format parsing

## Related Projects

- [Google Cloud Speech Python Client](https://github.com/googleapis/python-speech)
- [Google Cloud Storage Python Client](https://github.com/googleapis/python-storage)

---

**Note**: This tool is for personal and educational use. Make sure you have permission to transcribe any audio files you process.
