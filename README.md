# Enhanced Blunder Maze Solver

A comprehensive maze-solving application implementing the Blunder algorithm with improved performance, visualization, and comparison features against BFS (Breadth-First Search).

## Project Background

This project builds upon a previous Blunder algorithm implementation, shifting focus from maze creation to algorithm testing and performance comparison.

### Previous Project
- **Original Implementation**: [feki-tn/Blunder-Gui](https://github.com/feki-tn/Blunder-Gui)
  - Focused on **maze creation and editing**
  - Interactive GUI for designing custom mazes
  - Save/load functionality for maze files
  - Single algorithm implementation (Blunder)

### This Project's Focus
This new implementation takes a different approach, focusing on **algorithm analysis and comparison**:
- **Algorithm Testing**: Compare Blunder vs BFS performance across multiple mazes
- **Performance Analysis**: Benchmark solving times, success rates, and efficiency
- **Visualization**: Real-time path visualization for both algorithms
- **Batch Processing**: Test multiple mazes simultaneously
- **Data Export**: Export comparison results for further analysis

### Key Differences
| Previous Project | This Project |
|-----------------|-------------|
| Maze creation/editing tool | Algorithm testing/comparison tool |
| Single algorithm (Blunder) | Dual algorithms (Blunder + BFS) |
| Interactive maze design | Batch maze processing |
| Manual maze creation | Automated algorithm comparison |
| Individual maze focus | Performance analysis focus |

## Features

### Core Algorithms
- **Blunder Algorithm**: Implements the complete Blunder pathfinding algorithm with state tracking
- **BFS Algorithm**: Alternative breadth-first search solver for comparison
- **Loop Detection**: Detects infinite loops in maze solving
- **Performance Benchmarking**: Compare algorithm performance across multiple mazes

### Visualization
- **Interactive GUI**: PyQt6-based interface for maze selection and configuration
- **Real-time Visualization**: Pygame-powered maze visualization showing solution paths
- **Path Tracking**: Visual step-by-step path display with numbered sequences
- **Maze Preview**: Text-based maze preview with element counting and legend

### Maze Elements Supported
- `@` - Start position
- `$` - Goal position
- `#` - Walls (impassable)
- `X` - Breakable walls (requires breaker)
- `S/N/E/W` - Direction modifiers (South/North/East/West)
- `B` - Breaker toggle (enables/disables wall breaking)
- `I` - Inverter (reverses direction priority)
- `T` - Teleporter (pairs teleport between each other)
- ` ` - Empty space (passable)

## Installation

### Prerequisites
- Python 3.8 or higher
- Required packages:
  ```bash
  pip install pygame PyQt6
  ```

### Clone Repository
```bash
git clone https://github.com/yourusername/enhanced-blunder-maze-solver.git
cd enhanced-blunder-maze-solver
```

## Usage

### Running the Application
```bash
python main.py
```

### Maze File Format
Create JSON files with the following structure:
```json
[
  {
    "name": "Simple Maze",
    "rows": 5,
    "cols": 7,
    "maze": [
      "#######",
      "#@   $#",
      "# ### #",
      "#     #",
      "#######"
    ]
  }
]
```

### Basic Workflow
1. **Load Maze File**: Use the "Browse" button to select a JSON maze file
2. **Preview Mazes**: Click on mazes in the list to see preview and details
3. **Select Algorithm**: Choose Blunder, BFS, or both for comparison
4. **Solve**: Click "Solve Selected Mazes" to run and visualize solutions
5. **Benchmark**: Use "Benchmark All Mazes" to test performance across all loaded mazes

## Algorithm Details

### Blunder Algorithm
The Blunder algorithm simulates a robot following these rules:
1. Moves according to current direction priority (default: South, East, North, West)
2. Changes direction when hitting obstacles, following priority order
3. Processes special cells that modify behavior (direction changes, toggles, etc.)
4. Tracks state to detect infinite loops
5. Breaks walls when breaker mode is active

### BFS Algorithm
Standard breadth-first search implementation:
- Explores all possible paths level by level
- Guarantees shortest path solution
- Handles special maze elements (breakers, teleporters)
- Used as baseline for performance comparison

## Key Classes

### `EnhancedBlunder`
- Main Blunder algorithm implementation
- State tracking and loop detection
- Path matrix generation for visualization
- Configurable iteration limits

### `BFSMazeSolver`
- Breadth-first search implementation
- Handles maze mechanics (breakers, teleporters)
- Optimal path finding

### `EnhancedUI`
- PyQt6-based user interface
- Maze file loading and validation
- Algorithm selection and configuration
- Results display and export

### `EnhancedMazeVisualizer` / `BFSVisualizer`
- Pygame-based visualization
- Real-time path display
- Color-coded maze elements
- Step numbering system

## Configuration

### Algorithm Settings
- **Max Iterations**: Prevent infinite loops (default: 50,000)
- **Algorithm Selection**: Blunder, BFS, or both
- **Logging**: Enable detailed execution logging

### Visualization Settings
- Automatic window sizing based on maze dimensions
- Color-coded elements for easy identification
- Step-by-step path visualization
- Performance metrics display

## Performance Features

### Benchmarking
- Test multiple mazes simultaneously
- Algorithm performance comparison
- Success rate tracking
- Average solving time calculation

### Export Results
- JSON export of benchmark results
- Timestamped performance data
- Detailed algorithm statistics

## Error Handling

The application handles various error conditions:
- Invalid maze files
- Missing start/goal positions
- Infinite loops detection
- Timeout conditions
- File I/O errors

## Troubleshooting

### Common Issues

**"'str' object does not support item assignment"**
- Fixed in current version - ensures maze data is properly converted from strings to character lists

**Pygame window not responding**
- Press ESC to close visualization windows
- Check system OpenGL/graphics drivers

**PyQt6 import errors**
- Ensure PyQt6 is installed: `pip install PyQt6`
- For older systems, try PyQt5 as alternative

**JSON file not loading**
- Verify JSON syntax is correct
- Ensure all required fields (name, rows, cols, maze) are present
- Check file encoding (should be UTF-8)

## Screenshots

### Main Interface
![Main UI](screenshots/main_ui.png)
*Main application interface with maze list and preview*

### Blunder Visualization
![Blunder Solver](screenshots/blunder_viz.png)
*Blunder algorithm visualization showing solution path*

### BFS Visualization
![BFS Solver](screenshots/bfs_viz.png)
*BFS algorithm visualization with shortest path*

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add docstrings to new classes and methods
- Include unit tests for new features
- Update README for significant changes

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Original Blunder algorithm implementation from [feki-tn/Blunder-Gui](https://github.com/feki-tn/Blunder-Gui)
- PyQt6 for the user interface framework
- Pygame for visualization capabilities
- Python community for excellent libraries and documentation

## Changelog

### Version 2.0
- Added BFS algorithm implementation
- Enhanced visualization with path tracking
- Improved UI with maze preview
- Added benchmarking capabilities
- Fixed string assignment errors
- Added comprehensive error handling

### Version 1.0 (Original)
- Basic Blunder algorithm implementation
- Simple GUI interface
- JSON maze file support