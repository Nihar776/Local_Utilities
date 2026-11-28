import yt_dlp

def download_video():
    # Get user input
    url = input("Enter the YouTube URL: ")
    choice = input("Do you want to download the (F)ull video or a (C)lip? ").strip().lower()

    # Base options for yt-dlp
    # 'bestvideo+bestaudio/best' ensures the highest quality
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': '%(title)s.%(ext)s',
    }

    if choice == 'c':
        start_time = input("Enter start time (HH:MM:SS or seconds): ")
        end_time = input("Enter end time (HH:MM:SS or seconds): ")
        
        # This tells yt-dlp to use ffmpeg to download only the specific section
        # This prevents downloading the whole 2GB video just to get a 10-second clip
        ydl_opts['download_sections'] = [{
            'start_time': parse_time(start_time),
            'end_time': parse_time(end_time),
        }]
        # Required to make download_sections work
        ydl_opts['force_keyframes_at_cuts'] = True

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print("\nDownloading... please wait.")
            ydl.download([url])
            print("\nDownload completed successfully!")
    except Exception as e:
        print(f"\nAn error occurred: {e}")

def parse_time(time_str):
    """
    Helper to convert HH:MM:SS format to seconds if necessary.
    yt-dlp generally accepts both, but this ensures consistency.
    """
    if ':' in time_str:
        parts = time_str.split(':')
        if len(parts) == 3: # HH:MM:SS
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        elif len(parts) == 2: # MM:SS
            return int(parts[0]) * 60 + int(parts[1])
    return int(time_str)

if __name__ == "__main__":
    download_video()