# YouTube Downloader Android App

An Android application for downloading YouTube videos and playlists.

## Features
- Download single videos or entire playlists
- Multiple format options (MP4, MP3, etc.)
- Progress tracking with ETA
- Mobile-optimized interface
- Offline operation after installation

## Building APK

This repository is configured for automatic APK building using GitHub Actions.

### To build:
1. Go to the "Actions" tab
2. Click "Build Android APK" workflow
3. Click "Run workflow"
4. Wait for build to complete (30-60 minutes)
5. Download APK from artifacts

## Installation

1. Download the APK from GitHub Actions artifacts
2. Transfer to your Android device
3. Enable "Unknown Sources" in Android settings
4. Install the APK
5. Grant storage permissions when prompted

## Usage

1. Launch the app
2. Enter YouTube URL (video or playlist)
3. Select format and quality
4. Choose download location
5. Start download and monitor progress

Built with Kivy and yt-dlp.
