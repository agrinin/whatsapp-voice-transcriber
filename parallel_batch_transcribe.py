import re
import os
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from google.cloud import speech, storage
from google.api_core import exceptions

# --- Configuration ---
# These can be overridden by environment variables
BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "your-bucket-name")
LANGUAGE_CODE = os.getenv("LANGUAGE_CODE", "en-US")
AUDIO_SUBFOLDER = os.getenv("AUDIO_SUBFOLDER", "audio_files")
OUTPUT_FILE_PATH = os.getenv("OUTPUT_FILE_PATH", "transcription_output.txt")
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "16"))

# Custom phrases to improve recognition accuracy (comma-separated in env var)
PHRASES = os.getenv("CUSTOM_PHRASES", "").split(",") if os.getenv("CUSTOM_PHRASES") else []
# --- End Configuration ---

def write_to_output(content):
    """Appends content to the specified output file."""
    try:
        with open(OUTPUT_FILE_PATH, 'a', encoding='utf-8') as f:
            f.write(content + "\n")
    except Exception as e:
        print(f"Error writing to output file: {e}")

def extract_datetime_from_filename(filename):
    """Extracts datetime object from WhatsApp filename format."""
    match = re.search(r'(\d{4}-\d{2}-\d{2}) at (\d{2}\.\d{2}\.\d{2})', filename)
    if match:
        date_part = match.group(1)
        time_part = match.group(2).replace('.', ':')
        try:
            return datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return datetime.min 
    return datetime.min

def transcribe_file_worker(speech_client, storage_client, local_filepath, filename, timestamp_header):
    """
    Worker function executed in a separate thread. Handles upload, transcription, 
    result writing, and GCS cleanup for a single file.
    """
    gcs_uri = f"gs://{BUCKET_NAME}/{filename}"
    output_text = ""
    
    # --- 1. Upload the local file to GCS ---
    print(f"[{filename}] 1. Uploading...")
    try:
        bucket = storage_client.bucket(BUCKET_NAME)
        blob = bucket.blob(filename)
        blob.upload_from_filename(local_filepath) 
        print(f"[{filename}]    Upload successful.")
    except Exception as e:
        error_msg = f"UPLOAD FAILED: {e}"
        print(f"[{filename}] ERROR during upload: {error_msg}")
        write_to_output(f"\n--- FAILED: {timestamp_header} / {filename} (Upload Error) ---")
        return

    # --- 2. Configure and Transcribe ---
    audio = speech.RecognitionAudio(uri=gcs_uri)
    
    # Use OGG_OPUS encoding for native OPUS files (assuming most are .opus)
    encoding_type = speech.RecognitionConfig.AudioEncoding.OGG_OPUS 
    if filename.lower().endswith('.mp3'):
        encoding_type = speech.RecognitionConfig.AudioEncoding.MP3
    
    config = speech.RecognitionConfig(
        encoding=encoding_type, 
        sample_rate_hertz=16000, 
        language_code=LANGUAGE_CODE,
        model='default', 
        enable_automatic_punctuation=True,
        enable_word_time_offsets=True,
        diarization_config=speech.SpeakerDiarizationConfig(
            enable_speaker_diarization=True,
            min_speaker_count=1, 
            max_speaker_count=5, 
        ),
        speech_contexts=[speech.SpeechContext(phrases=PHRASES, boost=10.0)] if PHRASES else []
    )

    print(f"[{filename}] 2. Sending request to Speech-to-Text API...")
    operation = speech_client.long_running_recognize(config=config, audio=audio)

    # --- 3. Wait for Results and Write to File ---
    try:
        response = operation.result(timeout=300) # Increased timeout for concurrent load
        
        output_text += f"\n================================================================================\n"
        output_text += f"DATE/TIME: {timestamp_header} | File: {filename}\n"
        output_text += f"================================================================================\n"

        if response.results:
            full_transcript = " ".join(result.alternatives[0].transcript for result in response.results)
            confidence = response.results[0].alternatives[0].confidence
            
            output_text += f"TRANSCRIPT: {full_transcript}\n"
            output_text += f"CONFIDENCE: {confidence:.2f}\n\n"
            
            output_text += "--- WORD-LEVEL DETAILS ---\n"
            for result in response.results:
                for word in result.alternatives[0].words:
                    start_sec = word.start_time.total_seconds()
                    output_text += f"Word: {word.word:<15} | Speaker: {word.speaker_tag:<3} | Start: {start_sec:.2f}s\n"
            output_text += "--------------------------------------------------\n"
        else:
            output_text += "TRANSCRIPT: [No recognized speech in audio file]\n"

        write_to_output(output_text)
        print(f"[{filename}] 3. Transcription complete and written to file.")

    except Exception as e:
        error_msg = f"TRANSCRIPTION FAILED: {e}"
        print(f"[{filename}] ERROR during transcription: {error_msg}")
        write_to_output(f"\n--- FAILED: {timestamp_header} / {filename} (Transcription Error: {e}) ---")
    
    finally:
        # --- 4. Cleanup: Delete the file from GCS ---
        print(f"[{filename}] 4. Deleting GCS file: {gcs_uri}")
        try:
            bucket.blob(filename).delete() 
        except Exception as e:
            print(f"[{filename}] Warning: Could not delete GCS file: {e}")


def run_parallel_batch_transcription():
    """
    Main function using ThreadPoolExecutor for concurrent processing.
    """
    try:
        # Initialize clients once outside the thread pool
        storage_client = storage.Client()
        speech_client = speech.SpeechClient()
    except Exception as e:
        print("\nFATAL ERROR: Could not initialize Google Cloud clients.")
        print(f"Details: {e}")
        print("\nMake sure you have:")
        print("1. Set GOOGLE_APPLICATION_CREDENTIALS environment variable")
        print("2. Or run 'gcloud auth application-default login'")
        return

    print("Initializing parallel batch transcription...")
    print(f"Configuration:")
    print(f"  - Bucket: {BUCKET_NAME}")
    print(f"  - Language: {LANGUAGE_CODE}")
    print(f"  - Audio folder: {AUDIO_SUBFOLDER}")
    print(f"  - Max workers: {MAX_WORKERS}")
    print(f"  - Custom phrases: {len(PHRASES)} phrases")
    
    # Clear any previous output file
    if os.path.exists(OUTPUT_FILE_PATH):
        os.remove(OUTPUT_FILE_PATH)
        print(f"Cleared previous output file: {OUTPUT_FILE_PATH}")

    # List and sort files
    try:
        all_files = os.listdir(AUDIO_SUBFOLDER)
    except FileNotFoundError:
        print(f"\nFATAL ERROR: The folder '{AUDIO_SUBFOLDER}' was not found.")
        print(f"Please create the folder and add your audio files (.opus or .mp3)")
        return

    audio_files = [f for f in all_files if f.lower().endswith(('.opus', '.mp3'))]

    if not audio_files:
        print(f"ERROR: No .opus or .mp3 files found in the '{AUDIO_SUBFOLDER}' subfolder.")
        return

    # Sort files chronologically for processing log readability (but they run in parallel)
    sorted_files = sorted(audio_files, key=extract_datetime_from_filename)
    
    print(f"Found {len(sorted_files)} audio file(s) to process. Starting parallel transcription with {MAX_WORKERS} workers...")

    start_time = time.time()
    futures = []

    # Use a thread pool to manage concurrency
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for filename in sorted_files:
            local_filepath = os.path.join(AUDIO_SUBFOLDER, filename)
            file_datetime = extract_datetime_from_filename(filename)
            timestamp_header = file_datetime.strftime("%Y-%m-%d %H:%M:%S") if file_datetime != datetime.min else "Unknown Timestamp"
            
            # Submit the transcription job to the thread pool
            future = executor.submit(
                transcribe_file_worker, 
                speech_client, 
                storage_client, 
                local_filepath, 
                filename, 
                timestamp_header
            )
            futures.append(future)

        # Wait for all submitted jobs to complete (allows results to process in parallel)
        for future in as_completed(futures):
            # We must call result() to ensure exceptions are raised if a thread failed
            try:
                future.result() 
            except Exception as e:
                print(f"A worker thread encountered an unhandled exception: {e}")
                
    end_time = time.time()
    
    print("\n" + "="*80)
    print("Batch transcription completed.")
    print(f"Total files processed: {len(sorted_files)}")
    print(f"Total time taken: {end_time - start_time:.2f} seconds.")
    print(f"Results saved to {OUTPUT_FILE_PATH}")
    print("="*80)


if __name__ == "__main__":
    run_parallel_batch_transcription()
