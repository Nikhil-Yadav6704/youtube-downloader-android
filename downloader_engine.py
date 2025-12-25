#!/usr/bin/env python3
"""
YouTube Downloader Engine
Extracted from the original CLI script for use in Android app
"""

import os
import sys
import time
import threading
from pathlib import Path

# Android-specific path handling
try:
    from kivy.utils import platform
    if platform == 'android':
        # On Android, don't try to set Windows-specific paths
        pass
    else:
        # Set Node.js path for yt-dlp to find JavaScript runtime (desktop only)
        nodejs_path = r"C:\Program Files\nodejs"
        if nodejs_path not in os.environ.get('PATH', ''):
            os.environ['PATH'] = nodejs_path + os.pathsep + os.environ.get('PATH', '')

        # Add ffmpeg to PATH (common installation locations - desktop only)
        ffmpeg_paths = [
            r"C:\ffmpeg\bin",
            r"C:\Program Files\ffmpeg\bin", 
            r"C:\Users\nikhi\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin"
        ]

        for ffmpeg_path in ffmpeg_paths:
            if os.path.exists(ffmpeg_path) and ffmpeg_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = ffmpeg_path + os.pathsep + os.environ.get('PATH', '')
                break
except ImportError:
    # Kivy not available, assume desktop
    pass

try:
    import yt_dlp
except ImportError:
    print("yt-dlp is required. Install it with: pip install yt-dlp")
    sys.exit(1)


def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if size_bytes < 1024:
        return f"{size_bytes}B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f}MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f}GB"


class DownloaderEngine:
    """Core downloader engine without CLI dependencies"""
    
    def __init__(self, progress_callback=None):
        self.url = None
        self.download_path = None
        self.content_info = None
        self.is_playlist = False
        self.available_formats = {}
        self.video_sizes = {}
        self.progress_callback = progress_callback
        self.cancelled = False
        
    def set_progress_callback(self, callback):
        """Set progress callback function"""
        self.progress_callback = callback
    
    def set_download_path(self, path):
        """Set download path"""
        self.download_path = Path(path)
        self.download_path.mkdir(parents=True, exist_ok=True)
    
    def analyze_url(self, url):
        """Analyze URL and return content information"""
        self.url = url
        
        try:
            # Basic yt-dlp options for analysis only
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extractor_args': {
                    'youtube': {
                        'player_client': ['default'],
                    }
                },
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if 'entries' in info:
                    # It's a playlist
                    self.is_playlist = True
                    self.content_info = info
                    available_videos = [entry for entry in info['entries'] if entry is not None]
                    
                    # Analyze formats from first video
                    if available_videos:
                        self._analyze_formats(available_videos[0])
                    
                    return {
                        'success': True,
                        'is_playlist': True,
                        'title': info.get('title', 'Unknown Playlist'),
                        'video_count': len(available_videos),
                        'videos': [
                            {
                                'title': entry.get('title', 'Unknown Title'),
                                'duration': entry.get('duration'),
                                'duration_string': self._format_duration(entry.get('duration'))
                            }
                            for entry in available_videos
                        ],
                        'formats': self.available_formats,
                        'engine': self
                    }
                else:
                    # It's a single video
                    self.is_playlist = False
                    self.content_info = info
                    
                    self._analyze_formats(info)
                    
                    return {
                        'success': True,
                        'is_playlist': False,
                        'title': info.get('title', 'Unknown Title'),
                        'duration': self._format_duration(info.get('duration')),
                        'formats': self.available_formats,
                        'engine': self
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _format_duration(self, duration_seconds):
        """Format duration in human readable format"""
        if not duration_seconds:
            return ""
        
        minutes, seconds = divmod(int(duration_seconds), 60)
        hours, minutes = divmod(minutes, 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"
    
    def _analyze_formats(self, video_info):
        """Analyze available formats for a video"""
        formats = video_info.get('formats', [])
        
        # Categorize formats
        video_formats = {}
        audio_formats = {}
        
        # Track what's directly available
        direct_video_formats = {}
        direct_audio_formats = {}
        
        for fmt in formats:
            ext = fmt.get('ext', 'unknown')
            vcodec = fmt.get('vcodec', 'none')
            acodec = fmt.get('acodec', 'none')
            height = fmt.get('height')
            abr = fmt.get('abr')  # Audio bitrate
            
            # Video formats
            if vcodec != 'none' and height:
                quality = f"{height}p"
                
                # Track direct availability
                if ext not in direct_video_formats:
                    direct_video_formats[ext] = set()
                direct_video_formats[ext].add(quality)
                
                # Map video codecs to possible output formats
                video_codec = vcodec.lower()
                possible_formats = []
                
                if 'h264' in video_codec or 'avc' in video_codec:
                    possible_formats.extend(['mp4', 'mkv', 'avi', 'mov'])
                elif 'h265' in video_codec or 'hevc' in video_codec:
                    possible_formats.extend(['mp4', 'mkv', 'mov'])
                elif 'vp9' in video_codec:
                    possible_formats.extend(['webm', 'mkv', 'mp4'])
                elif 'vp8' in video_codec:
                    possible_formats.extend(['webm', 'mkv'])
                elif 'av01' in video_codec or 'av1' in video_codec:
                    possible_formats.extend(['mp4', 'mkv', 'webm'])
                else:
                    possible_formats.extend(['mp4', 'mkv', 'avi', 'webm'])
                
                # Add the original container format too
                if ext in ['mp4', 'mkv', 'webm', 'avi', 'mov', 'flv', '3gp']:
                    possible_formats.append(ext)
                
                # Remove duplicates and add to video_formats
                for video_ext in set(possible_formats):
                    if video_ext not in video_formats:
                        video_formats[video_ext] = set()
                    video_formats[video_ext].add(quality)
            
            # Audio formats
            if acodec != 'none':
                bitrate_str = f"{int(abr)}kbps" if abr else "default"
                
                # Track direct availability for audio formats
                if ext in ['m4a', 'mp3', 'aac', 'ogg', 'opus', 'flac', 'wav']:
                    if ext not in direct_audio_formats:
                        direct_audio_formats[ext] = set()
                    direct_audio_formats[ext].add(bitrate_str)
                
                # Get all possible audio output formats
                possible_formats = ['mp3', 'm4a', 'aac', 'ogg', 'opus', 'flac', 'wav']
                
                # Add all possible formats with this bitrate
                for audio_ext in possible_formats:
                    if audio_ext not in audio_formats:
                        audio_formats[audio_ext] = set()
                    audio_formats[audio_ext].add(bitrate_str)
        
        # Convert sets to sorted lists
        for ext in video_formats:
            qualities = list(video_formats[ext])
            qualities.sort(key=lambda x: int(x.replace('p', '')), reverse=True)
            video_formats[ext] = qualities
        
        for ext in audio_formats:
            bitrates = list(audio_formats[ext])
            try:
                bitrates.sort(key=lambda x: int(x.replace('kbps', '')) if 'kbps' in x else 0, reverse=True)
            except:
                pass
            audio_formats[ext] = bitrates
        
        self.available_formats = {
            'video': video_formats,
            'audio': audio_formats
        }
        
        # Store direct availability info
        self.direct_formats = {
            'video': direct_video_formats,
            'audio': direct_audio_formats
        }
    
    def download_with_format(self, format_choice, selected_videos=None):
        """Download with specified format"""
        self.cancelled = False
        
        try:
            # Create format configuration
            format_config = self._create_format_config(format_choice)
            
            if self.is_playlist:
                return self._download_playlist(format_config, selected_videos)
            else:
                return self._download_single_video(format_config)
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _create_format_config(self, format_choice):
        """Create yt-dlp format configuration"""
        if format_choice['type'] == 'video':
            # Video format
            ext = format_choice['ext']
            quality = format_choice['quality']
            height = int(quality.replace('p', ''))
            
            # Check if it's directly available
            is_direct = (ext in self.direct_formats.get('video', {}) and 
                        quality in self.direct_formats['video'][ext])
            
            if is_direct:
                format_selector = f"best[height<={height}][ext={ext}]/best[height<={height}]/best"
            else:
                format_selector = f"best[height<={height}]/best"
            
            config = {
                'format': format_selector,
                'ext': ext,
                'quality': quality,
                'is_direct': is_direct,
                'postprocessors': [] if is_direct else [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': ext,
                }],
                'merge_output_format': ext
            }
        else:
            # Audio format
            ext = format_choice['ext']
            bitrate = format_choice['bitrate']
            
            # Check if it's directly available
            is_direct = (ext in self.direct_formats.get('audio', {}) and 
                        bitrate in self.direct_formats['audio'][ext])
            
            if is_direct:
                format_selector = f"bestaudio[ext={ext}]/bestaudio"
            else:
                format_selector = f"bestaudio"
            
            config = {
                'format': format_selector,
                'ext': ext,
                'bitrate': bitrate,
                'is_direct': is_direct,
                'postprocessors': [] if is_direct else [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': ext,
                    'preferredquality': bitrate.replace('kbps', '') if 'kbps' in bitrate else '192',
                }]
            }
        
        return config
    
    def _download_single_video(self, format_config):
        """Download a single video"""
        if not self.download_path:
            self.download_path = Path('downloads')
            self.download_path.mkdir(exist_ok=True)
        
        # Configure yt-dlp options
        ydl_opts = {
            'format': format_config['format'],
            'outtmpl': str(self.download_path / '%(title)s.%(ext)s'),
            'writeinfojson': False,
            'writesubtitles': False,
            'ignoreerrors': True,
            'progress_hooks': [self._progress_hook],
            'extractor_args': {
                'youtube': {
                    'player_client': ['default'],
                }
            },
        }
        
        # Add merge format if specified
        if 'merge_output_format' in format_config:
            ydl_opts['merge_output_format'] = format_config['merge_output_format']
        
        # Add postprocessors for conversion if specified
        if 'postprocessors' in format_config and format_config['postprocessors']:
            ydl_opts['postprocessors'] = format_config['postprocessors']
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                if self.progress_callback:
                    self.progress_callback({
                        'current_file': self.content_info.get('title', 'Unknown'),
                        'status': 'Starting download...'
                    })
                
                ydl.download([self.url])
                
                if not self.cancelled:
                    return {
                        'success': True,
                        'download_path': str(self.download_path.absolute())
                    }
                else:
                    return {
                        'success': False,
                        'error': 'Download cancelled'
                    }
                    
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _download_playlist(self, format_config, selected_videos=None):
        """Download playlist videos"""
        if not self.download_path:
            self.download_path = Path('downloads')
            self.download_path.mkdir(exist_ok=True)
        
        available_videos = [entry for entry in self.content_info['entries'] if entry is not None]
        
        # Filter selected videos if specified
        if selected_videos:
            videos_to_download = [(i, available_videos[i-1]) for i in selected_videos if 1 <= i <= len(available_videos)]
        else:
            videos_to_download = [(i, video) for i, video in enumerate(available_videos, 1)]
        
        total_videos = len(videos_to_download)
        completed = 0
        
        for video_index, entry in videos_to_download:
            if self.cancelled:
                break
                
            video_title = entry.get('title', 'Unknown Title')
            video_url = entry.get('webpage_url', entry.get('url'))
            
            if self.progress_callback:
                self.progress_callback({
                    'current_file': video_title,
                    'overall_progress': {
                        'current': completed,
                        'total': total_videos
                    },
                    'status': f'Starting download {completed + 1}/{total_videos}: {video_title}'
                })
            
            # Configure yt-dlp for this specific video
            ydl_opts = {
                'format': format_config['format'],
                'outtmpl': str(self.download_path / f'{video_index:02d} - %(title)s.%(ext)s'),
                'writeinfojson': False,
                'writesubtitles': False,
                'ignoreerrors': True,
                'progress_hooks': [self._progress_hook],
                'extractor_args': {
                    'youtube': {
                        'player_client': ['default'],
                    }
                },
            }
            
            # Add merge format if specified
            if 'merge_output_format' in format_config:
                ydl_opts['merge_output_format'] = format_config['merge_output_format']
            
            # Add postprocessors for conversion if specified
            if 'postprocessors' in format_config and format_config['postprocessors']:
                ydl_opts['postprocessors'] = format_config['postprocessors']
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_url])
                
                completed += 1
                
                if self.progress_callback:
                    self.progress_callback({
                        'overall_progress': {
                            'current': completed,
                            'total': total_videos
                        },
                        'status': f'✓ Completed: {video_title}'
                    })
                
            except Exception as e:
                if self.progress_callback:
                    self.progress_callback({
                        'status': f'✗ Failed: {video_title} - {str(e)}'
                    })
            
            # Small delay between downloads
            time.sleep(1)
        
        if self.cancelled:
            return {
                'success': False,
                'error': 'Download cancelled'
            }
        else:
            return {
                'success': True,
                'download_path': str(self.download_path.absolute()),
                'completed': completed,
                'total': total_videos
            }
    
    def _progress_hook(self, d):
        """yt-dlp progress hook"""
        if not self.progress_callback:
            return
        
        if d['status'] == 'downloading':
            # Calculate progress percentage
            if 'total_bytes' in d and d['total_bytes']:
                progress = (d['downloaded_bytes'] / d['total_bytes']) * 100
            elif 'total_bytes_estimate' in d and d['total_bytes_estimate']:
                progress = (d['downloaded_bytes'] / d['total_bytes_estimate']) * 100
            else:
                progress = 0
            
            self.progress_callback({
                'progress_percent': progress,
                'status': f"Downloading... {progress:.1f}%"
            })
        
        elif d['status'] == 'finished':
            self.progress_callback({
                'progress_percent': 100,
                'status': f"Processing: {d['filename']}"
            })
    
    def cancel_download(self):
        """Cancel ongoing download"""
        self.cancelled = True