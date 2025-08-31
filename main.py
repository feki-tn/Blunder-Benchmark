"""
Enhanced Blunder Maze Solver Application

A comprehensive maze-solving application implementing the Blunder algorithm
with improved performance, error handling, and visualization features.

Author: Enhanced by AI Assistant
Version: 2.0
"""

import sys
import json
import os
import time
import logging
from collections import deque
from typing import List, Tuple, Optional, Dict, Set, Any, Generator
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
import pygame
from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtWidgets import QWidget, QApplication, QMessageBox, QFileDialog


# Configuration and Constants
class Config:
    """Application configuration constants"""
    DIRECTIONS = {
        'S': (1, 0),   # South
        'E': (0, 1),   # East  
        'N': (-1, 0),  # North
        'W': (0, -1)   # West
    }
    
    DIRECTION_SYMBOLS = {
        'S': 'v', 'E': '>', 'N': '^', 'W': '<'
    }
    
    DEFAULT_PRIORITY = ["S", "E", "N", "W"]
    MAX_ITERATIONS = 50000
    
    # Visualization colors
    COLORS = {
        'BLACK': (0, 0, 0),
        'WHITE': (255, 255, 255),
        'RED': (255, 0, 0),
        'ORANGE': (255, 165, 0),
        'YELLOW': (255, 255, 0),
        'GREEN': (0, 255, 0),
        'BLUE': (0, 0, 255),
        'CYAN': (0, 255, 255),
        'PURPLE': (128, 0, 128),
        'GRAY': (128, 128, 128),
        'BROWN': (165, 42, 42),
        'PINK': (255, 192, 203),
        'NAVY': (0, 0, 128),
        'DARK_GRAY': (64, 64, 64)
    }
    
    CELL_COLORS = {
        "#": 'BLACK',    # Wall
        "X": 'BROWN',    # Breakable wall
        "@": 'BLUE',     # Start
        "$": 'RED',      # Goal
        "S": 'GREEN',    # South direction
        "N": 'GREEN',    # North direction
        "E": 'GREEN',    # East direction
        "W": 'GREEN',    # West direction
        "B": 'PINK',     # Breaker toggle
        "I": 'CYAN',     # Inverter
        "T": 'YELLOW',   # Teleporter
        " ": 'GRAY'      # Empty space
    }


class MazeResult(Enum):
    """Possible maze solving results"""
    SUCCESS = "SUCCESS"
    LOOP_DETECTED = "LOOP"
    TIMEOUT = "TIMEOUT"
    INVALID_MAZE = "INVALID"
    NO_PATH = "NO_PATH"


@dataclass
class SolveResult:
    """Container for maze solving results"""
    result: MazeResult
    path: List[str] = None
    steps: int = 0
    solve_time: float = 0.0
    iterations: int = 0
    error_message: str = ""
    path_matrix: List[List[int]] = None


class MazeValidator:
    """Validates maze structure and content"""
    
    @staticmethod
    def validate_grid(grid: List) -> Tuple[bool, str]:
        """Validate grid structure and required elements"""
        if not grid or not grid[0]:
            return False, "Grid cannot be empty"
        
        rows = len(grid)
        cols = len(grid[0])
        
        # Check consistent row lengths
        for i, row in enumerate(grid):
            if len(row) != cols:
                return False, f"Inconsistent row length at row {i}"
        
        # Check for required elements
        has_start = any('@' in row for row in grid)
        has_goal = any('$' in row for row in grid)
        
        if not has_start:
            return False, "Grid must contain a start position '@'"
        if not has_goal:
            return False, "Grid must contain a goal position '$'"
        
        # Validate characters
        valid_chars = set("#X@$SNEWBIT ")
        for i, row in enumerate(grid):
            for j, cell in enumerate(row):
                if cell not in valid_chars:
                    return False, f"Invalid character '{cell}' at position ({i}, {j})"
        
        return True, ""


class BlunderState:
    """Represents the state of the Blunder algorithm"""
    
    def __init__(self, position: Tuple[int, int], direction: str, 
                 inverted: bool, breaker: bool, broken_walls: Set[Tuple[int, int]]):
        self.position = position
        self.direction = direction
        self.inverted = inverted
        self.breaker = breaker
        self.broken_walls = frozenset(broken_walls)
    
    def __hash__(self):
        return hash((self.position, self.direction, self.inverted, 
                    self.breaker, self.broken_walls))
    
    def __eq__(self, other):
        return (self.position == other.position and 
                self.direction == other.direction and
                self.inverted == other.inverted and
                self.breaker == other.breaker and
                self.broken_walls == other.broken_walls)


class EnhancedBlunder:
    """Enhanced Blunder algorithm with improved performance and features"""
    
    def __init__(self, grid: List):
        # Validate grid
        is_valid, error_msg = MazeValidator.validate_grid(grid)
        if not is_valid:
            raise ValueError(error_msg)
        
        # Convert strings to lists of characters if necessary
        self.original_grid = []
        for row in grid:
            if isinstance(row, str):
                self.original_grid.append(list(row))
            else:
                self.original_grid.append(row[:])  # Deep copy if already a list
        
        self.grid = [row[:] for row in self.original_grid]  # Deep copy
        self.rows = len(self.grid)
        self.cols = len(self.grid[0])
        
        # Initialize positions and teleporters
        self._find_special_positions()
        
        # Set up logging
        self.logger = logging.getLogger(__name__)
        
        self.reset()
    
    def _find_special_positions(self):
        """Find start position and teleporters"""
        self.start_pos = None
        self.goal_pos = None
        self.teleporters = []
        
        for i in range(self.rows):
            for j in range(self.cols):
                cell = self.grid[i][j]
                if cell == "@":
                    self.start_pos = (i, j)
                elif cell == "$":
                    self.goal_pos = (i, j)
                elif cell == "T":
                    self.teleporters.append((i, j))
    
    def reset(self):
        """Reset algorithm state"""
        self.grid = [row[:] for row in self.original_grid]  # Reset grid
        self.position = self.start_pos
        self.direction = "S"
        self.inverted = False
        self.breaker = False
        self.priority = Config.DEFAULT_PRIORITY[:]
        self.broken_walls = set()
        self.visited_states = set()
        self.path = []
        self.step_count = 0
    
    def get_current_state(self) -> BlunderState:
        """Get current algorithm state"""
        return BlunderState(self.position, self.direction, self.inverted, 
                          self.breaker, self.broken_walls)
    
    def update_direction(self):
        """Update direction based on current priority and obstacles"""
        directions = self.priority if not self.inverted else list(reversed(self.priority))
        
        for direction in directions:
            dx, dy = Config.DIRECTIONS[direction]
            next_row = self.position[0] + dx
            next_col = self.position[1] + dy
            
            if self._can_move_to(next_row, next_col):
                self.direction = direction
                return
    
    def _can_move_to(self, row: int, col: int) -> bool:
        """Check if movement to position is valid"""
        # Check bounds
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return False
        
        cell = self.grid[row][col]
        
        # Check obstacles
        if cell == '#':  # Wall
            return False
        if cell == 'X' and not self.breaker:  # Breakable wall without breaker
            return False
        
        return True
    
    def execute_move(self) -> Optional[MazeResult]:
        """Execute one move of the algorithm"""
        current_state = self.get_current_state()
        
        # Check for infinite loop
        if current_state in self.visited_states:
            return MazeResult.LOOP_DETECTED
        
        self.visited_states.add(current_state)
        self.step_count += 1
        
        row, col = self.position
        cell = self.grid[row][col]
        
        # Check if goal reached
        if cell == "$":
            return MazeResult.SUCCESS
        
        # Process special cells
        self._process_special_cell(cell, row, col)
        
        # Calculate next position
        dx, dy = Config.DIRECTIONS[self.direction]
        next_row, next_col = row + dx, col + dy
        
        # Check if next move is valid, update direction if not
        if not self._can_move_to(next_row, next_col):
            self.update_direction()
            dx, dy = Config.DIRECTIONS[self.direction]
            next_row, next_col = row + dx, col + dy
        
        # Record move and update position
        self.path.append(Config.DIRECTION_SYMBOLS[self.direction])
        self.position = (next_row, next_col)
        
        return None
    
    def _process_special_cell(self, cell: str, row: int, col: int):
        """Process special cell effects"""
        if cell in "SWNE":  # Direction change
            self.direction = cell
        elif cell == "I":  # Invert priority
            self.inverted = not self.inverted
        elif cell == "B":  # Toggle breaker
            self.breaker = not self.breaker
        elif cell == "T":  # Teleport
            self._teleport()
        elif cell == "X" and self.breaker:  # Break wall
            self.grid[row][col] = " "  # Now safe since grid is list of lists
            self.broken_walls.add((row, col))
    
    def _teleport(self):
        """Handle teleportation between teleporters"""
        if len(self.teleporters) == 2:
            t1, t2 = self.teleporters
            if self.position == t1:
                self.position = t2
            elif self.position == t2:
                self.position = t1
    
    def solve(self, max_iterations: int = Config.MAX_ITERATIONS) -> SolveResult:
        """Solve the maze and return detailed results"""
        start_time = time.time()
        self.reset()
        
        try:
            for iteration in range(max_iterations):
                result = self.execute_move()
                
                if result == MazeResult.SUCCESS:
                    return SolveResult(
                        result=MazeResult.SUCCESS,
                        path=self.path[:],
                        steps=len(self.path),
                        solve_time=time.time() - start_time,
                        iterations=iteration + 1
                    )
                elif result == MazeResult.LOOP_DETECTED:
                    return SolveResult(
                        result=MazeResult.LOOP_DETECTED,
                        solve_time=time.time() - start_time,
                        iterations=iteration + 1,
                        error_message="Infinite loop detected"
                    )
            
            # Timeout
            return SolveResult(
                result=MazeResult.TIMEOUT,
                solve_time=time.time() - start_time,
                iterations=max_iterations,
                error_message=f"Maximum iterations ({max_iterations}) exceeded"
            )
            
        except Exception as e:
            return SolveResult(
                result=MazeResult.INVALID_MAZE,
                solve_time=time.time() - start_time,
                error_message=str(e)
            )
    
    def get_path_matrix(self) -> List[List[int]]:
        """Generate path matrix showing step numbers"""
        path_matrix = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        
        self.reset()
        step_counter = 1
        max_iterations = Config.MAX_ITERATIONS
        
        for iteration in range(max_iterations):
            row, col = self.position
            
            # Mark position if not visited before
            if path_matrix[row][col] == 0:
                path_matrix[row][col] = step_counter
                step_counter += 1
            
            result = self.execute_move()
            
            if result == MazeResult.SUCCESS:
                # Mark final position
                final_row, final_col = self.position
                if path_matrix[final_row][final_col] == 0:
                    path_matrix[final_row][final_col] = step_counter
                break
            elif result == MazeResult.LOOP_DETECTED:
                break
        
        return path_matrix


class BFSMazeSolver:
    """Alternative BFS-based maze solver for comparison"""
    
    def __init__(self, grid: List):
        # Convert strings to lists of characters if necessary
        self.grid = []
        for row in grid:
            if isinstance(row, str):
                self.grid.append(list(row))
            else:
                self.grid.append(row[:])  # Deep copy if already a list
        
        self.rows = len(self.grid)
        self.cols = len(self.grid[0])
        self._find_positions()
    
    def _find_positions(self):
        """Find start, goal, and teleporter positions"""
        self.start_pos = None
        self.goal_pos = None
        self.teleporters = []
        
        for i in range(self.rows):
            for j in range(self.cols):
                cell = self.grid[i][j]
                if cell == "@":
                    self.start_pos = (i, j)
                elif cell == "$":
                    self.goal_pos = (i, j)
                elif cell == "T":
                    self.teleporters.append((i, j))
    
    def solve(self) -> SolveResult:
        """Solve maze using BFS"""
        start_time = time.time()
        
        if not self.start_pos or not self.goal_pos:
            return SolveResult(
                result=MazeResult.INVALID_MAZE,
                error_message="Missing start or goal position"
            )
        
        # BFS with state: (row, col, has_breaker, path)
        queue = deque([(self.start_pos[0], self.start_pos[1], False, [self.start_pos])])
        visited = set()
        moves = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # up, down, left, right
        
        iterations = 0
        max_iterations = Config.MAX_ITERATIONS
        
        while queue and iterations < max_iterations:
            iterations += 1
            current_row, current_col, has_breaker, path = queue.popleft()
            
            state = (current_row, current_col, has_breaker)
            if state in visited:
                continue
            
            visited.add(state)
            
            # Check if goal reached
            if (current_row, current_col) == self.goal_pos:
                return SolveResult(
                    result=MazeResult.SUCCESS,
                    steps=len(path) - 1,  # Don't count start position
                    solve_time=time.time() - start_time,
                    iterations=iterations
                )
            
            # Explore neighbors
            for dx, dy in moves:
                new_row, new_col = current_row + dx, current_col + dy
                
                if not (0 <= new_row < self.rows and 0 <= new_col < self.cols):
                    continue
                
                cell = self.grid[new_row][new_col]
                
                # Check if move is valid
                if cell == '#':
                    continue
                if cell == 'X' and not has_breaker:
                    continue
                
                # Handle special cells
                final_row, final_col = new_row, new_col
                new_breaker = has_breaker
                
                if cell == 'B':
                    new_breaker = not has_breaker
                elif cell == 'T' and len(self.teleporters) == 2:
                    # Teleport to other teleporter
                    for teleporter in self.teleporters:
                        if teleporter != (new_row, new_col):
                            final_row, final_col = teleporter
                            break
                
                new_state = (final_row, final_col, new_breaker)
                if new_state not in visited:
                    new_path = path + [(final_row, final_col)]
                    queue.append((final_row, final_col, new_breaker, new_path))
        
        # No solution found
        result_type = MazeResult.TIMEOUT if iterations >= max_iterations else MazeResult.NO_PATH
        return SolveResult(
            result=result_type,
            solve_time=time.time() - start_time,
            iterations=iterations,
            error_message="No path found" if result_type == MazeResult.NO_PATH else "Timeout"
        )


class EnhancedMazeVisualizer:
    """Enhanced maze visualization with improved graphics and features"""
    
    def __init__(self, rows: int, cols: int, maze: List[List[str]], 
                 algorithm_name: str = "Blunder", window_title: str = "Maze Solver"):
        self.rows = rows
        self.cols = cols
        self.maze = [row[:] for row in maze]  # Deep copy
        self.algorithm_name = algorithm_name
        self.window_title = window_title
        
        # Display settings
        self.width = min(1200, max(800, cols * 40))
        self.height = min(900, max(600, rows * 40 + 100))
        
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption(f"{window_title} - {algorithm_name}")
        
        # Calculate cell dimensions
        self.cell_width = self.width // self.cols
        self.cell_height = (self.height - 100) // self.rows
        
        # Fonts
        cell_font_size = min(self.cell_width, self.cell_height) // 2
        self.cell_font = pygame.font.Font(None, max(16, cell_font_size))
        self.step_font = pygame.font.Font(None, max(12, cell_font_size // 3))
        self.status_font = pygame.font.Font(None, 24)
        
        # Initialize algorithm and solve
        self.blunder = EnhancedBlunder(maze)
        self.solve_result = self.blunder.solve()
        self.path_matrix = self.blunder.get_path_matrix()
        
        # Status message
        self._create_status_message()
        
        self.clock = pygame.time.Clock()
        self.running = True
    
    def _create_status_message(self):
        """Create status message based on solve result"""
        if self.solve_result.result == MazeResult.SUCCESS:
            self.status_message = (
                f"{self.algorithm_name} - SUCCESS: {self.solve_result.steps} steps, "
                f"{self.solve_result.solve_time:.3f}s, {self.solve_result.iterations} iterations"
            )
        elif self.solve_result.result == MazeResult.LOOP_DETECTED:
            self.status_message = (
                f"{self.algorithm_name} - LOOP DETECTED after "
                f"{self.solve_result.iterations} iterations"
            )
        elif self.solve_result.result == MazeResult.TIMEOUT:
            self.status_message = (
                f"{self.algorithm_name} - TIMEOUT after "
                f"{self.solve_result.iterations} iterations"
            )
        else:
            self.status_message = (
                f"{self.algorithm_name} - ERROR: {self.solve_result.error_message}"
            )
    
    def draw(self):
        """Draw the maze visualization"""
        self.screen.fill(Config.COLORS['BLACK'])
        
        # Draw maze cells
        for row in range(self.rows):
            for col in range(self.cols):
                self._draw_cell(row, col)
        
        # Draw status bar
        self._draw_status_bar()
        
        pygame.display.flip()
    
    def _draw_cell(self, row: int, col: int):
        """Draw individual maze cell"""
        x = col * self.cell_width
        y = row * self.cell_height
        
        # Cell background
        visited = self.path_matrix[row][col] > 0
        bg_color = Config.COLORS['NAVY'] if visited else Config.COLORS['DARK_GRAY']
        
        pygame.draw.rect(self.screen, bg_color, 
                        (x + 1, y + 1, self.cell_width - 2, self.cell_height - 2))
        
        # Cell character
        char = self.maze[row][col]
        char_color = Config.COLORS[Config.CELL_COLORS.get(char, 'WHITE')]
        
        char_surface = self.cell_font.render(char, True, char_color)
        char_rect = char_surface.get_rect(center=(x + self.cell_width // 2, 
                                                 y + self.cell_height // 2))
        self.screen.blit(char_surface, char_rect)
        
        # Step number
        if visited:
            step_num = str(self.path_matrix[row][col])
            step_surface = self.step_font.render(step_num, True, Config.COLORS['WHITE'])
            step_rect = (x + 2, y + 2)
            self.screen.blit(step_surface, step_rect)
    
    def _draw_status_bar(self):
        """Draw status information at bottom"""
        status_y = self.height - 80
        
        # Background
        pygame.draw.rect(self.screen, Config.COLORS['DARK_GRAY'], 
                        (0, status_y, self.width, 80))
        pygame.draw.rect(self.screen, Config.COLORS['WHITE'], 
                        (0, status_y, self.width, 80), 2)
        
        # Status text
        status_surface = self.status_font.render(self.status_message, True, Config.COLORS['WHITE'])
        status_rect = status_surface.get_rect(center=(self.width // 2, status_y + 40))
        self.screen.blit(status_surface, status_rect)
    
    def run(self):
        """Run the visualization"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_r:  # Reset and re-solve
                        self.blunder.reset()
                        self.solve_result = self.blunder.solve()
                        self.path_matrix = self.blunder.get_path_matrix()
                        self._create_status_message()
            
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()


class EnhancedUI(QtWidgets.QWidget):
    """Enhanced PyQt6 user interface with maze preview"""
    
    def __init__(self):
        super().__init__()
        self.maze_data = []
        self.setup_ui()
        self.setup_logging()
    
    def setup_logging(self):
        """Set up application logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('blunder_solver.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_ui(self):
        """Set up the user interface"""
        self.setWindowTitle("Enhanced Blunder Maze Solver")
        self.setGeometry(100, 100, 900, 700)  # Increased width for preview
        
        # Main layout
        main_layout = QtWidgets.QVBoxLayout(self)
        
        # File selection section
        file_group = QtWidgets.QGroupBox("Maze File Selection")
        file_layout = QtWidgets.QHBoxLayout(file_group)
        
        self.path_edit = QtWidgets.QLineEdit()
        self.path_edit.setPlaceholderText("Select or enter path to JSON maze file...")
        self.browse_button = QtWidgets.QPushButton("Browse")
        self.browse_button.clicked.connect(self.browse_file)
        
        file_layout.addWidget(self.path_edit)
        file_layout.addWidget(self.browse_button)
        main_layout.addWidget(file_group)
        
        # Create horizontal layout for maze list and preview
        list_preview_layout = QtWidgets.QHBoxLayout()
        
        # Maze list section (left side)
        list_group = QtWidgets.QGroupBox("Available Mazes")
        list_layout = QtWidgets.QVBoxLayout(list_group)
        
        self.maze_list = QtWidgets.QListWidget()
        self.maze_list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
        self.maze_list.setMaximumWidth(350)  # Limit width to make room for preview
        list_layout.addWidget(self.maze_list)
        
        # Add maze info label
        self.maze_info_label = QtWidgets.QLabel("Select a maze to view details")
        self.maze_info_label.setWordWrap(True)
        self.maze_info_label.setStyleSheet("QLabel { color: #666; font-style: italic; }")
        list_layout.addWidget(self.maze_info_label)
        
        list_preview_layout.addWidget(list_group)
        
        # Maze preview section (right side)
        preview_group = QtWidgets.QGroupBox("Maze Preview")
        preview_layout = QtWidgets.QVBoxLayout(preview_group)
        
        self.maze_preview = QtWidgets.QTextEdit()
        self.maze_preview.setReadOnly(True)
        self.maze_preview.setFont(QtGui.QFont("Courier", 10))  # Monospace font for better maze display
        self.maze_preview.setPlaceholderText("Select a maze to see preview...")
        self.maze_preview.setMaximumHeight(300)
        
        preview_layout.addWidget(self.maze_preview)
        list_preview_layout.addWidget(preview_group)
        
        main_layout.addLayout(list_preview_layout)
        
        # Algorithm selection
        algo_group = QtWidgets.QGroupBox("Algorithm Selection")
        algo_layout = QtWidgets.QHBoxLayout(algo_group)
        
        self.blunder_radio = QtWidgets.QRadioButton("Blunder Algorithm")
        self.bfs_radio = QtWidgets.QRadioButton("BFS Algorithm")
        self.both_radio = QtWidgets.QRadioButton("Both (Comparison)")
        self.blunder_radio.setChecked(True)
        
        algo_layout.addWidget(self.blunder_radio)
        algo_layout.addWidget(self.bfs_radio)
        algo_layout.addWidget(self.both_radio)
        main_layout.addWidget(algo_group)
        
        # Options section
        options_group = QtWidgets.QGroupBox("Options")
        options_layout = QtWidgets.QHBoxLayout(options_group)
        
        self.max_iterations_spin = QtWidgets.QSpinBox()
        self.max_iterations_spin.setRange(1000, 100000)
        self.max_iterations_spin.setValue(Config.MAX_ITERATIONS)
        self.max_iterations_spin.setSuffix(" iterations")
        
        self.enable_logging_check = QtWidgets.QCheckBox("Enable detailed logging")
        
        options_layout.addWidget(QtWidgets.QLabel("Max iterations:"))
        options_layout.addWidget(self.max_iterations_spin)
        options_layout.addWidget(self.enable_logging_check)
        main_layout.addWidget(options_group)
        
        # Control buttons
        button_layout = QtWidgets.QHBoxLayout()
        
        self.solve_button = QtWidgets.QPushButton("Solve Selected Mazes")
        self.solve_button.clicked.connect(self.solve_selected_mazes)
        self.solve_button.setEnabled(False)
        
        self.benchmark_button = QtWidgets.QPushButton("Benchmark All Mazes")
        self.benchmark_button.clicked.connect(self.benchmark_all_mazes)
        self.benchmark_button.setEnabled(False)
        
        self.export_button = QtWidgets.QPushButton("Export Results")
        self.export_button.clicked.connect(self.export_results)
        self.export_button.setEnabled(False)
        
        button_layout.addWidget(self.solve_button)
        button_layout.addWidget(self.benchmark_button)
        button_layout.addWidget(self.export_button)
        main_layout.addLayout(button_layout)
        
        # Results display
        results_group = QtWidgets.QGroupBox("Results")
        results_layout = QtWidgets.QVBoxLayout(results_group)
        
        self.results_text = QtWidgets.QTextEdit()
        self.results_text.setReadOnly(True)
        results_layout.addWidget(self.results_text)
        main_layout.addWidget(results_group)
        
        # Connect signals
        self.path_edit.textChanged.connect(self.load_maze_file)
        self.maze_list.itemSelectionChanged.connect(self.update_button_states)
        self.maze_list.itemSelectionChanged.connect(self.update_maze_preview)
        self.maze_list.itemClicked.connect(self.update_maze_preview)
        
        self.benchmark_results = []
    
    def browse_file(self):
        """Open file dialog to select maze file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Maze File", "", "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            self.path_edit.setText(file_path)
    
    def load_maze_file(self):
        """Load maze file from path"""
        file_path = self.path_edit.text().strip()
        
        if not file_path or not os.path.exists(file_path):
            self.maze_data = []
            self.maze_list.clear()
            self.maze_preview.clear()
            self.maze_info_label.setText("Select a maze to view details")
            self.update_button_states()
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not isinstance(data, list):
                raise ValueError("JSON must contain an array of maze objects")
            
            # Validate and load maze data
            self.maze_data = []
            self.maze_list.clear()
            
            for i, maze_obj in enumerate(data):
                if not isinstance(maze_obj, dict):
                    continue
                
                required_fields = ['name', 'rows', 'cols', 'maze']
                if not all(field in maze_obj for field in required_fields):
                    continue
                
                # Validate maze grid
                maze_grid = maze_obj['maze']
                if len(maze_grid) != maze_obj['rows']:
                    continue
                
                if not all(len(row) == maze_obj['cols'] for row in maze_grid):
                    continue
                
                self.maze_data.append(maze_obj)
                self.maze_list.addItem(f"{maze_obj['name']} ({maze_obj['rows']}x{maze_obj['cols']})")
            
            self.results_text.append(f"Loaded {len(self.maze_data)} valid mazes from {file_path}")
            self.logger.info(f"Successfully loaded {len(self.maze_data)} mazes")
            
            # Clear preview when new file is loaded
            self.maze_preview.clear()
            self.maze_info_label.setText("Select a maze to view details")
            
        except Exception as e:
            self.show_error("Error Loading File", f"Failed to load maze file: {str(e)}")
            self.maze_data = []
            self.maze_list.clear()
            self.maze_preview.clear()
            self.maze_info_label.setText("Select a maze to view details")
        
        self.update_button_states()
    
    def update_maze_preview(self):
        """Update maze preview based on current selection"""
        selected_items = self.maze_list.selectedItems()
        
        if not selected_items:
            self.maze_preview.clear()
            self.maze_info_label.setText("Select a maze to view details")
            return
        
        # Show preview for the first selected maze
        selected_index = self.maze_list.row(selected_items[0])
        
        if 0 <= selected_index < len(self.maze_data):
            maze_obj = self.maze_data[selected_index]
            self._display_maze_preview(maze_obj)
    
    def _display_maze_preview(self, maze_obj):
        """Display maze preview and information"""
        name = maze_obj['name']
        rows = maze_obj['rows']
        cols = maze_obj['cols']
        maze_grid = maze_obj['maze']
        
        # Update info label
        info_text = f"Name: {name} | Size: {rows}×{cols} cells"
        
        # Count special elements
        element_counts = {}
        for row in maze_grid:
            for cell in row:
                if cell in '@$#XSNEWBIT':
                    element_counts[cell] = element_counts.get(cell, 0) + 1
        
        # Add element descriptions
        element_descriptions = {
            '@': 'Start', '$': 'Goal', '#': 'Walls', 'X': 'Breakable walls',
            'S': 'South', 'N': 'North', 'E': 'East', 'W': 'West',
            'B': 'Breaker toggles', 'I': 'Inverters', 'T': 'Teleporters'
        }
        
        elements_info = []
        for element, count in element_counts.items():
            if element in element_descriptions:
                elements_info.append(f"{element_descriptions[element]}: {count}")
        
        if elements_info:
            info_text += " | " + ", ".join(elements_info)
        
        self.maze_info_label.setText(info_text)
        
        # Create maze preview text
        preview_text = f"Maze: {name}\nSize: {rows}×{cols}\n\n"
        
        # Add legend
        preview_text += "Legend:\n"
        preview_text += "@ = Start    $ = Goal     # = Wall     X = Breakable wall\n"
        preview_text += "S/N/E/W = Direction modifiers    B = Breaker toggle\n"
        preview_text += "I = Inverter    T = Teleporter    (space) = Empty\n\n"
        
        # Add the maze grid
        for row in maze_grid:
            preview_text += "".join(row) + "\n"
        
        # Set the preview text
        self.maze_preview.setPlainText(preview_text)
        
        # Scroll to top
        cursor = self.maze_preview.textCursor()
        cursor.movePosition(QtGui.QTextCursor.MoveOperation.Start)
        self.maze_preview.setTextCursor(cursor)
    
    def update_button_states(self):
        """Update button enabled states based on current selection"""
        has_mazes = len(self.maze_data) > 0
        has_selection = len(self.maze_list.selectedItems()) > 0
        
        self.solve_button.setEnabled(has_selection)
        self.benchmark_button.setEnabled(has_mazes)
        self.export_button.setEnabled(len(self.benchmark_results) > 0)
    
    def solve_selected_mazes(self):
        """Solve selected mazes and show visualization"""
        selected_indices = [self.maze_list.row(item) for item in self.maze_list.selectedItems()]
        
        if not selected_indices:
            self.show_error("No Selection", "Please select at least one maze to solve.")
            return
        
        # Get algorithm selection
        use_blunder = self.blunder_radio.isChecked()
        use_bfs = self.bfs_radio.isChecked()
        use_both = self.both_radio.isChecked()
        
        max_iterations = self.max_iterations_spin.value()
        
        for index in selected_indices:
            maze_obj = self.maze_data[index]
            maze_name = maze_obj['name']
            maze_grid = maze_obj['maze']
            rows = maze_obj['rows']
            cols = maze_obj['cols']
            
            self.results_text.append(f"\n--- Solving: {maze_name} ---")
            
            try:
                if use_blunder or use_both:
                    # Run Blunder algorithm
                    blunder_solver = EnhancedBlunder(maze_grid)
                    blunder_result = blunder_solver.solve(max_iterations)
                    
                    self._display_result("Blunder", blunder_result)
                    
                    # Show visualization
                    visualizer = EnhancedMazeVisualizer(
                        rows, cols, maze_grid, "Blunder", f"Blunder - {maze_name}"
                    )
                    visualizer.run()
                
                if use_bfs or use_both:
                    # Run BFS algorithm
                    bfs_solver = BFSMazeSolver(maze_grid)
                    bfs_result = bfs_solver.solve()
                    
                    self._display_result("BFS", bfs_result)
                    
                    # For BFS, use the enhanced visualizer with path display
                    if bfs_result.result == MazeResult.SUCCESS:
                        bfs_visualizer = BFSVisualizer(
                            rows, cols, maze_grid, bfs_result, f"BFS - {maze_name}"
                        )
                        bfs_visualizer.run()
                
            except Exception as e:
                self.results_text.append(f"Error solving {maze_name}: {str(e)}")
                self.logger.error(f"Error solving maze {maze_name}: {str(e)}")
    
    def benchmark_all_mazes(self):
        """Benchmark all loaded mazes"""
        if not self.maze_data:
            self.show_error("No Mazes", "Please load a maze file first.")
            return
        
        max_iterations = self.max_iterations_spin.value()
        self.benchmark_results = []
        
        self.results_text.append("\n=== BENCHMARKING ALL MAZES ===")
        
        progress_dialog = QtWidgets.QProgressDialog(
            "Benchmarking mazes...", "Cancel", 0, len(self.maze_data), self
        )
        progress_dialog.setWindowModality(QtCore.Qt.WindowModality.WindowModal)
        progress_dialog.show()
        
        for i, maze_obj in enumerate(self.maze_data):
            if progress_dialog.wasCanceled():
                break
            
            maze_name = maze_obj['name']
            maze_grid = maze_obj['maze']
            
            progress_dialog.setLabelText(f"Benchmarking: {maze_name}")
            progress_dialog.setValue(i)
            QtWidgets.QApplication.processEvents()
            
            try:
                # Benchmark Blunder algorithm
                blunder_solver = EnhancedBlunder(maze_grid)
                blunder_result = blunder_solver.solve(max_iterations)
                
                # Benchmark BFS algorithm
                bfs_solver = BFSMazeSolver(maze_grid)
                bfs_result = bfs_solver.solve()
                
                # Store results
                benchmark_entry = {
                    'name': maze_name,
                    'rows': maze_obj['rows'],
                    'cols': maze_obj['cols'],
                    'blunder_result': blunder_result,
                    'bfs_result': bfs_result
                }
                self.benchmark_results.append(benchmark_entry)
                
                # Display summary
                self.results_text.append(f"\n{maze_name}:")
                self._display_result("  Blunder", blunder_result)
                self._display_result("  BFS", bfs_result)
                
            except Exception as e:
                self.results_text.append(f"Error benchmarking {maze_name}: {str(e)}")
                self.logger.error(f"Error benchmarking maze {maze_name}: {str(e)}")
        
        progress_dialog.close()
        
        # Display summary statistics
        self._display_benchmark_summary()
        self.update_button_states()
    
    def _display_result(self, algorithm_name: str, result: SolveResult):
        """Display solve result in results text area"""
        status_str = result.result.value
        
        if result.result == MazeResult.SUCCESS:
            self.results_text.append(
                f"{algorithm_name}: SUCCESS - {result.steps} steps, "
                f"{result.solve_time:.3f}s, {result.iterations} iterations"
            )
        else:
            self.results_text.append(
                f"{algorithm_name}: {status_str} - {result.solve_time:.3f}s, "
                f"{result.iterations} iterations"
            )
            if result.error_message:
                self.results_text.append(f"  Error: {result.error_message}")
    
    def _display_benchmark_summary(self):
        """Display benchmark summary statistics"""
        if not self.benchmark_results:
            return
        
        self.results_text.append("\n=== BENCHMARK SUMMARY ===")
        
        # Calculate statistics
        blunder_successes = sum(1 for r in self.benchmark_results 
                               if r['blunder_result'].result == MazeResult.SUCCESS)
        bfs_successes = sum(1 for r in self.benchmark_results 
                           if r['bfs_result'].result == MazeResult.SUCCESS)
        
        total_mazes = len(self.benchmark_results)
        
        self.results_text.append(f"Total mazes tested: {total_mazes}")
        self.results_text.append(f"Blunder successes: {blunder_successes}/{total_mazes} "
                                f"({100*blunder_successes/total_mazes:.1f}%)")
        self.results_text.append(f"BFS successes: {bfs_successes}/{total_mazes} "
                                f"({100*bfs_successes/total_mazes:.1f}%)")
        
        # Average solve times for successful solutions
        blunder_times = [r['blunder_result'].solve_time for r in self.benchmark_results 
                        if r['blunder_result'].result == MazeResult.SUCCESS]
        bfs_times = [r['bfs_result'].solve_time for r in self.benchmark_results 
                    if r['bfs_result'].result == MazeResult.SUCCESS]
        
        if blunder_times:
            avg_blunder_time = sum(blunder_times) / len(blunder_times)
            self.results_text.append(f"Average Blunder solve time: {avg_blunder_time:.3f}s")
        
        if bfs_times:
            avg_bfs_time = sum(bfs_times) / len(bfs_times)
            self.results_text.append(f"Average BFS solve time: {avg_bfs_time:.3f}s")
    
    def export_results(self):
        """Export benchmark results to JSON file"""
        if not self.benchmark_results:
            self.show_error("No Results", "No benchmark results to export.")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Results", "benchmark_results.json", "JSON Files (*.json)"
        )
        
        if not file_path:
            return
        
        try:
            # Prepare export data
            export_data = {
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'total_mazes': len(self.benchmark_results),
                'max_iterations': self.max_iterations_spin.value(),
                'results': []
            }
            
            for result in self.benchmark_results:
                export_entry = {
                    'name': result['name'],
                    'dimensions': f"{result['rows']}x{result['cols']}",
                    'blunder': {
                        'result': result['blunder_result'].result.value,
                        'steps': result['blunder_result'].steps,
                        'solve_time': result['blunder_result'].solve_time,
                        'iterations': result['blunder_result'].iterations,
                        'error': result['blunder_result'].error_message
                    },
                    'bfs': {
                        'result': result['bfs_result'].result.value,
                        'steps': result['bfs_result'].steps,
                        'solve_time': result['bfs_result'].solve_time,
                        'iterations': result['bfs_result'].iterations,
                        'error': result['bfs_result'].error_message
                    }
                }
                export_data['results'].append(export_entry)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2)
            
            self.results_text.append(f"\nResults exported to: {file_path}")
            self.logger.info(f"Results exported to {file_path}")
            
        except Exception as e:
            self.show_error("Export Error", f"Failed to export results: {str(e)}")
    
    def show_error(self, title: str, message: str):
        """Show error message dialog"""
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Icon.Critical)
        msg_box.setWindowTitle(title)
        msg_box.setText(message)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg_box.exec()


class BFSVisualizer:
    """Enhanced BFS visualizer that displays the found path"""
    
    def __init__(self, rows: int, cols: int, maze: List, 
                 bfs_result: SolveResult, window_title: str):
        self.rows = rows
        self.cols = cols
        
        # Convert strings to lists of characters if necessary
        self.maze = []
        for row in maze:
            if isinstance(row, str):
                self.maze.append(list(row))
            else:
                self.maze.append(row[:])  # Deep copy if already a list
                
        self.bfs_result = bfs_result
        self.window_title = window_title
        
        # Display settings
        self.width = min(1200, max(800, cols * 40))
        self.height = min(900, max(600, rows * 40 + 100))
        
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption(window_title)
        
        # Calculate cell dimensions
        self.cell_width = self.width // self.cols
        self.cell_height = (self.height - 100) // self.rows
        
        # Fonts
        cell_font_size = min(self.cell_width, self.cell_height) // 2
        self.cell_font = pygame.font.Font(None, max(16, cell_font_size))
        self.step_font = pygame.font.Font(None, max(12, cell_font_size // 3))
        self.status_font = pygame.font.Font(None, 24)
        
        # Generate path matrix for visualization
        self.path_matrix = self._generate_path_matrix()
        
        # Create status message
        if bfs_result.result == MazeResult.SUCCESS:
            self.status_message = (
                f"BFS - SUCCESS: {bfs_result.steps} steps, "
                f"{bfs_result.solve_time:.3f}s, {bfs_result.iterations} iterations"
            )
        else:
            self.status_message = f"BFS - {bfs_result.result.value}: {bfs_result.error_message}"
        
        self.clock = pygame.time.Clock()
        self.running = True
    
    def _generate_path_matrix(self) -> List[List[int]]:
        """Generate path matrix showing step numbers for BFS solution"""
        path_matrix = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        
        if self.bfs_result.result != MazeResult.SUCCESS:
            return path_matrix
        
        # Re-run BFS to capture the actual path taken
        start_pos = None
        goal_pos = None
        
        # Find start and goal positions
        for i in range(self.rows):
            for j in range(self.cols):
                if self.maze[i][j] == '@':
                    start_pos = (i, j)
                elif self.maze[i][j] == '$':
                    goal_pos = (i, j)
        
        if not start_pos or not goal_pos:
            return path_matrix
        
        # BFS to find shortest path and mark it
        queue = deque([(start_pos[0], start_pos[1], False, [start_pos])])
        visited = set()
        moves = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # up, down, left, right
        
        while queue:
            current_row, current_col, has_breaker, path = queue.popleft()
            
            state = (current_row, current_col, has_breaker)
            if state in visited:
                continue
            
            visited.add(state)
            
            # Check if goal reached
            if (current_row, current_col) == goal_pos:
                # Mark the path in the matrix
                for step, (row, col) in enumerate(path):
                    if path_matrix[row][col] == 0:  # Don't overwrite earlier steps
                        path_matrix[row][col] = step + 1
                break
            
            # Explore neighbors
            for dx, dy in moves:
                new_row, new_col = current_row + dx, current_col + dy
                
                if not (0 <= new_row < self.rows and 0 <= new_col < self.cols):
                    continue
                
                cell = self.maze[new_row][new_col]
                
                # Check if move is valid
                if cell == '#':
                    continue
                if cell == 'X' and not has_breaker:
                    continue
                
                # Handle special cells
                final_row, final_col = new_row, new_col
                new_breaker = has_breaker
                
                if cell == 'B':
                    new_breaker = not has_breaker
                elif cell == 'T':
                    # Handle teleporters
                    teleporters = []
                    for tr in range(self.rows):
                        for tc in range(self.cols):
                            if self.maze[tr][tc] == 'T':
                                teleporters.append((tr, tc))
                    
                    if len(teleporters) == 2:
                        for teleporter in teleporters:
                            if teleporter != (new_row, new_col):
                                final_row, final_col = teleporter
                                break
                
                new_state = (final_row, final_col, new_breaker)
                if new_state not in visited:
                    new_path = path + [(final_row, final_col)]
                    queue.append((final_row, final_col, new_breaker, new_path))
        
        return path_matrix
    
    def draw(self):
        """Draw the BFS visualization with path"""
        self.screen.fill(Config.COLORS['BLACK'])
        
        # Draw maze cells
        for row in range(self.rows):
            for col in range(self.cols):
                self._draw_cell(row, col)
        
        # Draw status bar
        self._draw_status_bar()
        
        pygame.display.flip()
    
    def _draw_cell(self, row: int, col: int):
        """Draw individual maze cell with path information"""
        x = col * self.cell_width
        y = row * self.cell_height
        
        # Cell background - highlight path cells
        visited = self.path_matrix[row][col] > 0
        bg_color = Config.COLORS['NAVY'] if visited else Config.COLORS['DARK_GRAY']
        
        pygame.draw.rect(self.screen, bg_color, 
                        (x + 1, y + 1, self.cell_width - 2, self.cell_height - 2))
        
        # Cell character
        char = self.maze[row][col]
        char_color = Config.COLORS[Config.CELL_COLORS.get(char, 'WHITE')]
        
        char_surface = self.cell_font.render(char, True, char_color)
        char_rect = char_surface.get_rect(center=(x + self.cell_width // 2, 
                                                 y + self.cell_height // 2))
        self.screen.blit(char_surface, char_rect)
        
        # Step number for path cells
        if visited:
            step_num = str(self.path_matrix[row][col])
            step_surface = self.step_font.render(step_num, True, Config.COLORS['WHITE'])
            step_rect = (x + 2, y + 2)
            self.screen.blit(step_surface, step_rect)
    
    def _draw_status_bar(self):
        """Draw status information at bottom"""
        status_y = self.height - 80
        
        # Background
        pygame.draw.rect(self.screen, Config.COLORS['DARK_GRAY'], 
                        (0, status_y, self.width, 80))
        pygame.draw.rect(self.screen, Config.COLORS['WHITE'], 
                        (0, status_y, self.width, 80), 2)
        
        # Status text
        status_surface = self.status_font.render(self.status_message, True, Config.COLORS['WHITE'])
        status_rect = status_surface.get_rect(center=(self.width // 2, status_y + 40))
        self.screen.blit(status_surface, status_rect)
    
    def run(self):
        """Run the BFS visualization"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
        
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()


def main():
    """Main application entry point"""
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create and run application
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create main window
    main_window = EnhancedUI()
    main_window.show()
    
    # Run application
    sys.exit(app.exec())


if __name__ == "__main__":
    main()