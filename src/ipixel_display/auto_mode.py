"""Auto Mode Orchestrator for iPIXEL Display.

This module manages automatic cycling through different display modes with
intelligent priority-based interrupts. It coordinates:
- Normal mode cycling (Envoyer → Football → Trains → Quote → repeat)
- Logo transitions between modes
- Priority interrupts for deployment status and train delays
- Background polling of all data sources
"""

import asyncio
from pathlib import Path
from typing import Optional, List, Dict
from PIL import Image

from .websocket_client import WebSocketDisplayClient
from .input_handler import AsyncKeyboardInput


# Configuration Constants
POLL_INTERVAL = 10  # Background polling frequency (seconds)
ENVOYER_STATIC_DURATION = 5  # Static display duration for Envoyer release version
FOOTBALL_PER_MATCH_DURATION = 15  # Display duration per football match
TRAINS_DISPLAY_DURATION = 60  # Train display duration (fixed, live updating)
SCROLL_SPEED = 50  # Scrolling text speed
SCROLL_CHAR_WIDTH_EST = 6  # Estimated character width for scroll duration calculation
LOGO_SCROLL_SPEED = 2  # Logo animation scroll speed (pixels per frame)
LOGO_FRAME_DELAY = 0.05  # Delay between logo animation frames (seconds)
AUTO_TRAIN_ROUTE_INDEX = 1  # Index of predefined train route to monitor (PAD-TWY)
ENVOYER_PRIORITY_STATES = ["deploying", "building", "uploading", "pending"]  # States that trigger priority interrupt


class AutoModeOrchestrator:
    """
    Orchestrates automatic cycling through display modes with priority interrupts.
    
    This class manages the complete auto mode experience including:
    - Parallel background polling of all data sources
    - Intelligent mode cycling with completion-based timing
    - Priority interrupt system (Envoyer deployment > Train delays > Normal cycle)
    - Logo transitions between modes
    - User input handling (quit)
    """
    
    def __init__(self, client: WebSocketDisplayClient, verbose: bool = False):
        """
        Initialize the Auto Mode Orchestrator.
        
        Args:
            client: WebSocket client for display communication
            verbose: Enable verbose logging output
        """
        self.client = client
        self.verbose = verbose
        self.running = False
        self.current_mode = None
        self.logo_index = 0
        self.logos: List[Path] = []
        self.envoyer_data: Optional[Dict] = None
        self.football_data: Optional[List[Dict]] = None
        self.trains_data: Optional[List[Dict]] = None
        self.quote_data: Optional[Dict] = None
        self.last_train_delay_state: Optional[str] = None
        self.keyboard: Optional[AsyncKeyboardInput] = None
