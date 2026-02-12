import re
import os
import time
from datetime import datetime
from google.cloud import speech, storage
from google.api_core import exceptions

# --- Configuration ---
# These can be overridden by environment variables
BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "your-bucket-name")
LANGUAGE_CODE = os.getenv("LANGUAGE_CODE", "en-US")
AUDIO_SUBFOLDER = os.getenv("AUDIO_SUBFOLDER", "audio_files")
OUTPUT_FILE_PATH = os.getenv("OUTPUT_FILE_PATH", "transcription_output.txt")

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
    """
    Extracts datetime object from WhatsApp filename format.
    """
    match = re.search(r'(\d{4}-\d{2}-\d{2}) at (\d{2}\.\d{2}\.\d{2})', filename)
    if match:
        date_part = match.group(1)
        time_part = match.group(2).replace('.', ':')
        try:
            return datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return datetime.min 
    return datetime.min

def transcribe_audio_file(speech_client, storage_client, local_filepath, filename, timestamp_header):
    """
    Uploads a local audio file to GCS, transcribes it, and writes results to the output file.
    """
    gcs_uri = f"gs://{BUCKET_NAME}/{filename}"
    
    # 1. Upload the local file to GCS
    print(f"1. Uploading {filename} to GCS...")
    try:
        bucket = storage_client.bucket(BUCKET_NAME)
        blob = bucket.blob(filename)
        blob.upload_from_filename(local_filepath) 
        print("   Upload successful.")
    except exceptions.NotFound:
        print(f"ERROR: GCS Bucket '{BUCKET_NAME}' not found. Please verify the bucket exists and is correctly named.")
        write_to_output(f"\n--- FAILED: {timestamp_header} / {filename} (Bucket Not Found) ---")
        return
    except Exception as e:
        print(f"ERROR during upload: {e}")
        write_to_output(f"\n--- FAILED: {timestamp_header} / {filename} (Upload Error: {e}) ---")
        return

    # 2. Configure and Transcribe
    audio = speech.RecognitionAudio(uri=gcs_uri)
    
    # Check if the file is Opus or MP3 based on extension for best encoding
    if filename.lower().endswith('.opus'):
        encoding_type = speech.RecognitionConfig.AudioEncoding.OGG_OPUS
        print("   Using OGG_OPUS encoding.")
    else: # Defaulting to MP3 for any other file (like .mp3)
        encoding_type = speech.RecognitionConfig.AudioEncoding.MP3
        print("   Using MP3 encoding.")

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

    print("2. Sending request to Speech-to-Text API...")
    operation = speech_client.long_running_recognize(config=config, audio=audio)

    # 3. Wait for Results and Write to File
    try:
        response = operation.result(timeout=180) 
        
        # Prepare output text with header
        output_text = f"\n================================================================================\n"
        output_text += f"DATE/TIME: {timestamp_header} | File: {filename}\n"
        output_text += f"================================================================================\n"

        if response.results:
            # Accumulate transcript from all results
            full_transcript = " ".join(result.alternatives[0].transcript for result in response.results)
            confidence = response.results[0].alternatives[0].confidence
            
            # Print to console (for immediate feedback)
            print("\n--- TRANSCRIPTION RESULTS (Console) ---")
            print(f"Full Transcript: {full_transcript}")
            print(f"Confidence: {confidence:.2f}\n")

            # Write formatted content to the TXT file
            output_text += f"TRANSCRIPT: {full_transcript}\n"
            output_text += f"CONFIDENCE: {confidence:.2f}\n\n"
            
            output_text += "--- WORD-LEVEL DETAILS ---\n"
            for result in response.results:
                for word in result.alternatives[0].words:
                    start_sec = word.start_time.total_seconds()
                    output_text += f"Word: {word.word:<15} | Speaker: {word.speaker_tag:<3} | Start: {start_sec:.2f}s\n"
            output_text += "--------------------------------------------------\n"

        else:
            print("No transcription results found for this file.")
            output_text += "TRANSCRIPT: [No recognized speech in audio file]\n"

        write_to_output(output_text)

    except exceptions.GoogleAPICallError as e:
        print(f"ERROR: API Call Failed. Details: {e}")
        write_to_output(f"\n--- API FAILED: {timestamp_header} / {filename} (Error: {e}) ---")
    except Exception as e:
        print(f"ERROR: Transcription failed or timed out: {e}")
        write_to_output(f"\n--- TIMEOUT/EXCEPTION: {timestamp_header} / {filename} (Error: {e}) ---")
    
    finally:
        # 4. Cleanup: Delete the file from GCS
        print(f"4. Deleting GCS file: {gcs_uri}")
        try:
            bucket.blob(filename).delete() 
        except Exception as e:
            print(f"Warning: Could not delete GCS file. Manual deletion may be required: {e}")


def run_sequential_batch_transcription():
    """
    Main function to orchestrate file listing, sorting, and transcription.
    """
    # Initialize clients (relies on local ADC authentication)
    try:
        storage_client = storage.Client()
        speech_client = speech.SpeechClient()
    except Exception as e:
        print("\nFATAL ERROR: Could not initialize Google Cloud clients.")
        print(f"Details: {e}")
        print("\nMake sure you have:")
        print("1. Set GOOGLE_APPLICATION_CREDENTIALS environment variable")
        print("2. Or run 'gcloud auth application-default login'")
        return

    print("Initializing sequential batch transcription...")
    print(f"Configuration:")
    print(f"  - Bucket: {BUCKET_NAME}")
    print(f"  - Language: {LANGUAGE_CODE}")
    print(f"  - Audio folder: {AUDIO_SUBFOLDER}")
    print(f"  - Custom phrases: {len(PHRASES)} phrases")
    
    # Clear any previous output file
    if os.path.exists(OUTPUT_FILE_PATH):
        os.remove(OUTPUT_FILE_PATH)
        print(f"Cleared previous output file: {OUTPUT_FILE_PATH}")

    # List all files in the designated subfolder
    try:
        all_files = os.listdir(AUDIO_SUBFOLDER)
    except FileNotFoundError:
        print(f"\nFATAL ERROR: The folder '{AUDIO_SUBFOLDER}' was not found.")
        print(f"Please create the folder and add your audio files (.opus or .mp3)")
        return

    # Filter for audio files
    audio_files = [f for f in all_files if f.lower().endswith(('.opus', '.mp3'))]

    if not audio_files:
        print(f"ERROR: No .opus or .mp3 files found in the '{AUDIO_SUBFOLDER}' subfolder.")
        return

    # Sort files chronologically
    sorted_files = sorted(audio_files, key=extract_datetime_from_filename)
    
    print(f"Found {len(sorted_files)} audio file(s) to process. Starting chronological transcription...")

    start_time = time.time()

    # Process each file sequentially
    for filename in sorted_files:
        local_filepath = os.path.join(AUDIO_SUBFOLDER, filename)
        file_datetime = extract_datetime_from_filename(filename)
        timestamp_header = file_datetime.strftime("%Y-%m-%d %H:%M:%S") if file_datetime != datetime.min else "Unknown Timestamp"
        
        print("\n" + "="*80)
        print(f"  BATCH JOB START | File: {filename} | Timestamp: {timestamp_header}")
        print("="*80)
        
        # Pass the header to the transcription function for file writing
        transcribe_audio_file(speech_client, storage_client, local_filepath, filename, timestamp_header)
        
        time.sleep(3) 

    end_time = time.time()

    print("\n" + "="*80)
    print("Batch transcription completed.")
    print(f"Total files processed: {len(sorted_files)}")
    print(f"Total time taken: {end_time - start_time:.2f} seconds.")
    print(f"Results saved to {OUTPUT_FILE_PATH}")
    print("="*80)


if __name__ == "__main__":
    run_sequential_batch_transcription()
