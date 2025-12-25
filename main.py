#!/usr/bin/env python3
"""
YouTube Downloader Android App
Built with Kivy for cross-platform compatibility
"""

import os
import sys
from pathlib import Path
import threading
import time

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from kivy.app import App
    from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.button import Button
    from kivy.uix.textinput import TextInput
    from kivy.uix.label import Label
    from kivy.uix.progressbar import ProgressBar
    from kivy.uix.spinner import Spinner
    from kivy.uix.checkbox import CheckBox
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.popup import Popup
    from kivy.clock import Clock
    from kivy.utils import platform
    from kivy.logger import Logger
except ImportError:
    print("Kivy not installed. Install with: pip install kivy")
    sys.exit(1)

# Import our downloader engine
from downloader_engine import DownloaderEngine, format_file_size

# Android-specific imports
if platform == 'android':
    try:
        from android.permissions import request_permissions, Permission
        from android.storage import primary_external_storage_path
        from plyer import notification
        ANDROID_AVAILABLE = True
    except ImportError:
        ANDROID_AVAILABLE = False
        Logger.warning("Android: Android-specific modules not available")
else:
    ANDROID_AVAILABLE = False


class URLInputScreen(Screen):
    """Screen for URL input and content type selection"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.build_ui()
    
    def build_ui(self):
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        # Title
        title = Label(
            text='YouTube Downloader',
            font_size='24sp',
            size_hint_y=None,
            height=60,
            color=(0.2, 0.6, 1, 1)
        )
        
        # URL input section
        url_label = Label(
            text='Enter YouTube URL:',
            font_size='16sp',
            size_hint_y=None,
            height=40,
            text_size=(None, None)
        )
        
        self.url_input = TextInput(
            hint_text='https://www.youtube.com/watch?v=... or playlist URL',
            multiline=False,
            size_hint_y=None,
            height=50,
            font_size='14sp'
        )
        
        # Content type selection
        type_label = Label(
            text='Content Type:',
            font_size='16sp',
            size_hint_y=None,
            height=40
        )
        
        self.content_type_spinner = Spinner(
            text='Auto-detect',
            values=['Auto-detect', 'Single Video', 'Playlist'],
            size_hint_y=None,
            height=50
        )
        
        # Download path section
        path_label = Label(
            text='Download Location:',
            font_size='16sp',
            size_hint_y=None,
            height=40
        )
        
        path_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=10)
        
        self.path_input = TextInput(
            text=self.get_default_download_path(),
            multiline=False,
            font_size='14sp'
        )
        
        browse_btn = Button(
            text='Browse',
            size_hint_x=None,
            width=80
        )
        browse_btn.bind(on_press=self.browse_folder)
        
        path_layout.add_widget(self.path_input)
        path_layout.add_widget(browse_btn)
        
        # Analyze button
        self.analyze_btn = Button(
            text='Analyze URL',
            size_hint_y=None,
            height=60,
            font_size='18sp',
            background_color=(0.2, 0.8, 0.2, 1)
        )
        self.analyze_btn.bind(on_press=self.analyze_url)
        
        # Status label
        self.status_label = Label(
            text='Enter a YouTube URL to get started',
            font_size='14sp',
            size_hint_y=None,
            height=40,
            color=(0.7, 0.7, 0.7, 1)
        )
        
        # Add all widgets
        main_layout.add_widget(title)
        main_layout.add_widget(url_label)
        main_layout.add_widget(self.url_input)
        main_layout.add_widget(type_label)
        main_layout.add_widget(self.content_type_spinner)
        main_layout.add_widget(path_label)
        main_layout.add_widget(path_layout)
        main_layout.add_widget(self.analyze_btn)
        main_layout.add_widget(self.status_label)
        
        self.add_widget(main_layout)
    
    def get_default_download_path(self):
        """Get the default download path for the platform"""
        if ANDROID_AVAILABLE and platform == 'android':
            try:
                return os.path.join(primary_external_storage_path(), 'Download', 'YouTubeDownloader')
            except:
                return '/storage/emulated/0/Download/YouTubeDownloader'
        else:
            return str(Path.home() / 'Downloads' / 'YouTubeDownloader')
    
    def browse_folder(self, instance):
        """Open folder browser (placeholder for now)"""
        self.show_popup("Info", "Folder browser not implemented yet.\nPlease type the path manually.")
    
    def analyze_url(self, instance):
        """Analyze the provided URL"""
        url = self.url_input.text.strip()
        if not url:
            self.show_popup("Error", "Please enter a YouTube URL")
            return
        
        if not ("youtube.com" in url or "youtu.be" in url):
            self.show_popup("Error", "Please enter a valid YouTube URL")
            return
        
        # Disable button and show loading
        self.analyze_btn.disabled = True
        self.analyze_btn.text = "Analyzing..."
        self.status_label.text = "Analyzing URL, please wait..."
        
        # Start analysis in background thread
        threading.Thread(target=self._analyze_url_thread, args=(url,), daemon=True).start()
    
    def _analyze_url_thread(self, url):
        """Background thread for URL analysis"""
        try:
            # Create downloader engine
            engine = DownloaderEngine()
            
            # Set download path
            download_path = self.path_input.text.strip()
            if download_path:
                engine.set_download_path(download_path)
            
            # Analyze URL
            result = engine.analyze_url(url)
            
            # Schedule UI update on main thread
            Clock.schedule_once(lambda dt: self._on_analysis_complete(result), 0)
            
        except Exception as e:
            error_msg = f"Analysis failed: {str(e)}"
            Clock.schedule_once(lambda dt: self._on_analysis_error(error_msg), 0)
    
    def _on_analysis_complete(self, result):
        """Handle successful URL analysis"""
        self.analyze_btn.disabled = False
        self.analyze_btn.text = "Analyze URL"
        
        if result['success']:
            # Store result in app
            self.app.analysis_result = result
            self.app.downloader_engine = result['engine']
            
            # Update status
            if result['is_playlist']:
                self.status_label.text = f"✓ Playlist found: {result['video_count']} videos"
            else:
                self.status_label.text = f"✓ Video found: {result['title']}"
            
            # Navigate to format selection
            self.manager.transition = SlideTransition(direction='left')
            self.manager.current = 'format_selection'
        else:
            self.status_label.text = f"✗ {result['error']}"
    
    def _on_analysis_error(self, error_msg):
        """Handle analysis error"""
        self.analyze_btn.disabled = False
        self.analyze_btn.text = "Analyze URL"
        self.status_label.text = error_msg
        self.show_popup("Error", error_msg)
    
    def show_popup(self, title, message):
        """Show a popup message"""
        popup = Popup(
            title=title,
            content=Label(text=message, text_size=(300, None), halign='center'),
            size_hint=(0.8, 0.4)
        )
        popup.open()


class FormatSelectionScreen(Screen):
    """Screen for format and quality selection"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.selected_formats = []
        self.build_ui()
    
    def build_ui(self):
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        # Title and back button
        header_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=10)
        
        back_btn = Button(
            text='← Back',
            size_hint_x=None,
            width=80,
            background_color=(0.8, 0.8, 0.8, 1)
        )
        back_btn.bind(on_press=self.go_back)
        
        title = Label(
            text='Select Format & Quality',
            font_size='20sp',
            color=(0.2, 0.6, 1, 1)
        )
        
        header_layout.add_widget(back_btn)
        header_layout.add_widget(title)
        
        # Content info
        self.info_label = Label(
            text='Loading...',
            font_size='14sp',
            size_hint_y=None,
            height=60,
            text_size=(None, None)
        )
        
        # Download type selection
        type_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=20)
        
        self.video_checkbox = CheckBox(active=True, size_hint_x=None, width=50)
        video_label = Label(text='Video (with audio)', font_size='16sp')
        
        self.audio_checkbox = CheckBox(active=False, size_hint_x=None, width=50)
        audio_label = Label(text='Audio only', font_size='16sp')
        
        self.video_checkbox.bind(active=self.on_video_selected)
        self.audio_checkbox.bind(active=self.on_audio_selected)
        
        type_layout.add_widget(self.video_checkbox)
        type_layout.add_widget(video_label)
        type_layout.add_widget(self.audio_checkbox)
        type_layout.add_widget(audio_label)
        
        # Format selection area (scrollable)
        self.format_scroll = ScrollView()
        self.format_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=10)
        self.format_layout.bind(minimum_height=self.format_layout.setter('height'))
        self.format_scroll.add_widget(self.format_layout)
        
        # Continue button
        self.continue_btn = Button(
            text='Continue to Download Options',
            size_hint_y=None,
            height=60,
            font_size='18sp',
            background_color=(0.2, 0.8, 0.2, 1),
            disabled=True
        )
        self.continue_btn.bind(on_press=self.continue_to_download)
        
        # Add all widgets
        main_layout.add_widget(header_layout)
        main_layout.add_widget(self.info_label)
        main_layout.add_widget(type_layout)
        main_layout.add_widget(self.format_scroll)
        main_layout.add_widget(self.continue_btn)
        
        self.add_widget(main_layout)
    
    def on_enter(self):
        """Called when screen is entered"""
        if hasattr(self.app, 'analysis_result'):
            self.populate_formats()
    
    def populate_formats(self):
        """Populate available formats"""
        result = self.app.analysis_result
        
        # Update info label
        if result['is_playlist']:
            self.info_label.text = f"Playlist: {result['title']}\nVideos: {result['video_count']}"
        else:
            duration_str = f" ({result['duration']})" if result.get('duration') else ""
            self.info_label.text = f"Video: {result['title']}{duration_str}"
        
        # Show video formats by default
        self.show_video_formats()
    
    def on_video_selected(self, checkbox, value):
        """Handle video checkbox selection"""
        if value:
            self.audio_checkbox.active = False
            self.show_video_formats()
    
    def on_audio_selected(self, checkbox, value):
        """Handle audio checkbox selection"""
        if value:
            self.video_checkbox.active = False
            self.show_audio_formats()
    
    def show_video_formats(self):
        """Show available video formats"""
        self.format_layout.clear_widgets()
        
        formats = self.app.analysis_result.get('formats', {}).get('video', {})
        
        if not formats:
            no_formats = Label(text='No video formats available', font_size='14sp')
            self.format_layout.add_widget(no_formats)
            return
        
        # Create format buttons
        for ext, qualities in formats.items():
            for quality in qualities:
                btn = Button(
                    text=f'{ext.upper()} - {quality}',
                    size_hint_y=None,
                    height=50,
                    font_size='16sp'
                )
                btn.format_info = {'ext': ext, 'quality': quality, 'type': 'video'}
                btn.bind(on_press=self.select_format)
                self.format_layout.add_widget(btn)
    
    def show_audio_formats(self):
        """Show available audio formats"""
        self.format_layout.clear_widgets()
        
        formats = self.app.analysis_result.get('formats', {}).get('audio', {})
        
        if not formats:
            no_formats = Label(text='No audio formats available', font_size='14sp')
            self.format_layout.add_widget(no_formats)
            return
        
        # Create format buttons
        for ext, bitrates in formats.items():
            for bitrate in bitrates:
                btn = Button(
                    text=f'{ext.upper()} - {bitrate}',
                    size_hint_y=None,
                    height=50,
                    font_size='16sp'
                )
                btn.format_info = {'ext': ext, 'bitrate': bitrate, 'type': 'audio'}
                btn.bind(on_press=self.select_format)
                self.format_layout.add_widget(btn)
    
    def select_format(self, button):
        """Handle format selection"""
        # Reset all button colors
        for child in self.format_layout.children:
            if isinstance(child, Button):
                child.background_color = (1, 1, 1, 1)
        
        # Highlight selected button
        button.background_color = (0.2, 0.8, 0.2, 1)
        
        # Store selection
        self.selected_format = button.format_info
        self.continue_btn.disabled = False
    
    def continue_to_download(self, instance):
        """Continue to download options"""
        if not hasattr(self, 'selected_format'):
            return
        
        # Store format selection in app
        self.app.selected_format = self.selected_format
        
        # Navigate to download screen
        if self.app.analysis_result['is_playlist']:
            self.manager.transition = SlideTransition(direction='left')
            self.manager.current = 'playlist_selection'
        else:
            self.manager.transition = SlideTransition(direction='left')
            self.manager.current = 'download'
    
    def go_back(self, instance):
        """Go back to URL input"""
        self.manager.transition = SlideTransition(direction='right')
        self.manager.current = 'url_input'


class PlaylistSelectionScreen(Screen):
    """Screen for selecting specific videos from playlist"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.selected_videos = set()
        self.video_checkboxes = {}
        self.build_ui()
    
    def build_ui(self):
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        # Header
        header_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=10)
        
        back_btn = Button(
            text='← Back',
            size_hint_x=None,
            width=80,
            background_color=(0.8, 0.8, 0.8, 1)
        )
        back_btn.bind(on_press=self.go_back)
        
        title = Label(
            text='Select Videos to Download',
            font_size='20sp',
            color=(0.2, 0.6, 1, 1)
        )
        
        header_layout.add_widget(back_btn)
        header_layout.add_widget(title)
        
        # Selection controls
        controls_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=50, spacing=10)
        
        select_all_btn = Button(text='Select All', size_hint_x=None, width=100)
        select_all_btn.bind(on_press=self.select_all)
        
        select_none_btn = Button(text='Select None', size_hint_x=None, width=100)
        select_none_btn.bind(on_press=self.select_none)
        
        self.selection_label = Label(text='0 videos selected', font_size='14sp')
        
        controls_layout.add_widget(select_all_btn)
        controls_layout.add_widget(select_none_btn)
        controls_layout.add_widget(self.selection_label)
        
        # Video list (scrollable)
        self.video_scroll = ScrollView()
        self.video_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.video_layout.bind(minimum_height=self.video_layout.setter('height'))
        self.video_scroll.add_widget(self.video_layout)
        
        # Download button
        self.download_btn = Button(
            text='Start Download',
            size_hint_y=None,
            height=60,
            font_size='18sp',
            background_color=(0.2, 0.8, 0.2, 1),
            disabled=True
        )
        self.download_btn.bind(on_press=self.start_download)
        
        # Add all widgets
        main_layout.add_widget(header_layout)
        main_layout.add_widget(controls_layout)
        main_layout.add_widget(self.video_scroll)
        main_layout.add_widget(self.download_btn)
        
        self.add_widget(main_layout)
    
    def on_enter(self):
        """Called when screen is entered"""
        if hasattr(self.app, 'analysis_result'):
            self.populate_videos()
    
    def populate_videos(self):
        """Populate video list"""
        self.video_layout.clear_widgets()
        self.video_checkboxes.clear()
        self.selected_videos.clear()
        
        videos = self.app.analysis_result.get('videos', [])
        
        for i, video in enumerate(videos, 1):
            video_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10)
            
            # Checkbox
            checkbox = CheckBox(size_hint_x=None, width=50)
            checkbox.bind(active=lambda cb, value, idx=i: self.on_video_selected(idx, value))
            self.video_checkboxes[i] = checkbox
            
            # Video info
            title = video.get('title', 'Unknown Title')
            duration = video.get('duration_string', '')
            duration_str = f" ({duration})" if duration else ""
            
            # Truncate long titles
            if len(title) > 40:
                title = title[:37] + "..."
            
            video_label = Label(
                text=f"{i:2d}. {title}{duration_str}",
                font_size='14sp',
                text_size=(None, None),
                halign='left'
            )
            
            video_layout.add_widget(checkbox)
            video_layout.add_widget(video_label)
            
            self.video_layout.add_widget(video_layout)
        
        self.update_selection_count()
    
    def on_video_selected(self, video_index, selected):
        """Handle video selection"""
        if selected:
            self.selected_videos.add(video_index)
        else:
            self.selected_videos.discard(video_index)
        
        self.update_selection_count()
    
    def update_selection_count(self):
        """Update selection count display"""
        count = len(self.selected_videos)
        total = len(self.video_checkboxes)
        self.selection_label.text = f"{count} of {total} videos selected"
        self.download_btn.disabled = count == 0
    
    def select_all(self, instance):
        """Select all videos"""
        for checkbox in self.video_checkboxes.values():
            checkbox.active = True
    
    def select_none(self, instance):
        """Deselect all videos"""
        for checkbox in self.video_checkboxes.values():
            checkbox.active = False
    
    def start_download(self, instance):
        """Start downloading selected videos"""
        if not self.selected_videos:
            return
        
        # Store selection in app
        self.app.selected_videos = list(self.selected_videos)
        
        # Navigate to download screen
        self.manager.transition = SlideTransition(direction='left')
        self.manager.current = 'download'
    
    def go_back(self, instance):
        """Go back to format selection"""
        self.manager.transition = SlideTransition(direction='right')
        self.manager.current = 'format_selection'


class DownloadScreen(Screen):
    """Screen for download progress and completion"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app = None
        self.download_thread = None
        self.build_ui()
    
    def build_ui(self):
        main_layout = BoxLayout(orientation='vertical', padding=20, spacing=15)
        
        # Title
        title = Label(
            text='Download Progress',
            font_size='20sp',
            size_hint_y=None,
            height=50,
            color=(0.2, 0.6, 1, 1)
        )
        
        # Current file info
        self.current_file_label = Label(
            text='Preparing download...',
            font_size='16sp',
            size_hint_y=None,
            height=60,
            text_size=(None, None)
        )
        
        # Progress bar
        self.progress_bar = ProgressBar(
            max=100,
            value=0,
            size_hint_y=None,
            height=30
        )
        
        # Progress text
        self.progress_label = Label(
            text='0%',
            font_size='14sp',
            size_hint_y=None,
            height=30
        )
        
        # Overall progress (for playlists)
        self.overall_progress_label = Label(
            text='',
            font_size='14sp',
            size_hint_y=None,
            height=30
        )
        
        # Status/log area
        self.log_scroll = ScrollView()
        self.log_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=2)
        self.log_layout.bind(minimum_height=self.log_layout.setter('height'))
        self.log_scroll.add_widget(self.log_layout)
        
        # Control buttons
        button_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10)
        
        self.pause_btn = Button(
            text='Pause',
            size_hint_x=None,
            width=100,
            disabled=True
        )
        
        self.cancel_btn = Button(
            text='Cancel',
            size_hint_x=None,
            width=100,
            background_color=(0.8, 0.2, 0.2, 1)
        )
        self.cancel_btn.bind(on_press=self.cancel_download)
        
        self.done_btn = Button(
            text='Done',
            background_color=(0.2, 0.8, 0.2, 1),
            disabled=True
        )
        self.done_btn.bind(on_press=self.finish_download)
        
        button_layout.add_widget(self.pause_btn)
        button_layout.add_widget(self.cancel_btn)
        button_layout.add_widget(self.done_btn)
        
        # Add all widgets
        main_layout.add_widget(title)
        main_layout.add_widget(self.current_file_label)
        main_layout.add_widget(self.progress_bar)
        main_layout.add_widget(self.progress_label)
        main_layout.add_widget(self.overall_progress_label)
        main_layout.add_widget(self.log_scroll)
        main_layout.add_widget(button_layout)
        
        self.add_widget(main_layout)
    
    def on_enter(self):
        """Called when screen is entered"""
        if hasattr(self.app, 'downloader_engine'):
            self.start_download()
    
    def start_download(self):
        """Start the download process"""
        self.add_log("Starting download...")
        
        # Start download in background thread
        self.download_thread = threading.Thread(target=self._download_thread, daemon=True)
        self.download_thread.start()
    
    def _download_thread(self):
        """Background download thread"""
        try:
            engine = self.app.downloader_engine
            format_choice = self.app.selected_format
            
            # Set up progress callback
            engine.set_progress_callback(self.on_progress_update)
            
            # Get selected videos for playlist
            selected_videos = getattr(self.app, 'selected_videos', None)
            
            # Start download
            result = engine.download_with_format(format_choice, selected_videos)
            
            # Schedule completion on main thread
            Clock.schedule_once(lambda dt: self.on_download_complete(result), 0)
            
        except Exception as e:
            error_msg = f"Download failed: {str(e)}"
            Clock.schedule_once(lambda dt: self.on_download_error(error_msg), 0)
    
    def on_progress_update(self, progress_info):
        """Handle progress updates from downloader"""
        Clock.schedule_once(lambda dt: self._update_progress_ui(progress_info), 0)
    
    def _update_progress_ui(self, progress_info):
        """Update progress UI on main thread"""
        if 'current_file' in progress_info:
            self.current_file_label.text = f"Downloading: {progress_info['current_file']}"
        
        if 'progress_percent' in progress_info:
            self.progress_bar.value = progress_info['progress_percent']
            self.progress_label.text = f"{progress_info['progress_percent']:.1f}%"
        
        if 'overall_progress' in progress_info:
            current = progress_info['overall_progress']['current']
            total = progress_info['overall_progress']['total']
            self.overall_progress_label.text = f"Overall: {current}/{total} files"
        
        if 'status' in progress_info:
            self.add_log(progress_info['status'])
    
    def on_download_complete(self, result):
        """Handle download completion"""
        if result['success']:
            self.current_file_label.text = "Download completed successfully!"
            self.progress_bar.value = 100
            self.progress_label.text = "100%"
            self.add_log(f"✓ All downloads completed")
            self.add_log(f"Files saved to: {result['download_path']}")
            
            # Show notification on Android
            if ANDROID_AVAILABLE:
                try:
                    notification.notify(
                        title="Download Complete",
                        message="YouTube videos downloaded successfully",
                        timeout=5
                    )
                except:
                    pass
        else:
            self.current_file_label.text = "Download failed"
            self.add_log(f"✗ Download failed: {result['error']}")
        
        # Enable done button
        self.done_btn.disabled = False
        self.cancel_btn.disabled = True
    
    def on_download_error(self, error_msg):
        """Handle download error"""
        self.current_file_label.text = "Download failed"
        self.add_log(f"✗ {error_msg}")
        self.done_btn.disabled = False
        self.cancel_btn.disabled = True
    
    def add_log(self, message):
        """Add message to log"""
        timestamp = time.strftime("%H:%M:%S")
        log_label = Label(
            text=f"[{timestamp}] {message}",
            font_size='12sp',
            size_hint_y=None,
            height=25,
            text_size=(None, None),
            halign='left'
        )
        self.log_layout.add_widget(log_label)
        
        # Auto-scroll to bottom
        Clock.schedule_once(lambda dt: setattr(self.log_scroll, 'scroll_y', 0), 0.1)
    
    def cancel_download(self, instance):
        """Cancel the download"""
        if hasattr(self.app, 'downloader_engine'):
            self.app.downloader_engine.cancel_download()
        
        self.add_log("Download cancelled by user")
        self.current_file_label.text = "Download cancelled"
        self.done_btn.disabled = False
        self.cancel_btn.disabled = True
    
    def finish_download(self, instance):
        """Finish and return to main screen"""
        # Reset app state
        if hasattr(self.app, 'analysis_result'):
            delattr(self.app, 'analysis_result')
        if hasattr(self.app, 'downloader_engine'):
            delattr(self.app, 'downloader_engine')
        if hasattr(self.app, 'selected_format'):
            delattr(self.app, 'selected_format')
        if hasattr(self.app, 'selected_videos'):
            delattr(self.app, 'selected_videos')
        
        # Return to main screen
        self.manager.transition = SlideTransition(direction='right')
        self.manager.current = 'url_input'


class YouTubeDownloaderApp(App):
    """Main application class"""
    
    def build(self):
        # Request Android permissions
        if ANDROID_AVAILABLE:
            self.request_android_permissions()
        
        # Create screen manager
        sm = ScreenManager()
        
        # Create screens
        url_screen = URLInputScreen(name='url_input')
        format_screen = FormatSelectionScreen(name='format_selection')
        playlist_screen = PlaylistSelectionScreen(name='playlist_selection')
        download_screen = DownloadScreen(name='download')
        
        # Set app reference in screens
        url_screen.app = self
        format_screen.app = self
        playlist_screen.app = self
        download_screen.app = self
        
        # Add screens to manager
        sm.add_widget(url_screen)
        sm.add_widget(format_screen)
        sm.add_widget(playlist_screen)
        sm.add_widget(download_screen)
        
        return sm
    
    def request_android_permissions(self):
        """Request necessary Android permissions"""
        try:
            request_permissions([
                Permission.WRITE_EXTERNAL_STORAGE,
                Permission.READ_EXTERNAL_STORAGE,
                Permission.INTERNET
            ])
        except Exception as e:
            Logger.warning(f"Android: Failed to request permissions: {e}")


if __name__ == '__main__':
    YouTubeDownloaderApp().run()